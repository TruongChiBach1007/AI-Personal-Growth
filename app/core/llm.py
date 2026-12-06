"""
Trình quản lý khởi tạo AI Client thống nhất cho toàn bộ Backend.
Hỗ trợ 2 nhà cung cấp (chọn qua AI_PROVIDER trong .env):
- AI_PROVIDER="groq": Gọi Groq Cloud API (miễn phí, tốc độ cao, không tốn RAM máy).
- AI_PROVIDER="gemini": Gemini Developer API (AIza...) hoặc Vertex AI Express (AQ....).
"""
import base64
import json
import logging
import types as py_types
from dataclasses import dataclass
from typing import Any, Optional, Union, get_args, get_origin

import httpx
from pydantic import BaseModel

from app.core.config import settings

logger = logging.getLogger(__name__)


def _unwrap_optional(tp: Any) -> Any:
    origin = get_origin(tp)
    union_type = getattr(py_types, "UnionType", None)
    if origin is Union or (union_type is not None and origin is union_type):
        args = [a for a in get_args(tp) if a is not type(None)]
        return args[0] if args else tp
    return tp


def _schema_to_example(tp: Any, depth: int = 0) -> Any:
    if depth > 2:
        return "..."
    tp = _unwrap_optional(tp)
    origin = get_origin(tp)
    if origin is list:
        args = get_args(tp)
        return [_schema_to_example(args[0], depth + 1)] if args else []
    if str(origin).endswith("Literal"):
        args = get_args(tp)
        return args[0] if args else "string"
    if isinstance(tp, type) and issubclass(tp, BaseModel):
        return {
            name: _schema_to_example(field.annotation, depth + 1)
            for name, field in tp.model_fields.items()
        }
    if tp is int:
        return 0
    if tp is float:
        return 0.85
    if tp is bool:
        return False
    return "string"


def _coerce_to_schema(value: Any, tp: Any) -> Any:
    """Chuẩn hóa nhẹ JSON trả về từ LLM để tránh lỗi vặt như '' thay cho []."""
    if value is None:
        return None
    tp = _unwrap_optional(tp)
    origin = get_origin(tp)
    if origin is list:
        elem_tp = get_args(tp)[0] if get_args(tp) else Any
        if isinstance(value, str):
            items = [s.strip() for s in value.split("\n") if s.strip()] if value.strip() else []
        elif isinstance(value, list):
            items = value
        else:
            items = [value]
        return [_coerce_to_schema(x, elem_tp) for x in items]
    if isinstance(tp, type) and issubclass(tp, BaseModel) and isinstance(value, dict):
        out = dict(value)
        for name, field in tp.model_fields.items():
            if name in out:
                out[name] = _coerce_to_schema(out[name], field.annotation)
        return out
    if tp is str and isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return value


def _prepare_groq_image(raw_bytes: bytes, mime: str) -> tuple[bytes, str]:
    """Tự động thu gọn & nén ảnh nếu dung lượng lớn để không vượt giới hạn base64 của Groq Vision."""
    if len(raw_bytes) <= 1_400_000 and mime in ("image/jpeg", "image/png", "image/webp"):
        return raw_bytes, mime
    try:
        import io
        from PIL import Image

        img = Image.open(io.BytesIO(raw_bytes))
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")
        max_side = 1280
        if max(img.size) > max_side:
            img.thumbnail((max_side, max_side))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=82, optimize=True)
        return buf.getvalue(), "image/jpeg"
    except Exception:
        return raw_bytes, mime or "image/jpeg"


def _extract_json_block(text: str) -> str:
    s = text.strip()
    if s.startswith("```"):
        lines = s.splitlines()
        if len(lines) >= 2 and lines[-1].strip() == "```":
            s = "\n".join(lines[1:-1]).strip()
    if not s.startswith("{"):
        start = s.find("{")
        end = s.rfind("}")
        if start != -1 and end != -1 and end > start:
            s = s[start : end + 1]
    return s


@dataclass
class _CompatResponse:
    text: str


