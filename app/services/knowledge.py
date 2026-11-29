"""
Bộ xử lý Nguồn tài liệu kiểu NotebookLM (PDF, DOCX, TXT/MD, Link YouTube, Link Web)
và truy xuất ngữ cảnh có trích dẫn (Grounded Retrieval) để AI cá nhân hóa theo từng Trụ cột.
"""
import io
import json
import logging
import math
import re
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from html.parser import HTMLParser
from typing import Any, Optional
from urllib.parse import parse_qs, urlparse

import httpx

from app.core.config import settings
from app.core.llm import get_genai_client
from app.models import KnowledgeSource
from app.schemas import GeminiSourceSummarySchema

logger = logging.getLogger(__name__)


# ==========================================================
# 1. TIỆN ÍCH CHUẨN HÓA VĂN BẢN & CHIA ĐOẠN (CHUNKING)
# ==========================================================
def _clean_whitespace(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _count_words(text: str) -> int:
    return len(re.findall(r"\S+", text or ""))


def _format_timestamp(seconds: float) -> str:
    total_sec = max(0, int(seconds))
    hrs, rem = divmod(total_sec, 3600)
    mins, secs = divmod(rem, 60)
    if hrs > 0:
        return f"{hrs:02d}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"


def build_text_chunks(
    full_text: str,
    default_prefix: str = "Đoạn",
    chunk_chars: int = 1100,
    overlap_chars: int = 150,
) -> list[dict[str, Any]]:
    """Chia văn bản dài thành các đoạn vừa vặn để truy xuất RAG và gắn nhãn trích dẫn."""
    cleaned = _clean_whitespace(full_text)
    if not cleaned:
        return []

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", cleaned) if p.strip()]
    chunks: list[dict[str, Any]] = []
    buffer = ""
    idx = 1

    for para in paragraphs:
        if len(buffer) + len(para) + 2 <= chunk_chars:
            buffer = f"{buffer}\n\n{para}".strip() if buffer else para
        else:
            if buffer:
                chunks.append({"id": idx, "locator": f"{default_prefix} {idx}", "text": buffer})
                idx += 1
                tail = buffer[-overlap_chars:] if overlap_chars > 0 and len(buffer) > overlap_chars else ""
                buffer = f"{tail}\n{para}".strip() if tail else para
            else:
                # Đoạn đơn lẻ quá dài -> cắt mềm theo ký tự
                for start in range(0, len(para), chunk_chars - overlap_chars):
                    piece = para[start : start + chunk_chars].strip()
                    if piece:
                        chunks.append({"id": idx, "locator": f"{default_prefix} {idx}", "text": piece})
                        idx += 1
                buffer = ""

    if buffer:
        chunks.append({"id": idx, "locator": f"{default_prefix} {idx}", "text": buffer})

    return chunks[:120]


# ==========================================================
# 2. ĐỌC FILE PDF, DOCX, TXT/MD (CÓ FALLBACK THUẦN PYTHON + GEMINI)
# ==========================================================
def extract_from_docx_bytes(file_bytes: bytes, filename: str) -> tuple[str, list[dict[str, Any]]]:
    """Đọc file Word (.docx): ưu tiên python-docx, tự động fallback sang giải nén XML chuẩn của Python."""
    blocks: list[str] = []
    try:
        import docx  # type: ignore

        doc = docx.Document(io.BytesIO(file_bytes))
        for p in doc.paragraphs:
            txt = p.text.strip()
            if txt:
                blocks.append(txt)
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip().replace("\n", " ") for c in row.cells if c.text.strip()]
                if cells:
                    blocks.append(" | ".join(cells))
    except Exception:
        # Pure-Python stdlib fallback: đọc trực tiếp word/document.xml bên trong file .docx (zip)
        try:
            with zipfile.ZipFile(io.BytesIO(file_bytes)) as zf:
                if "word/document.xml" in zf.namelist():
                    xml_bytes = zf.read("word/document.xml")
                    root = ET.fromstring(xml_bytes)
                    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
                    for p_elem in root.findall(".//w:p", ns):
                        runs = [t.text for t in p_elem.findall(".//w:t", ns) if t.text]
                        line = "".join(runs).strip()
                        if line:
                            blocks.append(line)
        except Exception as exc:
            logger.warning(f"Không giải mã được file DOCX {filename}: {exc}")

    full_text = _clean_whitespace("\n\n".join(blocks))
    chunks = build_text_chunks(full_text, default_prefix="Mục")
    return full_text, chunks


