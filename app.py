import os

import streamlit as st

from essay_ai.constants import (
    APP_CAPTION,
    APP_TITLE,
    ESSAY_INPUT_OPTIONS,
    MODEL,
    SUPPORTED_UPLOAD_TYPES,
    TOPIC_INPUT_OPTIONS,
)
from essay_ai.gemini import call_content, create_client, stream_content
from essay_ai.prompts import (
    build_essay_ocr_prompt,
    build_rewrite_prompt,
    build_review_prompt,
    build_sample_prompt,
    build_scoring_prompt,
    build_topic_guidance_prompt,
    build_topic_ocr_prompt,
)
from essay_ai.state import (
    ALL_RESULT_KEYS,
    RESULT_TIMESTAMP_KEYS,
    apply_pending_widget_state_updates,
    apply_topic,
    build_text_signature,
    ensure_order_state,
    initialize_session_state,
    mark_result_updated,
    queue_widget_state_updates,
    reset_state,
    sync_file_signature,
    update_order_value,
)
from essay_ai.ui import (
    inject_base_styles,
    render_hero,
    render_result_panel,
    render_sidebar_summary,
    render_status_cards,
    render_text_metrics,
    render_topic_panel,
    render_upload_summary,
    render_upload_gallery,
)
from essay_ai.uploads import (
    build_upload_signature,
    prepare_upload_assets,
    sort_assets_by_order,
    summarize_assets,
    validate_order_map,
)

st.set_page_config(page_title="作文批改 AI", page_icon="🎓", layout="wide")
initialize_session_state()
apply_pending_widget_state_updates()
inject_base_styles()


def load_gemini_api_key() -> str:
    """從 Streamlit secrets 或環境變數讀取 Gemini API key。"""
    secrets_key = st.secrets.get("GEMINI_API_KEY", "")
    env_key = os.getenv("GEMINI_API_KEY", "")
    return str(secrets_key or env_key).strip()


GEMINI_API_KEY = load_gemini_api_key()
client = create_client(GEMINI_API_KEY)


def stream_and_store_result(
    slot,
    title: str,
    result_key: str,
    prompt: str,
    img_parts: list | None = None,
    show_word_count: bool = False,
    source_signature: str = "",
    source_label: str = "",
):
    """串流生成結果並存入 session state。"""
    with slot.container():
        st.caption(f"{title} 生成中…")
        result = st.write_stream(stream_content(client, MODEL, prompt, img_parts))
    st.session_state[result_key] = result or ""
    if result_key == "review_result":
        st.session_state.review_result_signature = source_signature
        st.session_state.review_result_source_label = source_label
    elif result_key == "rewrite_result":
        st.session_state.rewrite_result_signature = source_signature
    mark_result_updated(f"{result_key}_updated_at")

    with slot.container():
        render_result_panel(
            title,
            st.session_state[result_key],
            result_key,
            show_word_count=show_word_count,
            source_label=source_label or None,
            updated_at=st.session_state.get(f"{result_key}_updated_at"),
        )


def render_saved_result(
    slot,
    title: str,
    result_key: str,
    show_word_count: bool = False,
    source_label: str | None = None,
    freshness_message: str | None = None,
    freshness_tone: str = "info",
):
    """若 session state 中已有結果，則重新顯示。"""
    saved_text = st.session_state.get(result_key, "")
    if not saved_text:
        return

    with slot.container():
        render_result_panel(
            title,
            saved_text,
            result_key,
            show_word_count=show_word_count,
            source_label=source_label,
            freshness_message=freshness_message,
            freshness_tone=freshness_tone,
            updated_at=st.session_state.get(f"{result_key}_updated_at"),
        )


def sync_assets(files, signature_key: str, assets_key: str, reset_keys: tuple[str, ...]):
    """同步上傳檔案與對應的已處理 assets 快取。"""
    signature = build_upload_signature(files)
    previous_signature = st.session_state.get(signature_key, "")
    sync_file_signature(signature_key, signature, reset_keys)

    if signature != previous_signature or not st.session_state.get(assets_key):
        st.session_state[assets_key] = prepare_upload_assets(files)

    return st.session_state[assets_key]


