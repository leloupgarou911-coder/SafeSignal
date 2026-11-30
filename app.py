import json
import sqlite3
from pathlib import Path

import streamlit as st

from services.analysis_service import analyze_for_interface
from core.explain import LIBRARY
from core.prevention import get_guides
from core.quiz import get_quiz
from services.ocr_service import extract_uploaded_text, InvalidImageError, OCRUnavailableError
from core.calibration import evaluate_synthetic_corpus
from db.storage import init_db
from services.custom_rules_service import (
    create_custom_rule, get_saved_custom_rules, remove_custom_rule,
)
from services.history_service import (
    erase_history, get_recent_history, save_consented_analysis,
)

ROOT = Path(__file__).parent
ERRORS = {
    "fr": {
        "storage": "Le stockage local est indisponible. L’analyse reste possible, mais les règles et l’historique ne sont pas accessibles.",
        "saved": "Analyse enregistrée dans l’historique local.",
        "analysis": "Une erreur a empêché l’analyse. Réessayez avec un autre message.",
        "history": "Impossible de lire ou modifier l’historique local. Vérifiez les permissions du dossier.",
        "duplicate_rule": "Ce mot-clé existe déjà dans vos règles.",
        "rule_saved": "Règle personnalisée ajoutée.",
        "rule_deleted": "Règle supprimée.",
    },
    "en": {
        "storage": "Local storage is unavailable. Analysis can still run, but rules and history cannot be accessed.",
        "saved": "Analysis saved to local history.",
        "analysis": "An error prevented the analysis. Please try another message.",
        "history": "Unable to read or update local history. Check the folder permissions.",
        "duplicate_rule": "That keyword already exists in your rules.",
        "rule_saved": "Custom rule added.",
        "rule_deleted": "Rule deleted.",
    },
    "ar": {
        "storage": "التخزين المحلي غير متاح. يمكن إجراء التحليل، لكن لا يمكن الوصول إلى القواعد والسجل.",
        "saved": "تم حفظ التحليل في السجل المحلي.",
        "analysis": "حدث خطأ أثناء التحليل. حاول برسالة أخرى.",
        "history": "تعذرت قراءة السجل المحلي أو تعديله. تحقق من صلاحيات المجلد.",
        "duplicate_rule": "هذه الكلمة موجودة بالفعل في قواعدك.",
        "rule_saved": "تمت إضافة القاعدة المخصصة.",
        "rule_deleted": "تم حذف القاعدة.",
    },
}
HISTORY_LABELS = {
    "fr": {"language": "Langue du rapport", "alerts": "Indices détectés", "message": "Message analysé", "details": "Détails"},
    "en": {"language": "Report language", "alerts": "Signals detected", "message": "Analyzed message", "details": "Details"},
    "ar": {"language": "لغة التقرير", "alerts": "المؤشرات المكتشفة", "message": "الرسالة التي تم تحليلها", "details": "التفاصيل"},
}

def _clear_analysis_session():
    """Drop the current message and report from Streamlit session state."""
    st.session_state["analysis_form_version"] = st.session_state.get("analysis_form_version", 0) + 1
    st.session_state.pop("report", None)


def _clear_ocr_session():
    """Forget the current upload widget and OCR result for this session."""
    st.session_state["ocr_upload_version"] = st.session_state.get("ocr_upload_version", 0) + 1
    st.session_state.pop("ocr_extracted_text", None)
    st.session_state.pop("ocr_error", None)


try:
    init_db()
    DB_READY = True
except (sqlite3.Error, OSError):
    DB_READY = False

st.set_page_config(page_title="SafeSignal", page_icon="🛡️", layout="wide")
st.session_state.setdefault("analysis_form_version", 0)
st.session_state.setdefault("ocr_upload_version", 0)