def extract_from_pdf_bytes(file_bytes: bytes, filename: str) -> tuple[str, list[dict[str, Any]]]:
    """Đọc file PDF theo từng trang (hỗ trợ pypdf, pymupdf, và Gemini Multimodal cho PDF scan)."""
    page_texts: list[tuple[int, str]] = []

    # Cách 1: pypdf
    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(io.BytesIO(file_bytes))
        for i, page in enumerate(reader.pages, start=1):
            txt = _clean_whitespace(page.extract_text() or "")
            if txt:
                page_texts.append((i, txt))
    except Exception:
        # Cách 2: PyMuPDF (fitz) nếu môi trường có sẵn
        try:
            import fitz  # type: ignore

            pdf_doc = fitz.open(stream=file_bytes, filetype="pdf")
            for i, page in enumerate(pdf_doc, start=1):
                txt = _clean_whitespace(page.get_text("text") or "")
                if txt:
                    page_texts.append((i, txt))
        except Exception as exc:
            logger.info(f"Chưa dùng được thư viện PDF nội bộ ({exc}), thử qua Gemini Multimodal nếu có API key.")

    # Cách 3: Nếu PDF dạng ảnh scan hoặc chưa cài thư viện PDF -> dùng Gemini 2.5 đọc trực tiếp PDF bytes
    if not page_texts and settings.GEMINI_API_KEY and len(file_bytes) <= 18 * 1024 * 1024:
        try:
            from google.genai import types

            client = get_genai_client()
            res = client.models.generate_content(
                model=settings.GEMINI_MODEL_VISION,
                contents=[
                    types.Part.from_bytes(data=file_bytes, mime_type="application/pdf"),
                    (
                        "Hãy trích xuất đầy đủ nội dung chính, số liệu, công thức, lộ trình hoặc hướng dẫn "
                        "trong tài liệu PDF này bằng tiếng Việt rõ ràng, chia theo từng trang hoặc mục lớn."
                    ),
                ],
                config=types.GenerateContentConfig(temperature=0.1),
            )
            extracted = _clean_whitespace(res.text or "")
            if extracted:
                chunks = build_text_chunks(extracted, default_prefix="Phần")
                return extracted, chunks
        except Exception as exc:
            logger.warning(f"Gemini PDF extraction fallback lỗi: {exc}")

    chunks: list[dict[str, Any]] = []
    all_parts: list[str] = []
    chunk_id = 1
    for page_num, txt in page_texts:
        all_parts.append(f"[Trang {page_num}]\n{txt}")
        sub_chunks = build_text_chunks(txt, default_prefix=f"Trang {page_num} · Đoạn", chunk_chars=1100)
        for sc in sub_chunks:
            locator = f"Trang {page_num}" if len(sub_chunks) == 1 else sc["locator"]
            chunks.append({"id": chunk_id, "locator": locator, "text": sc["text"]})
            chunk_id += 1

    full_text = _clean_whitespace("\n\n".join(all_parts))
    return full_text, chunks[:150]


def extract_from_plain_bytes(file_bytes: bytes) -> tuple[str, list[dict[str, Any]]]:
    text = ""
    for enc in ("utf-8-sig", "utf-8", "cp1258", "latin-1"):
        try:
            text = file_bytes.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    cleaned = _clean_whitespace(text)
    return cleaned, build_text_chunks(cleaned, default_prefix="Đoạn")


# ==========================================================
# 3. ĐỌC LINK YOUTUBE & TRANG WEB (BÀI BÁO / BLOG / GIÁO ÁN)
# ==========================================================
def extract_youtube_video_id(url: str) -> Optional[str]:
    u = url.strip()
    parsed = urlparse(u)
    host = (parsed.netloc or "").lower()
    path = parsed.path or ""

    if "youtu.be" in host:
        vid = path.strip("/").split("/")[0]
        return vid[:11] if len(vid) >= 11 else None
    if "youtube.com" in host:
        if path == "/watch":
            qs = parse_qs(parsed.query)
            vid = (qs.get("v") or [""])[0]
            return vid[:11] if len(vid) >= 11 else None
        for prefix in ("/shorts/", "/embed/", "/live/", "/v/"):
            if path.startswith(prefix):
                vid = path[len(prefix) :].split("/")[0]
                return vid[:11] if len(vid) >= 11 else None
    # Regex dự phòng
    m = re.search(r"(?:v=|youtu\.be/|shorts/)([A-Za-z0-9_-]{11})", u)
    return m.group(1) if m else None


