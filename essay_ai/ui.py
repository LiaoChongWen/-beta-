"""前端樣式與呈現輔助。"""

from __future__ import annotations

from html import escape

import streamlit as st

from essay_ai.state import ALL_RESULT_KEYS
from essay_ai.uploads import UploadAsset


def inject_base_styles():
    """注入整體視覺樣式。"""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;500;700&family=Noto+Serif+TC:wght@600;700&display=swap');

        html, body, [class*="css"]  {
            font-family: "Noto Sans TC", sans-serif;
        }

        .stApp {
            background:
                radial-gradient(circle at top right, rgba(220, 188, 157, 0.28), transparent 24rem),
                linear-gradient(180deg, #f7f2ea 0%, #f3ede4 42%, #efe6db 100%);
            color: #2f241b;
        }

        .block-container {
            padding-top: 2rem;
            padding-bottom: 3rem;
        }

        h1, h2, h3 {
            font-family: "Noto Serif TC", serif;
            color: #3f2c1e;
            letter-spacing: 0.02em;
        }

        div[data-baseweb="tab-list"] {
            gap: 0.45rem;
            padding: 0.35rem;
            background: rgba(255, 250, 245, 0.8);
            border: 1px solid rgba(122, 89, 63, 0.12);
            border-radius: 999px;
        }

        div[data-baseweb="tab"] {
            border-radius: 999px;
            padding: 0.45rem 1rem;
            height: auto;
        }

        div[data-baseweb="tab"][aria-selected="true"] {
            background: linear-gradient(135deg, #6b4b35 0%, #8a674d 100%);
            color: #fffaf5;
        }

        .stButton > button {
            border-radius: 999px;
            border: 1px solid rgba(108, 74, 49, 0.22);
            background: rgba(255, 250, 245, 0.95);
            color: #3f2c1e;
            font-weight: 700;
            transition: transform 0.18s ease, box-shadow 0.18s ease;
        }

        .stButton > button:hover {
            transform: translateY(-1px);
            box-shadow: 0 8px 20px rgba(79, 54, 35, 0.08);
        }

        .essay-hero {
            padding: 1.4rem 1.5rem;
            margin-bottom: 1rem;
            border-radius: 24px;
            border: 1px solid rgba(122, 89, 63, 0.14);
            background: linear-gradient(135deg, rgba(255, 250, 245, 0.92) 0%, rgba(248, 238, 225, 0.94) 100%);
            box-shadow: 0 18px 40px rgba(77, 55, 39, 0.08);
        }

        .essay-hero-badge {
            display: inline-block;
            padding: 0.28rem 0.72rem;
            border-radius: 999px;
            background: rgba(107, 75, 53, 0.1);
            color: #6b4b35;
            font-size: 0.88rem;
            font-weight: 700;
            margin-bottom: 0.9rem;
        }

        .essay-hero-title {
            font-family: "Noto Serif TC", serif;
            font-size: 1.7rem;
            line-height: 1.35;
            color: #38251a;
            margin-bottom: 0.45rem;
        }

        .essay-hero-copy {
            color: #6e5848;
            font-size: 1rem;
            line-height: 1.75;
            max-width: 54rem;
        }

        .essay-status-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
            gap: 0.8rem;
            margin: 0.4rem 0 1.1rem;
        }

        .essay-status-card {
            border-radius: 20px;
            padding: 1rem 1.05rem;
            border: 1px solid rgba(122, 89, 63, 0.12);
            background: rgba(255, 251, 247, 0.82);
        }

        .essay-status-label {
            font-size: 0.83rem;
            color: #8a6f59;
            margin-bottom: 0.35rem;
        }

        .essay-status-value {
            font-size: 1.02rem;
            font-weight: 700;
            color: #38251a;
            line-height: 1.45;
        }

        .essay-topic-panel {
            border-radius: 24px;
            padding: 1.2rem 1.15rem;
            border: 1px solid rgba(122, 89, 63, 0.14);
            background: rgba(255, 250, 245, 0.9);
            box-shadow: 0 14px 32px rgba(77, 55, 39, 0.06);
            margin-bottom: 0.9rem;
        }

        .essay-topic-label {
            font-size: 0.8rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #9d7d63;
            margin-bottom: 0.55rem;
        }

        .essay-topic-value {
            font-size: 1rem;
            line-height: 1.8;
            color: #3a2a20;
        }

        .essay-file-chip {
            display: inline-block;
            margin: 0.22rem 0.35rem 0 0;
            padding: 0.3rem 0.75rem;
            border-radius: 999px;
            background: rgba(107, 75, 53, 0.09);
            color: #5c4330;
            font-size: 0.86rem;
            border: 1px solid rgba(107, 75, 53, 0.1);
        }

        .essay-signal {
            margin: 0.35rem 0 0.85rem;
            padding: 0.8rem 0.9rem;
            border-radius: 18px;
            border: 1px solid rgba(122, 89, 63, 0.12);
            font-size: 0.93rem;
            line-height: 1.6;
        }

        .essay-signal--info {
            background: rgba(252, 248, 243, 0.92);
            color: #594233;
        }

        .essay-signal--ok {
            background: rgba(237, 247, 239, 0.95);
            color: #28563b;
            border-color: rgba(55, 119, 76, 0.18);
        }

        .essay-signal--warn {
            background: rgba(255, 245, 226, 0.95);
            color: #7a4d18;
            border-color: rgba(181, 117, 27, 0.2);
        }

        .essay-mini-note {
            font-size: 0.85rem;
            color: #8f735d;
            margin-top: 0.2rem;
        }

        .essay-summary-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
            gap: 0.7rem;
            margin: 0.45rem 0 0.95rem;
        }

        .essay-summary-card {
            border-radius: 18px;
            padding: 0.8rem 0.9rem;
            background: rgba(255, 251, 247, 0.82);
            border: 1px solid rgba(122, 89, 63, 0.12);
        }

        .essay-summary-label {
            font-size: 0.78rem;
            color: #92745e;
            margin-bottom: 0.28rem;
        }

        .essay-summary-value {
            font-size: 1rem;
            color: #37261b;
            font-weight: 700;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero(topic_ready: bool):
    """頁面上方主視覺說明。"""
    status_text = "題目已準備好" if topic_ready else "先完成題目輸入"
    st.markdown(
        f"""
        <section class="essay-hero">
            <div class="essay-hero-badge">{status_text}</div>
            <div class="essay-hero-title">把審題、OCR、批閱與範文生成放進同一個寫作工作台</div>
            <div class="essay-hero-copy">
                這個介面現在會保留每次辨識與生成的結果，方便你先整理題目、再批閱作文，
                不需要因為頁面 rerun 就重新來過。
            </div>
        </section>
        """,
        unsafe_allow_html=True,
    )


def render_status_cards(topic: str, has_essay_ocr: bool, has_saved_output: bool):
    """顯示目前工作台狀態。"""
    topic_status = "已設定" if topic else "待輸入"
    topic_length = f"{len(topic.replace(chr(10), '').strip())} 字" if topic else "0 字"
    ocr_status = "已產生草稿" if has_essay_ocr else "尚未產生"
    output_status = "有保留結果" if has_saved_output else "尚未生成"

    st.markdown(
        f"""
        <section class="essay-status-grid">
            <div class="essay-status-card">
                <div class="essay-status-label">題目狀態</div>
                <div class="essay-status-value">{topic_status}</div>
            </div>
            <div class="essay-status-card">
                <div class="essay-status-label">題目長度</div>
                <div class="essay-status-value">{topic_length}</div>
            </div>
            <div class="essay-status-card">
                <div class="essay-status-label">作文 OCR</div>
                <div class="essay-status-value">{ocr_status}</div>
            </div>
            <div class="essay-status-card">
                <div class="essay-status-label">最近輸出</div>
                <div class="essay-status-value">{output_status}</div>
            </div>
        </section>
        """,
        unsafe_allow_html=True,
    )


def render_topic_panel(topic: str):
    """右側顯示目前題目摘要。"""
    if topic:
        topic_text = escape(topic).replace("\n", "<br>")
    else:
        topic_text = "尚未設定題目，完成上方步驟後這裡會顯示目前正在分析的作文題目。"

    st.markdown(
        f"""
        <section class="essay-topic-panel">
            <div class="essay-topic-label">Current Topic</div>
            <div class="essay-topic-value">{topic_text}</div>
        </section>
        """,
        unsafe_allow_html=True,
    )


def render_upload_gallery(assets: list[UploadAsset], section_name: str):
    """顯示上傳檔案摘要與圖片預覽。"""
    if not assets:
        return

    st.markdown(f"#### {section_name}")

    image_assets = [asset for asset in assets if asset.preview_image is not None]
    pdf_assets = [asset for asset in assets if asset.preview_image is None]

    if image_assets:
        preview_columns = st.columns(min(3, len(image_assets)))
        for index, asset in enumerate(image_assets):
            with preview_columns[index % len(preview_columns)]:
                st.image(asset.preview_image, caption=f"{index + 1}. {asset.name}", use_container_width=True)

    if pdf_assets:
        chips = "".join(
            (
                f"<span class='essay-file-chip'>PDF · {escape(asset.name)}"
                f" · {format_file_size(asset.size_bytes)}</span>"
            )
            for asset in pdf_assets
        )
        st.markdown(chips, unsafe_allow_html=True)


def render_result_panel(
    title: str,
    text: str,
    panel_key: str,
    show_word_count: bool = False,
    source_label: str | None = None,
    freshness_message: str | None = None,
    freshness_tone: str = "info",
    updated_at: str | None = None,
):
    """顯示結果內容、字數與可複製區塊。"""
    if not text:
        return

    with st.container(border=True):
        st.subheader(title)

        if text.startswith("錯誤："):
            st.error(text)
            return

        if source_label:
            st.caption(f"來源：{source_label}")

        if updated_at:
            st.caption(f"更新時間：{updated_at}")

        if freshness_message:
            render_signal(freshness_message, tone=freshness_tone)

        if show_word_count:
            char_count = len(text.replace(" ", "").replace("\n", ""))
            st.caption(f"字數約：{char_count:,} 字")

        st.markdown(text)
        with st.expander("顯示可複製文字"):
            st.code(text, language=None)
            st.download_button(
                "下載文字檔",
                data=text,
                file_name=f"{panel_key}.txt",
                mime="text/plain",
                key=f"download_{panel_key}",
                use_container_width=True,
            )


def render_signal(message: str, tone: str = "info"):
    """顯示風格化提示訊息。"""
    safe_tone = tone if tone in {"info", "ok", "warn"} else "info"
    st.markdown(
        f"<div class='essay-signal essay-signal--{safe_tone}'>{escape(message)}</div>",
        unsafe_allow_html=True,
    )


def render_text_metrics(title: str, text: str, helper_text: str | None = None):
    """顯示文字長度與段落統計。"""
    normalized = text.strip()
    char_count = len(normalized.replace(" ", "").replace("\n", ""))
    line_count = len([line for line in normalized.splitlines() if line.strip()]) if normalized else 0
    paragraph_count = len([part for part in normalized.split("\n\n") if part.strip()]) if normalized else 0

    with st.container(border=True):
        st.markdown(f"#### {title}")
        col1, col2, col3 = st.columns(3)
        col1.metric("字數", char_count)
        col2.metric("段落", paragraph_count)
        col3.metric("行數", line_count)
        if helper_text:
            st.markdown(f"<div class='essay-mini-note'>{escape(helper_text)}</div>", unsafe_allow_html=True)


def render_upload_summary(stats: dict[str, int], helper_text: str | None = None):
    """顯示上傳資產的摘要卡。"""
    total_size = format_file_size(stats["total_size_bytes"])
    st.markdown(
        f"""
        <section class="essay-summary-grid">
            <div class="essay-summary-card">
                <div class="essay-summary-label">總檔案</div>
                <div class="essay-summary-value">{stats["total_files"]}</div>
            </div>
            <div class="essay-summary-card">
                <div class="essay-summary-label">圖片</div>
                <div class="essay-summary-value">{stats["image_files"]}</div>
            </div>
            <div class="essay-summary-card">
                <div class="essay-summary-label">PDF</div>
                <div class="essay-summary-value">{stats["pdf_files"]}</div>
            </div>
            <div class="essay-summary-card">
                <div class="essay-summary-label">總大小</div>
                <div class="essay-summary-value">{total_size}</div>
            </div>
        </section>
        """,
        unsafe_allow_html=True,
    )
    if helper_text:
        st.markdown(f"<div class='essay-mini-note'>{escape(helper_text)}</div>", unsafe_allow_html=True)


def render_sidebar_summary(topic: str, result_statuses: list[dict[str, str]]):
    """側邊欄狀態摘要。"""
    result_count = sum(bool(st.session_state.get(key)) for key in ALL_RESULT_KEYS)
    topic_state = "已設定" if topic else "尚未設定"
    review_state = "已完成" if st.session_state.get("review_result") else "尚未批閱"

    st.header("工作台狀態")
    st.caption("這次對話中的 OCR 草稿與 AI 結果都會先保留在頁面上。")
    st.markdown(f"目前題目：`{topic_state}`")
    st.markdown(f"批閱狀態：`{review_state}`")
    st.markdown(f"已保存輸出：`{result_count}` 份")

    if result_statuses:
        st.markdown("#### 最近輸出")
        for status in result_statuses:
            label = status["label"]
            updated_at = status["updated_at"] or "未產生"
            st.markdown(f"- {label}：`{updated_at}`")


def format_file_size(size_bytes: int) -> str:
    """將檔案大小轉成人類可讀格式。"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes / (1024 * 1024):.1f} MB"