LANGS = {"Français": "fr", "English": "en", "العربية": "ar"}
label = st.sidebar.selectbox(
    "Langue de l’interface / Interface language / لغة الواجهة",
    list(LANGS),
    help="Choisissez la langue des menus et explications. / Choose the language used by menus and explanations. / اختر لغة القوائم والشروحات.",
)
lang = LANGS[label]
T = json.loads((ROOT / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
E = ERRORS[lang]
HL = HISTORY_LABELS[lang]
direction = "rtl" if lang == "ar" else "ltr"
text_align = "right" if lang == "ar" else "left"
st.markdown(f"""<style>
:root {{ color-scheme: light; }}
html, body, [data-testid="stAppViewContainer"] {{ direction: {direction}; }}
.block-container {{ max-width:1200px; padding-top:2rem; padding-bottom:3rem; }}
.stTextArea textarea, .stTextInput input {{ direction: {direction}; text-align: {text_align}; }}
[data-testid="stTabs"] [role="tablist"] {{ direction: {direction}; gap:.35rem; flex-wrap:wrap; }}
[data-testid="stMarkdownContainer"] {{ text-align: {text_align}; }}
[data-testid="stCaptionContainer"], small {{ color:#465568 !important; }}
label, legend {{ color:#243447 !important; }}
.trust {{ padding:1rem 1.15rem; border-radius:14px; background:#eaf5ff; border:1px solid #b7dcfa; color:#12344d; text-align:{text_align}; margin:.6rem 0 1.2rem; }}
div[data-testid="stVerticalBlockBorderWrapper"] {{ border-color:#b8c9da; border-radius:14px; }}
/* Strong visible focus indicator for keyboard navigation. */
:where(button, a, input, textarea, select, [role="tab"], [role="radio"], [role="checkbox"], [tabindex]):focus-visible {{
  outline:3px solid #075fc7 !important;
  outline-offset:3px !important;
  box-shadow:0 0 0 2px #ffffff !important;
}}
.skip-link {{
  position:fixed; z-index:10000; top:.5rem; left:.5rem; padding:.75rem 1rem;
  background:#ffffff; color:#12344d; border:2px solid #075fc7; border-radius:8px;
  transform:translateY(-180%);
}}
.skip-link:focus {{ transform:translateY(0); }}
</style>""", unsafe_allow_html=True)
st.markdown(
    f'<a class="skip-link" href="#main-content">{T["skip_to_content"]}</a>',
    unsafe_allow_html=True,
)
st.markdown('<div id="main-content" tabindex="-1"></div>', unsafe_allow_html=True)
st.title("🛡️ SafeSignal")
st.caption(T["tagline"])
st.markdown(f'<div class="trust">🔒 <b>{T["privacy_title"]}</b><br>{T["privacy_text"]}</div>', unsafe_allow_html=True)
if not DB_READY:
    st.error(E["storage"])

analyze_tab, ocr_tab, library_tab, prevention_tab, rules_tab, quiz_tab, history_tab, about_tab = st.tabs([
    T["analyze"], T["ocr_tab"], T["library"], T["prevention"], T["custom_rules"],
    T["quiz"], T["history"], T["about"],
])

with analyze_tab:
    st.subheader(T["paste_title"])
    form_version = st.session_state["analysis_form_version"]
    message = st.text_area(T["paste_label"], height=190, max_chars=20000, placeholder=T["placeholder"], help=T["message_help"], key=f"analysis_message_{form_version}")
    consent = st.checkbox(T["save_option"], value=False, help=T["save_help"], key=f"analysis_consent_{form_version}")
    if st.button(T["analyze_button"], type="primary", use_container_width=True):
        if not message.strip():
            st.warning(T["empty_warning"])
        else:
            try:
                report = analyze_for_interface(
                    message,
                    lang,
                    use_custom_rules=DB_READY,
                )
                st.session_state["report"] = report
                if consent:
                    if DB_READY:
                        save_consented_analysis(report, message, consent=True)
                        st.success(E["saved"])
                    else:
                        st.warning(E["storage"])
                else:
                    st.info(T["not_saved"])
            except (ValueError, TypeError, KeyError, sqlite3.Error):
                st.error(E["analysis"])
                st.session_state.pop("report", None)
    st.button(T["clear_message"], on_click=_clear_analysis_session, key="clear_current_message")
    report = st.session_state.get("report")
    if report:
        st.divider()
        st.subheader(T["report_title"])
        st.info(T["report_intro"].format(language=report["language"].upper()))
        if not report["findings"]:
            st.success(T["no_signals"])
        for finding in report["findings"]:
            icon = {"low": "🟢", "medium": "🟠", "high": "🔴"}.get(finding["severity"], "🔎")
            with st.expander(f'{icon} {finding["title"]} · {T["confidence"]}: {T[finding["confidence"]]}'):
                st.write(finding["explanation"])
                st.markdown(f'**{T["why"]}** {finding["evidence"]}')
                st.markdown(f'**{T["advice"]}** {finding["advice"]}')
                st.caption(f'{T["category"]}: {finding["category"]}')
        st.warning(T["limits"])
        st.markdown(f'**{T["next_steps"]}**')
        for tip in report["general_advice"]:
            st.write("• " + tip)

with ocr_tab:
    st.subheader(T["ocr_title"])
    st.caption(T["ocr_privacy"])
    uploaded_image = st.file_uploader(
        T["ocr_upload"],
        type=["png", "jpg", "jpeg", "webp"],
        key=f"ocr_image_upload_{st.session_state['ocr_upload_version']}",
        help=T["ocr_upload_help"],
    )
    ocr_language = st.selectbox(
        T["ocr_language"],
        [T["ocr_french"], T["ocr_english"], T["ocr_arabic"]],
        key="ocr_language_choice",
        help=T["ocr_language_help"],
    )
    language_codes = {
        T["ocr_french"]: "fra+eng",
        T["ocr_english"]: "eng",
        T["ocr_arabic"]: "ara+eng",
    }
    if uploaded_image is not None:
        st.image(uploaded_image, caption=T["ocr_preview"], use_container_width=True)
        if st.button(T["ocr_button"], type="primary", key="run_local_ocr"):
            try:
                extracted = extract_uploaded_text(uploaded_image.getvalue(), language_codes[ocr_language])
                st.session_state["ocr_extracted_text"] = extracted
                st.session_state["ocr_error"] = None
            except InvalidImageError as exc:
                st.session_state["ocr_error"] = str(exc)
                st.session_state.pop("ocr_extracted_text", None)
            except OCRUnavailableError as exc:
                st.session_state["ocr_error"] = str(exc)
                st.session_state.pop("ocr_extracted_text", None)
    st.button(T["ocr_clear"], on_click=_clear_ocr_session, key="clear_ocr_upload")
    if st.session_state.get("ocr_error"):
        st.warning(T["ocr_unavailable"] + " " + st.session_state["ocr_error"])
    if st.session_state.get("ocr_extracted_text") is not None:
        extracted = st.session_state["ocr_extracted_text"]
        if extracted:
            st.text_area(T["ocr_result"], value=extracted, height=200)
            st.caption(T["ocr_copy_hint"])
        else:
            st.info(T["ocr_no_text"])

with library_tab:
    st.subheader(T["library"])
    for item in LIBRARY[lang]:
        with st.expander(item["title"]):
            st.write(item["description"])
            st.markdown(f'**{T["how_to_spot"]}** {item["spot"]}')
            st.markdown(f'**{T["what_to_do"]}** {item["action"]}')

with prevention_tab:
    st.subheader(T["prevention"])
    st.caption(T["prevention_intro"])
    guides = get_guides(lang)
    columns = st.columns(2)
    for index, guide in enumerate(guides):
        with columns[index % 2]:
            with st.container(border=True):
                st.markdown(f'### {guide["icon"]} {guide["title"]}')
                st.write(guide["summary"])
                with st.expander(T["checklist_title"], expanded=False):
                    for item_index, item in enumerate(guide["checklist"]):
                        st.checkbox(item, key=f'guide_{lang}_{guide["id"]}_{item_index}')
                left, right = st.columns(2)
                with left:
                    st.markdown(f'**{guide["legit_label"]}**')
                    st.success(guide["legit"], icon="✅")
                with right:
                    st.markdown(f'**{guide["scam_label"]}**')
                    st.warning(guide["scam"], icon="⚠️")
    st.info(T["prevention_reminder"])

with rules_tab:
    st.subheader(T["custom_rules_title"])
    st.caption(T["custom_rules_intro"])
    with st.form("add_custom_rule_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            new_keyword = st.text_input(T["rule_keyword"], max_chars=120)
            new_label = st.text_input(T["rule_label"], max_chars=100)
        with col2:
            new_explanation = st.text_area(T["rule_explanation"], max_chars=600, height=100)
        submitted = st.form_submit_button(T["rule_add"], use_container_width=True)
        if submitted:
            if not DB_READY:
                st.error(E["storage"])
            elif not new_keyword.strip() or not new_label.strip() or not new_explanation.strip():
                st.warning(T["rule_required"])
            else:
                try:
                    added = create_custom_rule(new_keyword, new_label, new_explanation)
                    if added:
                        st.success(E["rule_saved"])
                    else:
                        st.error(E["duplicate_rule"])
                except (ValueError, sqlite3.Error):
                    st.error(E["storage"])
    st.divider()
    st.markdown(f'**{T["rules_saved"]}**')
    if not DB_READY:
        st.warning(E["storage"])
    else:
        try:
            custom_rules = get_saved_custom_rules()
            if not custom_rules:
                st.info(T["rules_empty"])
            for rule_id, keyword, rule_label, explanation in custom_rules:
                col_rule, col_delete = st.columns([4, 1])
                with col_rule:
                    st.markdown(f'**{rule_label}** · `{keyword}`')
                    st.caption(explanation)
                with col_delete:
                    if st.button(T["rule_delete"], key=f"delete_rule_{rule_id}"):
                        remove_custom_rule(rule_id)
                        st.success(E["rule_deleted"])
                        st.rerun()
        except sqlite3.Error:
            st.error(E["storage"])
    st.caption(T["custom_rule_note"])

with quiz_tab:
    st.subheader(T["quiz_title"])
    st.caption(T["quiz_intro"])
    for question in get_quiz(lang):
        with st.container(border=True):
            st.markdown(f'**{T["quiz_message"]}**')
            st.markdown(f'> {question["message"]}')
            choice = st.radio(
                T["quiz_verdict"],
                [T["quiz_unanswered"], T["quiz_scam"], T["quiz_legitimate"]],
                key=f'quiz_{lang}_{question["id"]}',
                horizontal=True,
            )
            if choice != T["quiz_unanswered"]:
                user_says_scam = choice == T["quiz_scam"]
                if user_says_scam == question["is_scam"]:
                    st.success(T["quiz_correct"] + " " + question["explanation"])
                else:
                    st.error(T["quiz_incorrect"] + " " + question["explanation"])

with history_tab:
    st.subheader(T["history"])
    st.caption(T["history_local"])
    if not DB_READY:
        st.warning(E["storage"])
    else:
        try:
            rows = get_recent_history()
            if not rows:
                st.write(T["history_empty"])
            for row in rows:
                with st.expander(f'{row["created_at"]} · {row["summary"]}'):
                    saved_report = json.loads(row["report"])
                    st.caption(
                        f'{HL["language"]}: {saved_report.get("language", "fr").upper()} · '
                        f'{HL["alerts"]}: {len(saved_report.get("findings", []))}'
                    )
                    if row.get("original_text"):
                        st.markdown(f'**{HL["message"]}**')
                        st.text(row["original_text"])
                    st.markdown(f'**{HL["details"]}**')
                    findings = saved_report.get("findings", [])
                    if not findings:
                        st.success(T["no_signals"])
                    for finding in findings:
                        with st.expander(finding.get("title", finding.get("rule_id", "Signal"))):
                            st.write(finding.get("explanation", ""))
                            if finding.get("advice"):
                                st.markdown(f'**{T["advice"]}** {finding["advice"]}')
            if rows and st.button(T["clear_history"]):
                erase_history()
                st.rerun()
        except (sqlite3.Error, ValueError, TypeError, KeyError):
            st.error(E["history"])

with about_tab:
    st.subheader(T["about"])
    st.write(T["about_text"])
    st.warning(T["safety_note"])
    st.divider()
    st.subheader(T["calibration_title"])
    st.caption(T["calibration_intro"])
    st.warning(T["calibration_note"])
    if st.button(T["calibration_button"], key="evaluate_synthetic_corpus"):
        st.session_state["calibration_report"] = evaluate_synthetic_corpus()
    calibration = st.session_state.get("calibration_report")
    if calibration:
        def display_rate(value):
            return "—" if value is None else f"{value:.1%}"
        metric_columns = st.columns(4)
        metric_columns[0].metric(T["calibration_total"], calibration["total"])
        metric_columns[1].metric(T["calibration_precision"], display_rate(calibration["precision"]))
        metric_columns[2].metric(T["calibration_recall"], display_rate(calibration["recall"]))
        metric_columns[3].metric(T["calibration_specificity"], display_rate(calibration["specificity"]))
        st.markdown(f'**{T["calibration_language"]}**')
        for language, counts in calibration["by_language"].items():
            st.write(
                f'{language}: {T["calibration_counts"].format(tp=counts["tp"], fp=counts["fp"], tn=counts["tn"], fn=counts["fn"])}'
            )