def _fetch_youtube_oembed_title(canonical_url: str) -> Optional[str]:
    try:
        resp = httpx.get(
            "https://www.youtube.com/oembed",
            params={"url": canonical_url, "format": "json"},
            timeout=8.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            title = (data.get("title") or "").strip()
            author = (data.get("author_name") or "").strip()
            if title and author:
                return f"{title} ({author})"
            return title or None
    except Exception:
        pass
    return None


def extract_from_youtube_url(url: str, extra_notes: Optional[str] = None) -> tuple[str, str, list[dict[str, Any]]]:
    """
    Trả về (title, full_text, chunks) từ Link YouTube:
    1. Lấy tiêu đề qua YouTube oEmbed.
    2. Ưu tiên lấy phụ đề kèm mốc thời gian qua youtube-transcript-api (hỗ trợ cả bản v0.6.x và v1.x).
    3. Nếu video không có phụ đề mở hoặc chưa cài thư viện -> dùng Gemini 2.5 đọc trực tiếp URI video YouTube.
    """
    vid = extract_youtube_video_id(url)
    if not vid:
        raise ValueError("Link YouTube không hợp lệ. Hãy dán link dạng https://www.youtube.com/watch?v=... hoặc https://youtu.be/...")

    canonical_url = f"https://www.youtube.com/watch?v={vid}"
    title = _fetch_youtube_oembed_title(canonical_url) or f"Video YouTube ({vid})"

    segments: list[dict[str, Any]] = []
    try:
        from youtube_transcript_api import YouTubeTranscriptApi  # type: ignore

        langs = ["vi", "en", "en-US", "en-GB"]
        if hasattr(YouTubeTranscriptApi, "get_transcript"):
            try:
                segments = YouTubeTranscriptApi.get_transcript(vid, languages=langs)
            except Exception:
                transcript_list = YouTubeTranscriptApi.list_transcripts(vid)
                first_tr = next(iter(transcript_list))
                segments = first_tr.fetch()
        else:
            api_inst = YouTubeTranscriptApi()
            try:
                fetched = api_inst.fetch(vid, languages=langs)
            except Exception:
                tr_list = api_inst.list(vid)
                first_tr = next(iter(tr_list))
                fetched = first_tr.fetch()
            segments = [
                {
                    "text": getattr(item, "text", "") if not isinstance(item, dict) else item.get("text", ""),
                    "start": float(getattr(item, "start", 0.0) if not isinstance(item, dict) else item.get("start", 0.0)),
                }
                for item in fetched
            ]
    except Exception as exc:
        logger.info(f"Không lấy được transcript trực tiếp cho video {vid}: {exc}")

    chunks: list[dict[str, Any]] = []
    if segments:
        # Gom phụ đề theo cửa sổ ~90 giây để giữ ngữ cảnh mạch lạc kèm timestamp chính xác
        bucket_texts: list[str] = []
        bucket_start = float(segments[0].get("start", 0.0))
        last_start = bucket_start
        chunk_id = 1

        for seg in segments:
            seg_txt = str(seg.get("text", "")).replace("\n", " ").strip()
            if not seg_txt:
                continue
            seg_start = float(seg.get("start", last_start))
            last_start = seg_start
            bucket_texts.append(seg_txt)

            if (seg_start - bucket_start >= 90.0 and len(" ".join(bucket_texts)) >= 350) or len(" ".join(bucket_texts)) >= 1000:
                joined = _clean_whitespace(" ".join(bucket_texts))
                locator = f"Phút {_format_timestamp(bucket_start)} - {_format_timestamp(seg_start)}"
                chunks.append({"id": chunk_id, "locator": locator, "text": joined})
                chunk_id += 1
                bucket_texts = []
                bucket_start = seg_start

        if bucket_texts:
            joined = _clean_whitespace(" ".join(bucket_texts))
            locator = f"Phút {_format_timestamp(bucket_start)} - {_format_timestamp(last_start)}"
            chunks.append({"id": chunk_id, "locator": locator, "text": joined})

        full_text = "\n\n".join(f"[{c['locator']}] {c['text']}" for c in chunks)
        if extra_notes and extra_notes.strip():
            note_clean = _clean_whitespace(extra_notes)
            full_text = f"[Ghi chú của người dùng]\n{note_clean}\n\n{full_text}"
            chunks.insert(0, {"id": 0, "locator": "Ghi chú đính kèm", "text": note_clean})
        return title, full_text, chunks[:120]

    # Fallback thông minh: Dùng Gemini 2.5 phân tích trực tiếp URI video YouTube công khai
    if settings.GEMINI_API_KEY:
        try:
            from google.genai import types

            client = get_genai_client()
            res = client.models.generate_content(
                model=settings.GEMINI_MODEL_TEXT,
                contents=[
                    types.Part.from_uri(file_uri=canonical_url, mime_type="video/*"),
                    (
                        "Hãy phân tích chi tiết nội dung video YouTube này bằng tiếng Việt. "
                        "Ghi rõ các mốc thời gian quan trọng (MM:SS), các nguyên lý cốt lõi, số liệu, "
                        "bước thực hiện hoặc lịch trình/giáo án được hướng dẫn trong video."
                    ),
                ],
                config=types.GenerateContentConfig(temperature=0.2),
            )
            ai_video_notes = _clean_whitespace(res.text or "")
            if ai_video_notes:
                if extra_notes and extra_notes.strip():
                    ai_video_notes = f"[Ghi chú người dùng]: {extra_notes.strip()}\n\n{ai_video_notes}"
                return title, ai_video_notes, build_text_chunks(ai_video_notes, default_prefix="Nội dung video")
        except Exception as exc:
            logger.warning(f"Gemini YouTube URI analysis fallback lỗi: {exc}")

    # Fallback cuối cùng nếu offline hoặc video tắt phụ đề và chưa có API key
    fallback_body = (
        f"Nguồn video YouTube: {title}\nURL: {canonical_url}\n"
        + (f"Ghi chú mô tả của người dùng:\n{extra_notes.strip()}" if extra_notes and extra_notes.strip() else
           "Lưu ý: Video này hiện không mở phụ đề tự động. Bạn có thể dán thêm tóm tắt/mục lục video vào phần Ghi chú để AI phân tích sâu hơn.")
    )
    return title, fallback_body, build_text_chunks(fallback_body, default_prefix="Thông tin video")


class _SimpleHTMLTextExtractor(HTMLParser):
    """Bộ lọc HTML thuần Python dự phòng khi chưa cài BeautifulSoup."""
    SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "header", "aside", "form"}

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._in_title = False
        self.title_parts: list[str] = []
        self.text_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        if t in self.SKIP_TAGS:
            self._skip_depth += 1
        elif t == "title":
            self._in_title = True
        elif t in {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "tr", "section", "article"}:
            self.text_parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        elif t == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)
        elif self._skip_depth == 0:
            s = data.strip()
            if s:
                self.text_parts.append(s + " ")


