"""集中管理 Streamlit session state。"""

from __future__ import annotations

import copy
from collections.abc import Iterable
from datetime import datetime
import hashlib

import streamlit as st


DEFAULT_SESSION_VALUES = {
    "_pending_widget_updates": {},
    "global_topic": "",
    "topic_ocr_text": "",
    "topic_file_signature": "",
    "topic_assets": [],
    "topic_text_input": "",
    "essay_manual_text": "",
    "essay_ocr_text": "",
    "essay_file_signature": "",
    "essay_assets": [],
    "essay_image_order": {},
    "guidance_result": "",
    "guidance_result_updated_at": "",
    "scoring_result": "",
    "scoring_result_updated_at": "",
    "review_result": "",
    "review_result_signature": "",
    "review_result_source_label": "",
    "review_result_updated_at": "",
    "sample_result": "",
    "sample_result_updated_at": "",
    "rewrite_text": "",
    "rewrite_result": "",
    "rewrite_result_signature": "",
    "rewrite_result_updated_at": "",
}

TOPIC_RESULT_KEYS = (
    "guidance_result",
    "scoring_result",
    "review_result",
    "sample_result",
)

ALL_RESULT_KEYS = TOPIC_RESULT_KEYS + ("rewrite_result",)
RESULT_TIMESTAMP_KEYS = (
    "guidance_result_updated_at",
    "scoring_result_updated_at",
    "review_result_updated_at",
    "sample_result_updated_at",
    "rewrite_result_updated_at",
)
TOPIC_RESULT_STATE_KEYS = TOPIC_RESULT_KEYS + (
    "guidance_result_updated_at",
    "scoring_result_updated_at",
    "review_result_updated_at",
    "sample_result_updated_at",
)


def initialize_session_state():
    """初始化應用程式所需的 state。"""
    for key, value in DEFAULT_SESSION_VALUES.items():
        if key not in st.session_state:
            st.session_state[key] = copy.deepcopy(value)


def apply_pending_widget_state_updates():
    """在 widget 建立前，套用延後的 widget state 更新。"""
    pending_updates = copy.deepcopy(st.session_state.get("_pending_widget_updates", {}))
    if not pending_updates:
        return

    st.session_state._pending_widget_updates = {}
    for key, value in pending_updates.items():
        st.session_state[key] = value


def reset_state(keys: Iterable[str]):
    """將指定的 state keys 重設為預設值。"""
    for key in keys:
        default_value = DEFAULT_SESSION_VALUES.get(key, "")
        st.session_state[key] = copy.deepcopy(default_value)


def queue_widget_state_updates(updates: dict[str, object]):
    """延後到下一輪 rerun 再更新 widget 綁定的 state。"""
    pending_updates = copy.deepcopy(st.session_state.get("_pending_widget_updates", {}))
    pending_updates.update(copy.deepcopy(updates))
    st.session_state._pending_widget_updates = pending_updates


def apply_topic(topic: str):
    """更新目前題目，並清除相依的 AI 結果。"""
    normalized_topic = topic.strip()
    previous_topic = st.session_state.get("global_topic", "")

    st.session_state.global_topic = normalized_topic
    queue_widget_state_updates({"topic_text_input": normalized_topic})

    if normalized_topic != previous_topic:
        reset_state(TOPIC_RESULT_STATE_KEYS + ("review_result_signature", "review_result_source_label"))


def sync_file_signature(signature_key: str, new_signature: str, reset_keys: Iterable[str]):
    """當上傳檔案變更時，重設相關 state。"""
    previous_signature = st.session_state.get(signature_key, "")
    if new_signature and new_signature != previous_signature:
        st.session_state[signature_key] = new_signature
        reset_state(reset_keys)


def ensure_order_state(order_key: str, asset_ids: list[str]):
    """確保圖片排序 state 與目前檔案清單同步。"""
    current_order_map = st.session_state.get(order_key)
    expected_order = {asset_id: index + 1 for index, asset_id in enumerate(asset_ids)}

    if not isinstance(current_order_map, dict):
        st.session_state[order_key] = expected_order
        return

    if list(current_order_map.keys()) != asset_ids:
        st.session_state[order_key] = expected_order


def update_order_value(order_key: str, asset_id: str, value: int):
    """更新單一圖片的排序值。"""
    current_order_map = dict(st.session_state.get(order_key, {}))
    current_order_map[asset_id] = value
    st.session_state[order_key] = current_order_map


def build_text_signature(*parts: str) -> str:
    """為文字內容建立穩定簽章，用來判斷結果是否過期。"""
    normalized_parts = [part.strip() for part in parts]
    raw_text = "||".join(normalized_parts)
    return hashlib.sha1(raw_text.encode("utf-8")).hexdigest()


def mark_result_updated(timestamp_key: str):
    """記錄某份結果最後更新時間。"""
    st.session_state[timestamp_key] = datetime.now().strftime("%H:%M:%S")