def get_review_source_state(mode: str) -> tuple[str, str, str]:
    """取得目前批閱來源的文字、簽章與標籤。"""
    if mode == "直接輸入文字":
        essay_text = st.session_state.essay_manual_text.strip()
        source_label = "手動輸入作文"
    else:
        essay_text = st.session_state.essay_ocr_text.strip()
        source_label = "OCR 辨識草稿"

    signature = build_text_signature(st.session_state.global_topic, mode, essay_text)
    return essay_text, signature, source_label


def get_review_freshness(mode: str) -> tuple[str | None, str, str]:
    """判斷目前批閱結果是否仍對應到當前內容。"""
    if not st.session_state.review_result:
        return None, "", ""

    current_text, current_signature, source_label = get_review_source_state(mode)
    saved_signature = st.session_state.review_result_signature
    saved_label = st.session_state.review_result_source_label or "先前批閱版本"

    if not current_text:
        return f"目前畫面沒有可對照的作文內容，以下顯示的是來自「{saved_label}」的上一份批閱。", "warn", saved_label

    if current_signature != saved_signature:
        return "作文內容已變更，以下批閱結果是舊版本，建議重新批閱一次。", "warn", saved_label

    return f"這份批閱結果目前仍對應到「{source_label}」的最新內容。", "ok", saved_label


def get_rewrite_freshness() -> tuple[str | None, str]:
    """判斷佳句重組結果是否仍對應到目前文字。"""
    if not st.session_state.rewrite_result:
        return None, ""

    current_text = st.session_state.rewrite_text.strip()
    if not current_text:
        return "目前輸入框已清空，以下仍保留上一份改寫建議。", "warn"

    current_signature = build_text_signature(current_text)
    if current_signature != st.session_state.rewrite_result_signature:
        return "輸入內容已改動，以下改寫建議是根據舊版本產生的。", "warn"

    return "這份改寫建議對應的是目前輸入框中的最新內容。", "ok"


def clear_workspace():
    """清空目前題目與相關暫存。"""
    apply_topic("")
    queue_widget_state_updates(
        {
            "topic_text_input": "",
            "topic_ocr_text": "",
            "essay_manual_text": "",
            "essay_ocr_text": "",
        }
    )
    reset_state(
        (
            "topic_file_signature",
            "topic_assets",
            "essay_file_signature",
            "essay_assets",
            "essay_image_order",
            "review_result_signature",
            "review_result_source_label",
            "rewrite_result_signature",
        )
        + ALL_RESULT_KEYS
        + RESULT_TIMESTAMP_KEYS
    )


def clear_ai_results():
    """清空 AI 文字結果與其對應的來源資訊。"""
    reset_state(
        ALL_RESULT_KEYS
        + RESULT_TIMESTAMP_KEYS
        + (
            "review_result_signature",
            "review_result_source_label",
            "rewrite_result_signature",
        )
    )


def get_result_statuses() -> list[dict[str, str]]:
    """整理各項結果的更新時間，供側邊欄顯示。"""
    return [
        {"label": "審題建議", "updated_at": st.session_state.guidance_result_updated_at},
        {"label": "評分標準", "updated_at": st.session_state.scoring_result_updated_at},
        {"label": "批閱作文", "updated_at": st.session_state.review_result_updated_at},
        {"label": "生成範文", "updated_at": st.session_state.sample_result_updated_at},
        {"label": "佳句重組", "updated_at": st.session_state.rewrite_result_updated_at},
    ]


def run_review(essay_text: str, slot, source_signature: str, source_label: str):
    """以目前題目批閱作文。"""
    prompt = build_review_prompt(st.session_state.global_topic, essay_text)
    stream_and_store_result(
        slot,
        "批閱結果",
        "review_result",
        prompt,
        source_signature=source_signature,
        source_label=source_label,
    )