def extract_from_web_url(url: str, extra_notes: Optional[str] = None) -> tuple[str, str, list[dict[str, Any]]]:
    """Tải và trích xuất nội dung bài viết Web sạch sẽ."""
    u = url.strip()
    if not u.startswith(("http://", "https://")):
        u = "https://" + u

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36"
        )
    }
    resp = httpx.get(u, headers=headers, follow_redirects=True, timeout=12.0)
    resp.raise_for_status()
    html_text = resp.text

    title = ""
    body_text = ""
    try:
        from bs4 import BeautifulSoup  # type: ignore

        soup = BeautifulSoup(html_text, "html.parser")
        if soup.title and soup.title.string:
            title = soup.title.string.strip()
        for tag in soup(["script", "style", "noscript", "svg", "nav", "footer", "header", "aside", "form"]):
            tag.decompose()
        main_node = soup.find("article") or soup.find("main") or soup.body or soup
        lines = [el.get_text(" ", strip=True) for el in main_node.find_all(["h1", "h2", "h3", "p", "li", "blockquote"])]
        body_text = "\n\n".join(line for line in lines if len(line) > 15)
        if not body_text:
            body_text = main_node.get_text("\n", strip=True)
    except Exception:
        parser = _SimpleHTMLTextExtractor()
        parser.feed(html_text)
        title = " ".join(parser.title_parts).strip()
        body_text = "".join(parser.text_parts)

    cleaned = _clean_whitespace(body_text)
    if extra_notes and extra_notes.strip():
        cleaned = f"[Ghi chú người dùng]: {extra_notes.strip()}\n\n{cleaned}"
    final_title = (title or urlparse(u).netloc or "Bài viết Web")[:280]
    return final_title, cleaned, build_text_chunks(cleaned, default_prefix="Mục")


