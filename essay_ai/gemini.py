"""Gemini API 呼叫與多媒體轉換工具。"""

from __future__ import annotations

import io
from collections.abc import Iterator
from functools import lru_cache

from google import genai
from google.genai import types
from PIL import Image


MISSING_API_KEY_MESSAGE = (
    "錯誤：尚未設定 Gemini API Key。"
    "請在環境變數 GEMINI_API_KEY 或 .streamlit/secrets.toml 中設定後再使用。"
)


@lru_cache(maxsize=4)
def create_client(api_key: str) -> genai.Client | None:
    """建立 Gemini client。"""
    if not api_key:
        return None
    return genai.Client(api_key=api_key)


def to_part(pil_img: Image.Image) -> types.Part:
    """PIL Image -> google.genai Part，自動處理 RGBA/P 模式。"""
    if pil_img.mode in ("RGBA", "P", "LA"):
        pil_img = pil_img.convert("RGB")

    buffer = io.BytesIO()
    pil_img.save(buffer, format="JPEG")
    return types.Part.from_bytes(data=buffer.getvalue(), mime_type="image/jpeg")


def pdf_to_part(pdf_bytes: bytes) -> types.Part:
    """PDF bytes -> google.genai Part。"""
    return types.Part.from_bytes(data=pdf_bytes, mime_type="application/pdf")


def stream_content(
    client: genai.Client | None,
    model: str,
    prompt: str,
    img_parts: list[types.Part] | None = None,
) -> Iterator[str]:
    """串流 Gemini 回覆，供 st.write_stream 使用。"""
    if client is None:
        yield MISSING_API_KEY_MESSAGE
        return

    try:
        contents = (img_parts or []) + [prompt]
        for chunk in client.models.generate_content_stream(model=model, contents=contents):
            if chunk.text:
                yield chunk.text
    except Exception as exc:
        yield f"錯誤：{exc}"


def call_content(
    client: genai.Client | None,
    model: str,
    prompt: str,
    img_parts: list[types.Part] | None = None,
) -> str:
    """非串流 Gemini 呼叫，適合 OCR 後續處理。"""
    if client is None:
        return MISSING_API_KEY_MESSAGE

    try:
        contents = (img_parts or []) + [prompt]
        response = client.models.generate_content(model=model, contents=contents)
        return response.text or ""
    except Exception as exc:
        return f"錯誤：{exc}"