def render_topic_workspace():
    """第一步：題目準備工作區。"""
    st.header("第一步：準備題目")
    topic_mode = st.radio(
        "題目輸入方式",
        TOPIC_INPUT_OPTIONS,
        horizontal=True,
        key="global_topic_mode",
    )

    if topic_mode == "直接輸入文字":
        with st.form("topic_text_form"):
            st.text_area(
                "作文題目",
                key="topic_text_input",
                placeholder="請輸入或貼上作文題目…\n支援多行輸入，可以貼上完整題目內容",
                height=160,
            )
            submitted = st.form_submit_button("套用目前題目", use_container_width=True, type="primary")

        if submitted:
            manual_topic = st.session_state.topic_text_input.strip()
            if not manual_topic:
                st.warning("請先輸入題目內容。")
            else:
                apply_topic(manual_topic)
                st.success("題目已更新，現在可以往下使用各項功能。")
    else:
        topic_files = st.file_uploader(
            "上傳題目文件",
            type=SUPPORTED_UPLOAD_TYPES,
            accept_multiple_files=True,
            key="global_topic_img",
        )
        if topic_files:
            topic_assets = sync_assets(
                topic_files,
                "topic_file_signature",
                "topic_assets",
                ("topic_ocr_text",),
            )
            st.info(f"📄 已上傳 {len(topic_assets)} 個題目文件。")
            if len(topic_assets) > 1:
                st.caption("你可以一次上傳多張題目圖片，辨識時會依照上傳順序合併。")

            render_upload_summary(
                summarize_assets(topic_assets),
                "系統會比對檔案內容，不只看檔名與大小，避免新檔被當成舊檔。",
            )
            render_upload_gallery(topic_assets, "題目檔案預覽")

            if st.button("辨識題目", key="extract_topic", use_container_width=True, type="primary"):
                with st.spinner("辨識題目中…"):
                    topic_prompt = build_topic_ocr_prompt(len(topic_assets))
                    topic_parts = [asset.part for asset in topic_assets]
                    st.session_state.topic_ocr_text = call_content(client, MODEL, topic_prompt, topic_parts)
        else:
            reset_state(("topic_ocr_text", "topic_file_signature", "topic_assets"))

        if st.session_state.topic_ocr_text:
            if st.session_state.topic_ocr_text.startswith("錯誤："):
                st.error(st.session_state.topic_ocr_text)
            else:
                st.text_area("辨識出的題目", key="topic_ocr_text", height=170)
                render_text_metrics("題目摘要", st.session_state.topic_ocr_text, "確認文字是否完整，再套用到工作台。")
                if st.button("套用辨識結果為目前題目", key="apply_topic_ocr", use_container_width=True):
                    ocr_topic = st.session_state.topic_ocr_text.strip()
                    if ocr_topic:
                        apply_topic(ocr_topic)
                        st.success("OCR 題目已套用。")
                    else:
                        st.warning("辨識結果目前是空白，請先修正內容。")


def render_topic_sidebar():
    """右側題目與操作狀態。"""
    render_topic_panel(st.session_state.global_topic)

    with st.container(border=True):
        st.subheader("操作節奏")
        st.markdown("1. 先設定題目")
        st.markdown("2. 再切到下方分頁使用工具")
        st.markdown("3. OCR 結果可先修改再送出")

    action_col1, action_col2 = st.columns(2)
    with action_col1:
        if st.button("清除題目", use_container_width=True):
            clear_workspace()
            st.rerun()
    with action_col2:
        if st.button("清除結果", use_container_width=True):
            clear_ai_results()


def render_guidance_tab():
    """Tab 1：審題建議。"""
    st.subheader("審題建議")
    st.caption("快速拆解題意、找到寫作切角，再提醒學生容易偏題的地方。")
    result_slot = st.empty()

    if not st.session_state.global_topic:
        st.warning("請先在上方設定作文題目。")
        return

    st.info(f"目前分析題目：{st.session_state.global_topic}")
    triggered = st.button("獲得審題建議", use_container_width=True, type="primary", key="guidance_button")
    if triggered:
        prompt = build_topic_guidance_prompt(st.session_state.global_topic)
        stream_and_store_result(result_slot, "審題建議", "guidance_result", prompt)
    else:
        render_saved_result(result_slot, "審題建議", "guidance_result")