# ==========================================================
# 4. TÓM TẮT NGUỒN TÀI LIỆU KIỂU NOTEBOOKLM (SOURCE GUIDE)
# ==========================================================
def build_fallback_source_summary(default_title: str, content_text: str) -> tuple[str, str, list[str]]:
    cleaned = _clean_whitespace(content_text)
    if not cleaned:
        return default_title, "Tài liệu đã được lưu nhưng chưa có nhiều văn bản trích xuất.", []

    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", cleaned) if len(s.strip()) >= 25]
    summary = " ".join(sentences[:3])[:450] if sentences else cleaned[:400]
    key_points = [s[:180] for s in sentences[3:7] if len(s) >= 30]
    if not key_points and sentences:
        key_points = [s[:180] for s in sentences[:3]]
    return default_title[:280], summary, key_points[:5]


def summarize_source_with_ai(default_title: str, content_text: str, source_type: str) -> tuple[str, str, list[str]]:
    """Sinh bản tóm tắt Source Guide + các điểm cốt lõi ngay khi người dùng thêm tài liệu."""
    if not content_text.strip():
        return build_fallback_source_summary(default_title, content_text)

    if not settings.GEMINI_API_KEY:
        return build_fallback_source_summary(default_title, content_text)

    try:
        from google.genai import types

        client = get_genai_client()
        excerpt = content_text[:18000]
        prompt = f"""
Bạn là trợ lý phân tích tài liệu kiểu NotebookLM.
Hãy tóm tắt nguồn tài liệu ({source_type}) dưới đây bằng tiếng Việt ngắn gọn, súc tích để phục vụ việc lập kế hoạch phát triển cá nhân:
- Tiêu đề gốc: "{default_title}"
- Nội dung trích xuất:
\"\"\"
{excerpt}
\"\"\"
Yêu cầu:
1. title: Giữ hoặc làm gọn tiêu đề dễ hiểu (tối đa 120 ký tự).
2. summary: Tóm tắt 2-3 câu nêu rõ tài liệu này hướng dẫn điều gì, phương pháp/lộ trình cốt lõi là gì.
3. key_points: Rút ra 3-5 ý quan trọng nhất (nguyên lý, con số, tần suất, bước thực hiện) có thể áp dụng cá nhân hóa.
"""
        res = client.models.generate_content(
            model=settings.GEMINI_MODEL_TEXT,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=GeminiSourceSummarySchema,
                temperature=0.2,
            ),
        )
        parsed = GeminiSourceSummarySchema.model_validate_json(res.text)
        final_title = (parsed.title.strip() or default_title)[:280]
        return final_title, parsed.summary.strip(), [kp.strip() for kp in parsed.key_points if kp.strip()][:5]
    except Exception as exc:
        logger.warning(f"Không gọi được Gemini để tóm tắt nguồn, dùng tóm tắt trích xuất Python: {exc}")
        return build_fallback_source_summary(default_title, content_text)


# ==========================================================
# 5. TRUY XUẤT NGỮ CẢNH CÓ TRÍCH DẪN (NOTEBOOKLM GROUNDING)
# ==========================================================
def _tokenize_vi(text: str) -> list[str]:
    lowered = text.lower()
    # Giữ cả từ có dấu lẫn không dấu để bắt khớp chính xác tiếng Việt
    tokens = re.findall(r"\w+", lowered)
    no_accent = "".join(
        ch for ch in unicodedata.normalize("NFD", lowered) if unicodedata.category(ch) != "Mn"
    )
    tokens_ascii = re.findall(r"\w+", no_accent)
    combined = [t for t in (tokens + tokens_ascii) if len(t) >= 2]
    return combined