class _GroqModelsAdapter:
    """Adapter tương thích `client.models.generate_content(...)` dùng Groq OpenAI-compatible API."""

    def __init__(self, api_key: str, base_url: str = "https://api.groq.com/openai/v1", timeout: float = 90.0):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def generate_content(
        self,
        model: str,
        contents: Any,
        config: Optional[Any] = None,
    ) -> _CompatResponse:
        text_parts: list[str] = []
        image_urls: list[str] = []

        items = contents if isinstance(contents, list) else [contents]
        for item in items:
            if isinstance(item, str):
                text_parts.append(item)
            elif hasattr(item, "inline_data") and getattr(item, "inline_data", None) is not None:
                inline = item.inline_data
                mime = getattr(inline, "mime_type", "") or ""
                data = getattr(inline, "data", None)
                if data and mime.startswith("image/"):
                    raw_bytes = data if isinstance(data, (bytes, bytearray)) else bytes(data)
                    proc_bytes, proc_mime = _prepare_groq_image(raw_bytes, mime)
                    b64 = base64.b64encode(proc_bytes).decode("ascii")
                    image_urls.append(f"data:{proc_mime};base64,{b64}")
            elif hasattr(item, "text") and getattr(item, "text", None):
                text_parts.append(str(item.text))

        system_parts: list[str] = []
        system_inst = getattr(config, "system_instruction", None) if config is not None else None
        if system_inst:
            system_parts.append(str(system_inst))

        schema = getattr(config, "response_schema", None) if config is not None else None
        mime_type = getattr(config, "response_mime_type", None) if config is not None else None
        wants_json = (mime_type == "application/json") or (schema is not None)

        if schema is not None and isinstance(schema, type) and issubclass(schema, BaseModel):
            example_json = json.dumps(_schema_to_example(schema), ensure_ascii=False)
            system_parts.append(
                "BẮT BUỘC CHỈ TRẢ VỀ 1 OBJECT JSON DỮ LIỆU THẬT theo đúng các tên trường trong mẫu sau "
                "(các trường dạng mảng [...] phải luôn là JSON array, không để chuỗi rỗng; "
                "nếu chưa tạo kế hoạch thì đặt proposed_plan = null):\n"
                f"{example_json}"
            )
        elif wants_json:
            system_parts.append("BẮT BUỘC CHỈ TRẢ VỀ 1 OBJECT JSON HỢP LỆ.")

        messages: list[dict[str, Any]] = []
        if system_parts:
            messages.append({"role": "system", "content": "\n\n".join(system_parts)})

        prompt_text = "\n\n".join(text_parts)
        if image_urls:
            user_content: Any = [{"type": "text", "text": prompt_text}]
            for url in image_urls:
                user_content.append({"type": "image_url", "image_url": {"url": url}})
            target_model = settings.GROQ_MODEL_VISION
        else:
            user_content = prompt_text
            target_model = settings.GROQ_MODEL_TEXT

        messages.append({"role": "user", "content": user_content})

        temp = getattr(config, "temperature", None) if config is not None else None
        payload: dict[str, Any] = {
            "model": target_model,
            "messages": messages,
            "temperature": float(temp) if temp is not None else 0.3,
            "max_tokens": 512 if image_urls else 2048,
        }
        if wants_json:
            payload["response_format"] = {"type": "json_object"}

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=self.timeout) as http:
            resp = http.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
            if resp.status_code in (400, 422) and "response_format" in payload:
                logger.warning("Groq Vision rejected json_object response_format; retrying with prompt-only JSON.")
                payload.pop("response_format", None)
                resp = http.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        content = (data["choices"][0]["message"].get("content") or "").strip()
        if wants_json:
            content = _extract_json_block(content)

        if schema is not None and isinstance(schema, type) and issubclass(schema, BaseModel):
            try:
                parsed_obj = json.loads(content)
                content = json.dumps(_coerce_to_schema(parsed_obj, schema), ensure_ascii=False)
            except Exception:
                pass

        return _CompatResponse(text=content)


class _GroqClientAdapter:
    def __init__(self, api_key: str):
        self.models = _GroqModelsAdapter(api_key=api_key)


def get_genai_client():
    """Khởi tạo AI Client theo AI_PROVIDER (groq hoặc gemini)."""
    provider = (settings.AI_PROVIDER or "groq").strip().lower()
    if provider == "groq":
        key = (settings.GROQ_API_KEY or "").strip()
        if not key:
            return None
        return _GroqClientAdapter(api_key=key)

    key = (settings.GEMINI_API_KEY or "").strip()
    if not key:
        return None

    from google import genai

    if key.startswith("AQ."):
        return genai.Client(api_key=key, vertexai=True)
    return genai.Client(api_key=key)


def describe_ai_key_mode() -> str:
    provider = (settings.AI_PROVIDER or "groq").strip().lower()
    if provider == "groq":
        return f"groq_api ({settings.GROQ_MODEL_TEXT})" if settings.GROQ_API_KEY else "unconfigured"
    key = (settings.GEMINI_API_KEY or "").strip()
    if not key:
        return "unconfigured"
    if key.startswith("AQ."):
        return "vertex_ai_express"
    return "gemini_developer_api"