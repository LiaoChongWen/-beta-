"""上傳檔案處理與預覽顯示。"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import io

from google.genai import types
from PIL import Image

from essay_ai.gemini import pdf_to_part, to_part


@dataclass
class UploadAsset:
    """單一上傳檔案的處理結果。"""

    asset_id: str
    name: str
    kind: str
    size_bytes: int
    part: types.Part
    preview_image: Image.Image | None = None


def build_upload_signature(files) -> str:
    """用檔案內容建立穩定簽章，避免同名檔被誤判。"""
    normalized_files = normalize_uploaded_files(files)
    signature_chunks = []

    for index, file in enumerate(normalized_files):
        file_bytes = file.getvalue()
        content_hash = hashlib.sha1(file_bytes).hexdigest()[:12]
        signature_chunks.append(f"{index}:{file.name}:{file.type}:{len(file_bytes)}:{content_hash}")

    return "|".join(signature_chunks)


def normalize_uploaded_files(files) -> list:
    """將單一檔案或多檔案輸入轉成 list。"""
    if not files:
        return []

    if not isinstance(files, list):
        files = list(files) if isinstance(files, tuple) else [files]

    return files


def prepare_upload_assets(files) -> list[UploadAsset]:
    """處理上傳的圖片或 PDF，回傳 Gemini 可用的 assets。"""
    assets: list[UploadAsset] = []
    normalized_files = normalize_uploaded_files(files)
    if not normalized_files:
        return assets

    for index, file in enumerate(normalized_files, start=1):
        file_bytes = file.getvalue()
        asset_id = f"asset_{index}_{file.name}"

        if file.type == "application/pdf":
            assets.append(
                UploadAsset(
                    asset_id=asset_id,
                    name=file.name,
                    kind="pdf",
                    size_bytes=len(file_bytes),
                    part=pdf_to_part(file_bytes),
                )
            )
            continue

        pil_image = Image.open(io.BytesIO(file_bytes))
        pil_image.load()
        preview_image = pil_image.copy()
        assets.append(
            UploadAsset(
                asset_id=asset_id,
                name=file.name,
                kind="image",
                size_bytes=len(file_bytes),
                part=to_part(pil_image),
                preview_image=preview_image,
            )
        )

    return assets


def sort_assets_by_order(assets: list[UploadAsset], order_map: dict[str, int]) -> list[UploadAsset]:
    """依照使用者指定順序排序圖片。"""
    return sorted(assets, key=lambda asset: (order_map.get(asset.asset_id, 999), asset.asset_id))


def validate_order_map(order_map: dict[str, int], expected_count: int) -> bool:
    """檢查排序值是否為 1..N 且不重複。"""
    values = sorted(order_map.values())
    return values == list(range(1, expected_count + 1))


def summarize_assets(assets: list[UploadAsset]) -> dict[str, int]:
    """統計上傳資產摘要。"""
    return {
        "total_files": len(assets),
        "image_files": sum(asset.kind == "image" for asset in assets),
        "pdf_files": sum(asset.kind == "pdf" for asset in assets),
        "total_size_bytes": sum(asset.size_bytes for asset in assets),
    }