def render_scoring_tab():
    """Tab 2：評分標準。"""
    st.subheader("評分標準")
    st.caption("把 6 級分到 1 級分在這個題目上的表現差異講清楚。")
    result_slot = st.empty()

    if not st.session_state.global_topic:
        st.warning("請先在上方設定作文題目。")
        return

    st.info(f"目前分析題目：{st.session_state.global_topic}")
    triggered = st.button("查看評分標準", use_container_width=True, type="primary", key="scoring_button")
    if triggered:
        prompt = build_scoring_prompt(st.session_state.global_topic)
        stream_and_store_result(result_slot, "評分標準說明", "scoring_result", prompt)
    else:
        render_saved_result(result_slot, "評分標準說明", "scoring_result")


def render_review_tab():
    """Tab 3：批閱作文。"""
    st.subheader("批閱作文")
    st.caption("文字可直接批閱；圖片或 PDF 會先做 OCR，再讓你修正文字後送出。")
    result_slot = st.empty()

    if not st.session_state.global_topic:
        st.warning("請先在上方設定作文題目。")
        return

    st.info(f"目前批閱題目：{st.session_state.global_topic}")
    mode = st.radio("作文輸入方式", ESSAY_INPUT_OPTIONS, horizontal=True, key="essay_input_mode")
    generated_this_run = False

    if mode == "直接輸入文字":
        st.text_area(
            "作文內容",
            key="essay_manual_text",
            placeholder="貼上或輸入學生作文…",
            height=260,
        )
        render_text_metrics("作文草稿摘要", st.session_state.essay_manual_text, "字數與段落會隨內容更新，方便快速檢查篇幅。")
        action_col1, action_col2 = st.columns(2)
        with action_col1:
            manual_text, source_signature, source_label = get_review_source_state(mode)
            if st.button(
                "直接批閱文字",
                use_container_width=True,
                type="primary",
                key="review_manual_button",
                disabled=not manual_text,
            ):
                if not manual_text:
                    st.warning("請先輸入作文內容。")
                else:
                    run_review(manual_text, result_slot, source_signature, source_label)
                    generated_this_run = True
        with action_col2:
            if st.button("清空作文文字", use_container_width=True, key="clear_manual_essay"):
                queue_widget_state_updates({"essay_manual_text": ""})
                st.rerun()
        if st.session_state.essay_manual_text.strip():
            st.caption("下一次批閱會使用這份手動輸入的作文內容。")
    else:
        files = st.file_uploader(
            "上傳作文文件（可多張圖片或 PDF）",
            type=SUPPORTED_UPLOAD_TYPES,
            accept_multiple_files=True,
            key="t3imgs",
        )
        ordered_assets = []
        can_run_ocr = False

        if files:
            essay_assets = sync_assets(
                files,
                "essay_file_signature",
                "essay_assets",
                (
                    "essay_ocr_text",
                    "review_result",
                    "essay_image_order",
                    "review_result_signature",
                    "review_result_source_label",
                    "review_result_updated_at",
                ),
            )
            st.info(f"📄 已上傳 {len(essay_assets)} 個作文文件。")
            render_upload_summary(
                summarize_assets(essay_assets),
                "純圖片可自訂閱讀順序；若混合 PDF 與圖片，系統會維持原始上傳順序。",
            )
            render_upload_gallery(essay_assets, "作文檔案預覽")

            image_assets = [asset for asset in essay_assets if asset.kind == "image"]
            if len(image_assets) > 1 and len(image_assets) == len(essay_assets):
                ensure_order_state("essay_image_order", [asset.asset_id for asset in image_assets])
                st.markdown("#### 調整閱讀順序")
                st.caption("請為每張圖片指定不重複的順序號碼，1 代表最先辨識。")

                current_order_map = dict(st.session_state.essay_image_order)
                for asset in image_assets:
                    info_col, order_col = st.columns([4, 1])
                    with info_col:
                        st.markdown(f"`{asset.name}`")
                    with order_col:
                        current_value = int(current_order_map.get(asset.asset_id, 1))
                        order_value = st.number_input(
                            f"{asset.name} 的順序",
                            min_value=1,
                            max_value=len(image_assets),
                            value=current_value,
                            step=1,
                            key=f"order_input_{asset.asset_id}",
                            label_visibility="collapsed",
                        )
                        update_order_value("essay_image_order", asset.asset_id, int(order_value))

                current_order_map = dict(st.session_state.essay_image_order)
                can_run_ocr = validate_order_map(current_order_map, len(image_assets))
                if can_run_ocr:
                    ordered_assets = sort_assets_by_order(image_assets, current_order_map)
                    ordered_names = " -> ".join(asset.name for asset in ordered_assets)
                    st.success(f"目前辨識順序：{ordered_names}")
                else:
                    st.error("請讓每張圖片都對應到 1 到 N 的唯一順序。")
            else:
                ordered_assets = essay_assets
                can_run_ocr = bool(ordered_assets)
                if any(asset.kind == "pdf" for asset in essay_assets) and len(essay_assets) > 1:
                    st.caption("因為包含 PDF，系統會維持原始上傳順序處理。")

            if st.button(
                "先辨識作文",
                use_container_width=True,
                type="primary",
                key="extract_essay_button",
                disabled=not can_run_ocr,
            ):
                with st.spinner("辨識手寫稿中…"):
                    ocr_prompt = build_essay_ocr_prompt(len(ordered_assets))
                    ocr_parts = [asset.part for asset in ordered_assets]
                    st.session_state.essay_ocr_text = call_content(client, MODEL, ocr_prompt, ocr_parts)
        else:
            reset_state(
                (
                    "essay_ocr_text",
                    "essay_file_signature",
                    "essay_assets",
                    "essay_image_order",
                    "review_result_signature",
                    "review_result_source_label",
                    "review_result_updated_at",
                )
            )

        if st.session_state.essay_ocr_text:
            if st.session_state.essay_ocr_text.startswith("錯誤："):
                st.error(st.session_state.essay_ocr_text)
            else:
                st.text_area("OCR 辨識草稿", key="essay_ocr_text", height=220)
                render_text_metrics("OCR 草稿摘要", st.session_state.essay_ocr_text, "確認辨識內容後，再用這份文字送出批閱。")
                action_col1, action_col2 = st.columns(2)
                with action_col1:
                    ocr_text, source_signature, source_label = get_review_source_state(mode)
                    if st.button(
                        "用辨識文字批閱",
                        use_container_width=True,
                        key="review_ocr_button",
                        disabled=not ocr_text,
                    ):
                        if not ocr_text:
                            st.warning("請先確認 OCR 內容。")
                        else:
                            run_review(ocr_text, result_slot, source_signature, source_label)
                            generated_this_run = True
                with action_col2:
                    if st.button("清空 OCR 草稿", use_container_width=True, key="clear_essay_ocr"):
                        queue_widget_state_updates({"essay_ocr_text": ""})
                        st.rerun()
                if st.session_state.essay_ocr_text.strip():
                    st.caption("下一次批閱會使用這份 OCR 草稿的最新內容。")

    if not generated_this_run:
        freshness_message, freshness_tone, source_label = get_review_freshness(mode)
        render_saved_result(
            result_slot,
            "批閱結果",
            "review_result",
            source_label=source_label or None,
            freshness_message=freshness_message,
            freshness_tone=freshness_tone,
        )