def retrieve_notebook_context(
    sources: list[KnowledgeSource],
    query: str,
    max_chunks: int = 8,
) -> tuple[str, list[dict[str, str]]]:
    """
    Kết hợp toàn bộ Source Guides (tóm tắt + ý chính của mọi nguồn đang bật)
    cùng Top-K phân đoạn chi tiết khớp nhất với câu hỏi của người dùng (BM25-lite).
    Trả về (context_prompt_block, candidate_citations).
    """
    active_sources = [s for s in sources if s.is_active]
    if not active_sources:
        return "", []

    overview_lines = ["=== TỔNG QUAN CÁC TÀI LIỆU NGƯỜI DÙNG ĐÍNH KÈM (NOTEBOOK SOURCES) ==="]
    all_chunks: list[dict[str, Any]] = []

    for src in active_sources:
        kps = []
        try:
            kps = json.loads(src.key_points_json or "[]")
        except Exception:
            kps = []
        kp_str = "; ".join(kps[:5]) if kps else "Không có"
        overview_lines.append(
            f"- Nguồn #{src.id} [{src.source_type.upper()}]: \"{src.title}\"\n"
            f"  + Tóm tắt: {src.summary or 'Chưa có tóm tắt'}\n"
            f"  + Ý cốt lõi: {kp_str}"
        )

        try:
            raw_chunks = json.loads(src.chunks_json or "[]")
        except Exception:
            raw_chunks = []
        if not raw_chunks and src.content_text:
            raw_chunks = build_text_chunks(src.content_text)

        for ch in raw_chunks:
            txt = str(ch.get("text", "")).strip()
            if txt:
                all_chunks.append(
                    {
                        "source_id": src.id,
                        "source_title": src.title,
                        "locator": str(ch.get("locator", "Nội dung")),
                        "text": txt,
                    }
                )

    if not all_chunks:
        return "\n".join(overview_lines), []

    q_tokens = set(_tokenize_vi(query))
    scored: list[tuple[float, int, dict[str, Any]]] = []
    total_docs = max(1, len(all_chunks))

    # Tính IDF đơn giản trên tập đoạn của người dùng
    df: dict[str, int] = {}
    chunk_token_sets: list[set[str]] = []
    for ch in all_chunks:
        tset = set(_tokenize_vi(ch["text"]))
        chunk_token_sets.append(tset)
        for tok in q_tokens.intersection(tset):
            df[tok] = df.get(tok, 0) + 1

    for idx, (ch, tset) in enumerate(zip(all_chunks, chunk_token_sets)):
        score = 0.0
        for tok in q_tokens:
            if tok in tset:
                idf = math.log(1.0 + (total_docs - df.get(tok, 0) + 0.5) / (df.get(tok, 0) + 0.5))
                score += max(0.2, idf)
        # Ưu tiên nhẹ các đoạn mở đầu tài liệu nếu câu hỏi mang tính tổng quát ("lên kế hoạch từ tài liệu này")
        if score == 0.0 and idx < 4:
            score = 0.15 - (idx * 0.02)
        scored.append((score, -idx, ch))

    scored.sort(reverse=True)
    selected = [item[2] for item in scored[:max_chunks]]

    detail_lines = ["\n=== TRÍCH ĐOẠN CHI TIẾT TỪ TÀI LIỆU (DÙNG ĐỂ CÁ NHÂN HÓA & TRÍCH DẪN) ==="]
    candidate_citations: list[dict[str, str]] = []
    for ch in selected:
        detail_lines.append(
            f"[Nguồn: {ch['source_title']} | Vị trí: {ch['locator']}]\n{ch['text'][:1100]}"
        )
        candidate_citations.append(
            {
                "source_title": ch["source_title"],
                "locator": ch["locator"],
                "snippet": ch["text"][:200] + ("..." if len(ch["text"]) > 200 else ""),
            }
        )

    return "\n".join(overview_lines + detail_lines), candidate_citations[:4]
