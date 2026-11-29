"""
Trình quản lý khởi tạo Google GenAI Client thống nhất cho toàn bộ Backend.
Tự động hỗ trợ cả 2 loại khóa API:
- Khóa Google AI Studio truyền thống (bắt đầu bằng 'AIza...') -> Gemini Developer API
- Khóa Google Cloud Vertex AI Express Mode (bắt đầu bằng 'AQ....') -> Vertex AI API (vertexai=True)
"""
import logging
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


def get_genai_client():
    """Khởi tạo genai.Client đúng chế độ dựa theo định dạng GEMINI_API_KEY."""
    key = (settings.GEMINI_API_KEY or "").strip()
    if not key:
        return None

    from google import genai

    if key.startswith("AQ."):
        return genai.Client(api_key=key, vertexai=True)
    return genai.Client(api_key=key)


def describe_ai_key_mode() -> str:
    key = (settings.GEMINI_API_KEY or "").strip()
    if not key:
        return "unconfigured"
    if key.startswith("AQ."):
        return "vertex_ai_express"
    return "gemini_developer_api"