def render_sample_tab():
    """Tab 4：生成範文。"""
    st.subheader("生成範文")
    st.caption("生成符合國中程度、可拿來講解結構和細節安排的示範作文。")
    result_slot = st.empty()

    if not st.session_state.global_topic:
        st.warning("請先在上方設定作文題目。")
        return

    st.info(f"目前生成題目：{st.session_state.global_topic}")
    triggered = st.button("生成 6 級分範文", use_container_width=True, type="primary", key="sample_button")
    if triggered:
        prompt = build_sample_prompt(st.session_state.global_topic)
        stream_and_store_result(
            result_slot,
            "6 級分範文",
            "sample_result",
            prompt,
            show_word_count=True,
        )
    else:
        render_saved_result(result_slot, "6 級分範文", "sample_result", show_word_count=True)


def render_rewrite_tab():
    """Tab 5：佳句重組。"""
    st.subheader("佳句重組")
    st.caption("挑出需要加強的句子，直接給出更自然、清楚的改寫版本。")
    result_slot = st.empty()

    st.text_area(
        "貼上學生作文或句子",
        key="rewrite_text",
        height=220,
        placeholder="AI 會挑出可改進的句子並提供優化建議…",
    )
    render_text_metrics("改寫輸入摘要", st.session_state.rewrite_text, "建議貼入完整段落，AI 才比較容易抓出可優化的句子。")

    current_rewrite_text = st.session_state.rewrite_text.strip()
    triggered = st.button(
        "產生改寫建議",
        use_container_width=True,
        type="primary",
        key="rewrite_button",
        disabled=not current_rewrite_text,
    )
    if triggered:
        if not current_rewrite_text:
            st.warning("請先輸入作文內容。")
        else:
            prompt = build_rewrite_prompt(current_rewrite_text)
            stream_and_store_result(
                result_slot,
                "佳句改寫建議",
                "rewrite_result",
                prompt,
                source_signature=build_text_signature(current_rewrite_text),
                source_label="目前輸入文字",
            )
    else:
        freshness_message, freshness_tone = get_rewrite_freshness()
        render_saved_result(
            result_slot,
            "佳句改寫建議",
            "rewrite_result",
            source_label="目前輸入文字",
            freshness_message=freshness_message,
            freshness_tone=freshness_tone,
        )


st.title(APP_TITLE)
st.caption(APP_CAPTION)
if not GEMINI_API_KEY:
    st.warning(
        "目前未設定 Gemini API Key。請使用環境變數 `GEMINI_API_KEY`，"
        "或建立 `.streamlit/secrets.toml` 後再使用 AI 功能。"
    )
render_hero(bool(st.session_state.global_topic))
render_status_cards(
    st.session_state.global_topic,
    has_essay_ocr=bool(st.session_state.essay_ocr_text),
    has_saved_output=any(bool(st.session_state.get(key)) for key in ALL_RESULT_KEYS),
)

main_col, side_col = st.columns([1.75, 1], gap="large")
with main_col:
    render_topic_workspace()
with side_col:
    render_topic_sidebar()

st.markdown("---")
st.header("第二步：使用寫作工具")

with st.sidebar:
    render_sidebar_summary(st.session_state.global_topic, get_result_statuses())
    if st.button("清除所有 AI 結果", use_container_width=True):
        clear_ai_results()
    if st.button("清除 OCR 草稿", use_container_width=True):
        queue_widget_state_updates({"topic_ocr_text": "", "essay_ocr_text": ""})
        st.rerun()

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["審題建議", "評分標準", "批閱作文", "生成範文", "佳句重組"]
)

with tab1:
    render_guidance_tab()

with tab2:
    render_scoring_tab()

with tab3:
    render_review_tab()

with tab4:
    render_sample_tab()

with tab5:
    render_rewrite_tab()

st.divider()
st.caption(
    "免責聲明：本工具由 AI 自動生成，僅供教學參考使用，不代表正式會考評分結果。"
    "AI 評分與建議可能存在誤差，請以教師專業判斷為準。"
    "請勿將 AI 生成之範文直接作為學生作業繳交。"
)
