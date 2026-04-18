import html
import textwrap
from pathlib import Path
import csv
import re

import streamlit as st
from gtts import gTTS
from deep_translator import GoogleTranslator
from src.orchestrator import run_pipeline

st.set_page_config(page_title="SafeMed AI", layout="wide")


def _initialize_session_state():
    """Initialize session state for persistent analysis display."""
    if "analysis_result" not in st.session_state:
        st.session_state.analysis_result = None
    if "analysis_input" not in st.session_state:
        st.session_state.analysis_input = None


_initialize_session_state()


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def extract_food_list(food_inputs: dict) -> list[str]:
    foods = []
    for day_data in food_inputs.values():
        for meal_value in day_data.values():
            if not meal_value:
                continue
            parts = [item.strip().lower() for item in str(meal_value).split(",")]
            foods.extend([item for item in parts if item])
    return foods


def _risk_tone(category: str) -> str:
    category = (category or "").lower()
    if category == "critical":
        return "critical"
    if category == "high":
        return "high"
    if category == "moderate":
        return "moderate"
    return "low"


def _esc(value: object) -> str:
    return html.escape(str(value))


@st.cache_data
def _load_medicine_options() -> list[str]:
    dataset_dir = Path(__file__).resolve().parent / "dataset"
    csv_specs = [
        (dataset_dir / "real_drug_dataset.csv", "Drug_Name"),
        (dataset_dir / "drug_df.csv", "drugname"),
    ]

    medicines = set()
    for file_path, column_name in csv_specs:
        if not file_path.exists():
            continue

        with file_path.open("r", encoding="utf-8", newline="") as csv_file:
            reader = csv.DictReader(csv_file)
            for row in reader:
                medicine = str(row.get(column_name) or "").strip()
                if medicine:
                    medicines.add(medicine)

    return sorted(medicines, key=lambda x: x.lower())


def _build_speech_text(section_map: dict, language: str) -> str:
    """Build speech text from selected sections only (no risk score)."""
    alternatives_text = re.sub(r"[\U00010000-\U0010ffff]", " ", str(section_map.get("alternatives", "")))
    alternatives_text = re.sub(r"\s+", " ", alternatives_text).strip()

    if not alternatives_text:
        return "No safer alternatives available." if language == "English" else "பாதுகாப்பான மாற்றுகள் இல்லை."

    if language == "Tamil":
        try:
            translated_text = GoogleTranslator(source="en", target="ta").translate(alternatives_text)
            translated_text = re.sub(r"\s+", " ", str(translated_text)).strip()
            if translated_text:
                return f"பாதுகாப்பான மாற்றுகள்: {translated_text}"
        except Exception:
            pass

        return "பாதுகாப்பான மாற்றுகள்: பாதுகாப்பான மற்றும் மருத்துவர் பரிந்துரைத்த மாற்றுகளைப் பயன்படுத்தவும்."

    return f"Safer alternatives: {alternatives_text}"


st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Manrope', sans-serif;
    }

    :root {
        --ink-900: #132238;
        --ink-700: #2e4259;
        --ink-500: #5f738b;
        --paper-0: #ffffff;
        --paper-1: #f8fbff;
        --line: #e5edf5;
        --brand-1: #0f4c81;
        --brand-3: #0fb8ad;
    }

    .stApp {
        background:
            radial-gradient(circle at 0% 0%, #d8efff 0%, transparent 35%),
            radial-gradient(circle at 100% 5%, #e9fff8 0%, transparent 30%),
            linear-gradient(180deg, #f4f8fc 0%, #f8fbff 55%, #f3f7fc 100%);
    }

    .topbar {
        background: linear-gradient(120deg, var(--ink-900) 0%, var(--brand-1) 42%, var(--brand-3) 100%);
        border-radius: 18px;
        padding: 1.25rem 1.4rem;
        color: #fff;
        box-shadow: 0 20px 40px rgba(18, 45, 73, 0.28);
        margin-bottom: 1rem;
    }

    .topbar h1 {
        margin: 0;
        font-size: 1.7rem;
        line-height: 1.2;
        font-weight: 800;
    }

    .topbar p {
        margin: 0.45rem 0 0 0;
        color: #dcecff;
        font-size: 0.95rem;
    }

    .module {
        background: linear-gradient(180deg, var(--paper-0), var(--paper-1));
        border-radius: 16px;
        border: 1px solid var(--line);
        padding: 1.1rem;
        box-shadow: 0 10px 22px rgba(23, 39, 61, 0.07);
        margin-bottom: 1rem;
    }

    .section-title {
        color: var(--ink-900);
        font-size: 1.02rem;
        font-weight: 800;
        margin-bottom: 0.75rem;
    }

    .metric {
        color: #fff;
        border-radius: 14px;
        padding: 0.9rem 1rem;
        min-height: 92px;
        box-shadow: 0 10px 20px rgba(17, 37, 63, 0.17);
    }

    .metric h4 {
        margin: 0;
        font-size: 0.82rem;
        opacity: 0.92;
        font-weight: 700;
    }

    .metric p {
        margin: 0.35rem 0 0;
        font-size: 1.55rem;
        font-weight: 800;
    }

    .score-card {
        background: #fff;
        border: 1px solid var(--line);
        border-radius: 16px;
        padding: 1rem;
        box-shadow: 0 8px 18px rgba(16, 33, 56, 0.07);
    }

    .risk-pill {
        display: inline-block;
        padding: 0.26rem 0.65rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 800;
        margin-bottom: 0.55rem;
    }

    .pill-low { background: #dbf7ea; color: #0f7f54; }
    .pill-moderate { background: #fff4d5; color: #a16c00; }
    .pill-high { background: #ffe6cc; color: #b55100; }
    .pill-critical { background: #ffe1e2; color: #b4232f; }

    .mini-note {
        color: var(--ink-500);
        font-size: 0.86rem;
        line-height: 1.45;
    }

    .ai-box {
        background: linear-gradient(180deg, #f8f9ff, #ffffff);
        border: 1px solid #dfe6f7;
        border-radius: 14px;
        padding: 0.95rem;
        color: var(--ink-700);
        line-height: 1.65;
        white-space: pre-wrap;
    }

    .ai-studio {
        display: grid;
        grid-template-columns: 1.35fr 1fr;
        gap: 14px;
    }

    .ai-spotlight {
        border-radius: 16px;
        padding: 1rem;
        background:
            radial-gradient(circle at 10% 0%, rgba(255,255,255,0.18) 0%, transparent 35%),
            linear-gradient(130deg, #173b6c 0%, #2a6a9e 52%, #14a4a0 100%);
        color: #f5fbff;
        box-shadow: 0 14px 28px rgba(17, 50, 84, 0.28);
        min-height: 290px;
    }

    .ai-spotlight-title {
        margin: 0 0 0.5rem 0;
        font-size: 1rem;
        font-weight: 800;
        letter-spacing: 0.25px;
    }

    .ai-spotlight-note {
        margin: 0 0 0.75rem 0;
        color: #dbf2ff;
        font-size: 0.84rem;
    }

    .ai-summary {
        background: rgba(255, 255, 255, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.22);
        border-radius: 12px;
        padding: 0.8rem;
        font-size: 0.9rem;
        line-height: 1.6;
        white-space: pre-wrap;
    }

    .ai-side {
        border: 1px solid #deebf8;
        border-radius: 16px;
        background: linear-gradient(180deg, #ffffff, #f7fbff);
        padding: 0.95rem;
        box-shadow: 0 10px 20px rgba(19, 43, 72, 0.08);
    }

    .ai-side-title {
        margin: 0 0 0.6rem 0;
        color: #1c3552;
        font-size: 0.95rem;
        font-weight: 800;
    }

    .intel-chip {
        display: inline-block;
        margin: 0 0.38rem 0.38rem 0;
        padding: 0.2rem 0.55rem;
        border-radius: 999px;
        border: 1px solid #dbe7f7;
        background: #f4f9ff;
        color: #214164;
        font-size: 0.73rem;
        font-weight: 700;
    }

    .action-item {
        border: 1px solid #e2eaf6;
        border-radius: 10px;
        background: #ffffff;
        padding: 0.56rem 0.62rem;
        margin-bottom: 0.42rem;
        color: #2b4058;
        font-size: 0.86rem;
        font-weight: 600;
    }

    .details-shell {
        display: grid;
        grid-template-columns: 1.45fr 1fr;
        gap: 14px;
    }

    .details-panel {
        background: linear-gradient(180deg, #ffffff, #f8fbff);
        border: 1px solid #dde6f3;
        border-radius: 14px;
        padding: 0.95rem;
        box-shadow: 0 8px 16px rgba(19, 34, 56, 0.05);
    }

    .details-subtitle {
        margin: 0 0 0.7rem 0;
        font-size: 0.95rem;
        font-weight: 800;
        color: var(--ink-900);
    }

    .drug-card {
        border: 1px solid #e3ebf7;
        border-radius: 12px;
        background: #ffffff;
        padding: 0.75rem;
        margin-bottom: 0.65rem;
    }

    .drug-title {
        margin: 0 0 0.45rem 0;
        font-size: 0.88rem;
        font-weight: 800;
        color: #19324a;
        text-transform: uppercase;
        letter-spacing: 0.3px;
    }

    .effect-pill {
        display: inline-block;
        border-radius: 999px;
        padding: 0.18rem 0.52rem;
        margin: 0 0.34rem 0.34rem 0;
        background: #eef4ff;
        border: 1px solid #dbe7ff;
        color: #1f3d74;
        font-size: 0.74rem;
        font-weight: 600;
    }

    .context-row {
        padding: 0.56rem 0.62rem;
        border-radius: 10px;
        border: 1px solid #e4ebf6;
        background: #ffffff;
        margin-bottom: 0.45rem;
    }

    .context-label {
        display: block;
        font-size: 0.73rem;
        color: #5f738b;
        text-transform: uppercase;
        letter-spacing: 0.35px;
        margin-bottom: 0.16rem;
        font-weight: 700;
    }

    .context-value {
        color: #1f2f45;
        font-size: 0.9rem;
        font-weight: 600;
    }

    @media (max-width: 1100px) {
        .details-shell {
            grid-template-columns: 1fr;
        }

        .ai-studio {
            grid-template-columns: 1fr;
        }
    }

    .voice-play-btn {
margin-top: 20px;
}
</style>
""",
    unsafe_allow_html=True,
)

st.markdown(
    """
<div class="topbar">
    <h1>SafeMed AI Clinical Intelligence Dashboard</h1>
    <p>Premium self-medication safety workspace for drug interactions, food risks, side effects, and AI-guided recommendations.</p>
</div>
""",
    unsafe_allow_html=True,
)

st.markdown('<div class="module">', unsafe_allow_html=True)
st.markdown('<div class="section-title">Patient and Medication Intake</div>', unsafe_allow_html=True)

with st.form("risk_form", clear_on_submit=False):
    medicine_options = _load_medicine_options()

    row1_a, row1_b, row1_c = st.columns([1.2, 1.0, 0.6])
    with row1_a:
        current_meds = st.multiselect(
            "Current Medicines",
            options=medicine_options,
            placeholder="Choose one or more medicines",
        )
    with row1_b:
        new_med = st.selectbox(
            "New Medicine",
            options=[""] + medicine_options,
            index=0,
        )
    with row1_c:
        age = st.number_input("Age", min_value=0, max_value=120, value=30)

    st.markdown("**Weekly Food Input**")
    food_inputs = {}
    week_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

    for day in week_days:
        st.markdown(f"**{day}**")
        meal_col_1, meal_col_2, meal_col_3 = st.columns(3)

        with meal_col_1:
            morning = st.text_input("Morning", key=f"{day}_morning", placeholder="eggs, tea")
        with meal_col_2:
            lunch = st.text_input("Lunch", key=f"{day}_lunch", placeholder="rice, chicken")
        with meal_col_3:
            dinner = st.text_input("Dinner", key=f"{day}_dinner", placeholder="salad, fish")

        food_inputs[day] = {
            "Morning": morning,
            "Lunch": lunch,
            "Dinner": dinner,
        }

    row2_a, row2_b = st.columns(2)
    with row2_a:
        condition = st.text_input("Medical Condition", placeholder="hypertension")
        lab = st.text_input("Lab Values", placeholder="HbA1c: 8.2, Creatinine: 1.5")
        supplements = st.text_input("Supplements", placeholder="fish oil, vitamin D")
    with row2_b:
        allergies = st.text_input("Known Allergies", placeholder="penicillin")
        lifestyle = st.text_input("Lifestyle", placeholder="smoking, alcohol")
        claim = st.text_input("Google Claim", placeholder="This medicine is always safe")

    analyze = st.form_submit_button("Run Safety Analysis", type="primary", use_container_width=True)

st.markdown('</div>', unsafe_allow_html=True)

if analyze:
    user_input = {
        "current_medicines": current_meds,
        "new_medicine": str(new_med).strip(),
        "food_routine": extract_food_list(food_inputs),
        "age": age,
        "condition": condition,
        "allergies": allergies,
        "lab_values": lab,
        "lifestyle": lifestyle,
        "supplements": supplements,
        "claim": claim,
    }

    result = run_pipeline(user_input)
    st.session_state.analysis_result = result
    st.session_state.analysis_input = user_input

if st.session_state.analysis_result is not None:
    result = st.session_state.analysis_result
    user_input = st.session_state.analysis_input
    
    current_meds = user_input.get("current_medicines", [])
    condition = user_input.get("condition", "")
    allergies = user_input.get("allergies", "")
    lab = user_input.get("lab_values", "")
    lifestyle = user_input.get("lifestyle", "")
    supplements = user_input.get("supplements", "")
    claim = user_input.get("claim", "")

    st.markdown("## Executive Safety Report")

    risk_data = result.get("risk", {"score": 0.0, "category": "Low"})
    score = risk_data.get("score", 0.0)
    category_text = str(risk_data.get("category", "Low"))
    tone = _risk_tone(category_text)

    metric_1, metric_2, metric_3, metric_4 = st.columns(4)
    with metric_1:
        st.markdown(
            f"""<div class="metric" style="background:linear-gradient(125deg,#1b5fd1,#4689ff)">
            <h4>Drug Interactions</h4><p>{len(result.get('drug_interactions', []))}</p></div>""",
            unsafe_allow_html=True,
        )
    with metric_2:
        st.markdown(
            f"""<div class="metric" style="background:linear-gradient(125deg,#0c9d90,#19c7b6)">
            <h4>Food Risks</h4><p>{len(result.get('food_interactions', []))}</p></div>""",
            unsafe_allow_html=True,
        )
    with metric_3:
        st.markdown(
            f"""<div class="metric" style="background:linear-gradient(125deg,#6e44ff,#a16eff)">
            <h4>Side Effect Entries</h4><p>{len(result.get('side_effects', {}))}</p></div>""",
            unsafe_allow_html=True,
        )
    with metric_4:
        st.markdown(
            f"""<div class="metric" style="background:linear-gradient(125deg,#f08c00,#ffbf3c)">
            <h4>Risk Score</h4><p>{score}/10</p></div>""",
            unsafe_allow_html=True,
        )

    overview_tab, details_tab, ai_tab = st.tabs(["Overview", "Clinical Details", "AI Recommendation"])

    with overview_tab:
        left_block, right_block = st.columns([1.08, 0.92])
        with left_block:
            st.markdown('<div class="module">', unsafe_allow_html=True)
            st.markdown('<div class="section-title">Interaction Intelligence</div>', unsafe_allow_html=True)
            if result.get("drug_interactions"):
                for item in result["drug_interactions"]:
                    st.markdown(f"- **{item['drug_a']} + {item['drug_b']}**: {item['description']}")
            else:
                st.success("No direct drug-drug interactions detected.")

            st.markdown("---")
            if result.get("food_interactions"):
                high_risk = []
                medium_risk = []
                low_risk = []
                seen_food_items = set()

                for item in result["food_interactions"]:
                    food_name = str(item.get("food", "")).strip()
                    effect_text = str(item.get("effect", "")).strip()
                    dedupe_key = (food_name.lower(), effect_text.lower())

                    if dedupe_key in seen_food_items:
                        continue
                    seen_food_items.add(dedupe_key)

                    effect_lower = effect_text.lower()
                    if "blood sugar" in effect_lower or "anticoagulant" in effect_lower:
                        high_risk.append(item)
                    elif "metabolic" in effect_lower or "heart" in effect_lower:
                        medium_risk.append(item)
                    else:
                        low_risk.append(item)
            else:
                high_risk = []
                medium_risk = []
                low_risk = []

            def _food_icon(effect_value: str) -> str:
                effect_value = effect_value.lower()
                if "blood sugar" in effect_value:
                    return "🩸"
                if "heart" in effect_value:
                    return "❤️"
                if "metabolic" in effect_value:
                    return "⚡"
                if "anticoagulant" in effect_value:
                    return "⚠️"
                return "🍽️"

            def _food_card(item: dict, risk_level: str) -> str:
                food_name = _esc(item.get("food", "Unknown food"))
                effect_text = _esc(item.get("effect", "No effect information"))
                effect_lower = str(item.get("effect", "")).lower()
                icon = _food_icon(effect_lower)

                if risk_level == "high":
                    bg = "#fff1f1"
                    border = "#e24b4b"
                elif risk_level == "medium":
                    bg = "#fff9e8"
                    border = "#f0b429"
                else:
                    bg = "#eefaf0"
                    border = "#35a853"

                return textwrap.dedent(
                    f"""
                    <div style="
                        background: {bg};
                        border-left: 5px solid {border};
                        border-radius: 10px;
                        padding: 7px 8px;
                        margin: 0 0 5px 0;
                        box-shadow: 0 4px 10px rgba(20, 30, 48, 0.05);
                    ">
                        <div style="font-weight: 800; color: #1e2d40; font-size: 0.82rem; line-height: 1.2; margin-bottom: 0.12rem;">
                            {food_name}
                        </div>
                        <div style="color: #4b5f73; font-size: 0.76rem; line-height: 1.3;">
                            {icon} {effect_text}
                        </div>
                    </div>
                    """
                ).strip()

            col1, col2, col3 = st.columns(3)

            with col1:
                st.error("🔴 HIGH")
                if high_risk:
                    for item in high_risk:
                        st.markdown(_food_card(item, "high"), unsafe_allow_html=True)
                else:
                    st.caption("No items")

            with col2:
                st.warning("🟡 MODERATE")
                if medium_risk:
                    for item in medium_risk:
                        st.markdown(_food_card(item, "medium"), unsafe_allow_html=True)
                else:
                    st.caption("No items")

            with col3:
                st.success("🟢 LOW")
                if low_risk:
                    for item in low_risk:
                        st.markdown(_food_card(item, "low"), unsafe_allow_html=True)
                else:
                    st.caption("No items")
            st.markdown('</div>', unsafe_allow_html=True)

        with right_block:
            st.markdown('<div class="score-card">', unsafe_allow_html=True)
            st.markdown('<div class="section-title">Risk Posture</div>', unsafe_allow_html=True)
            st.markdown(
                f'<span class="risk-pill pill-{tone}">{category_text.upper()}</span>',
                unsafe_allow_html=True,
            )
            st.markdown(f"### {score}/10")
            st.progress(min(max(float(score) / 10.0, 0.0), 1.0))
            st.markdown(
                '<p class="mini-note">This score blends interaction volume, side-effect evidence, and age-based clinical sensitivity.</p>',
                unsafe_allow_html=True,
            )
            st.markdown('</div>', unsafe_allow_html=True)

    with details_tab:
        st.markdown('<div class="module">', unsafe_allow_html=True)
        st.markdown('<div class="section-title">Clinical Details</div>', unsafe_allow_html=True)

        if result.get("side_effects"):
            cards = []
            for drug, effects in result["side_effects"].items():
                safe_drug = _esc(drug)
                if effects:
                    pills = "".join(
                        f"<span class='effect-pill'>{_esc(effect)}</span>"
                        for effect in effects[:8]
                    )
                else:
                    pills = "<span class='effect-pill'>No side effects found</span>"

                card_html = textwrap.dedent(
                    f"""
                    <div class="drug-card">
                        <div class="drug-title">{safe_drug}</div>
                        <div>{pills}</div>
                    </div>
                    """
                ).strip()
                cards.append(card_html)
            side_effects_html = "".join(cards)
        else:
            side_effects_html = "<div class='mini-note'>No side effect data available.</div>"

        context_html = textwrap.dedent(
            f"""
            <div class="context-row"><span class="context-label">Condition</span><span class="context-value">{_esc(condition or 'N/A')}</span></div>
            <div class="context-row"><span class="context-label">Allergies</span><span class="context-value">{_esc(allergies or 'N/A')}</span></div>
            <div class="context-row"><span class="context-label">Lab Values</span><span class="context-value">{_esc(lab or 'N/A')}</span></div>
            <div class="context-row"><span class="context-label">Lifestyle</span><span class="context-value">{_esc(lifestyle or 'N/A')}</span></div>
            <div class="context-row"><span class="context-label">Supplements</span><span class="context-value">{_esc(supplements or 'N/A')}</span></div>
            <div class="context-row"><span class="context-label">Claim</span><span class="context-value">{_esc(claim or 'N/A')}</span></div>
            """
        ).strip()

        details_html = textwrap.dedent(
            f"""
            <div class="details-shell">
                <div class="details-panel">
                    <div class="details-subtitle">Side Effects Snapshot</div>
                    {side_effects_html}
                </div>
                <div class="details-panel">
                    <div class="details-subtitle">Patient Context</div>
                    {context_html}
                </div>
            </div>
            """
        ).strip()

        st.markdown(details_html, unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with ai_tab:
        st.markdown('<div class="module">', unsafe_allow_html=True)
        st.markdown('<div class="section-title">AI Clinical Explanation</div>', unsafe_allow_html=True)

        summary_text = str(result.get("summary", "No AI summary generated."))

        sections_raw = summary_text.split("\n\n")
        sections_cleaned = [s for s in sections_raw if "Overall Risk Score" not in s]
        summary_text = "\n\n".join(sections_cleaned)

        section_keys = [
            "Lab-Based Insight",
            "Lifestyle Risk",
            "Supplement Interaction",
            "Claim Verification",
            "Safer Alternatives",
            "Final Recommendation",
        ]

        def _extract_keyword_section(full_text: str, keyword: str, all_keywords: list[str]) -> str:
            lower_text = full_text.lower()
            lower_keyword = keyword.lower()
            start_idx = lower_text.find(lower_keyword)
            if start_idx == -1:
                return ""

            content_start = start_idx + len(keyword)
            while content_start < len(full_text) and full_text[content_start] in " :.-\n\t":
                content_start += 1

            next_positions = []
            for key in all_keywords:
                if key == keyword:
                    continue
                pos = lower_text.find(key.lower(), content_start)
                if pos != -1:
                    next_positions.append(pos)

            content_end = min(next_positions) if next_positions else len(full_text)
            return full_text[content_start:content_end].strip()

        section_map = {
            "lab": _extract_keyword_section(summary_text, "Lab-Based Insight", section_keys),
            "lifestyle": _extract_keyword_section(summary_text, "Lifestyle Risk", section_keys),
            "supplement": _extract_keyword_section(summary_text, "Supplement Interaction", section_keys),
            "claim": _extract_keyword_section(summary_text, "Claim Verification", section_keys),
            "alternatives": _extract_keyword_section(summary_text, "Safer Alternatives", section_keys),
            "final": _extract_keyword_section(summary_text, "Final Recommendation", section_keys),
        }

        def _render_section_card(title: str, body: str, border_color: str) -> None:
            content = body.strip() if body else "No content available."
            card_html = textwrap.dedent(
                f"""
                <div style="
                    padding: 12px;
                    border-radius: 10px;
                    margin-bottom: 10px;
                    background: #f9f9f9;
                    border-left: 4px solid {border_color};
                    border-top: 1px solid #edf1f7;
                    border-right: 1px solid #edf1f7;
                    border-bottom: 1px solid #edf1f7;
                    box-shadow: 0 2px 8px rgba(20, 34, 56, 0.05);
                    color: #2b4058;
                ">
                    <div style="font-weight: 800; margin-bottom: 0.3rem; color: #1d3552;">{_esc(title)}</div>
                    <div style="line-height: 1.5; white-space: pre-wrap;">{_esc(content)}</div>
                </div>
                """
            ).strip()
            st.markdown(card_html, unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        with col1:
            _render_section_card("Lab", section_map["lab"], "#2b7cff")
            _render_section_card("Supplement", section_map["supplement"], "#7e57c2")
        with col2:
            _render_section_card("Lifestyle", section_map["lifestyle"], "#f08c00")
            _render_section_card("Claim", section_map["claim"], "#d93025")

        st.markdown("<div style='height:4px;'></div>", unsafe_allow_html=True)

        alternatives_raw = section_map["alternatives"].strip()
        alt_items = []
        if alternatives_raw:
            alt_items = [line.strip("•-* \t") for line in alternatives_raw.split("\n") if line.strip()]
            if len(alt_items) <= 1 and ";" in alternatives_raw:
                alt_items = [item.strip("•-* \t") for item in alternatives_raw.split(";") if item.strip()]
        if not alt_items and alternatives_raw:
            alt_items = [alternatives_raw]

        st.markdown(
            "<div style='font-weight:800; color:#1d3552; margin:0 0 0.45rem 0;'>💡 Safer Alternatives</div>",
            unsafe_allow_html=True,
        )
        if alt_items:
            alt_col_1, alt_col_2 = st.columns(2)
            for idx, item in enumerate(alt_items):
                target_col = alt_col_1 if idx % 2 == 0 else alt_col_2
                with target_col:
                    alt_card_html = textwrap.dedent(
                        f"""
                        <div style="
                            padding: 12px;
                            border-radius: 10px;
                            margin-bottom: 10px;
                            background: #ebf9ef;
                            border: 1px solid #cfe8d6;
                            color: #1f5131;
                            line-height: 1.45;
                        ">{_esc(item)}</div>
                        """
                    ).strip()
                    st.markdown(alt_card_html, unsafe_allow_html=True)
        else:
            st.caption("No alternatives provided.")

        final_raw = section_map["final"].strip()
        final_points = []
        if final_raw:
            final_points = [line.strip("•-* \t") for line in final_raw.split("\n") if line.strip()]
            if len(final_points) <= 1 and ";" in final_raw:
                final_points = [item.strip("•-* \t") for item in final_raw.split(";") if item.strip()]
        if not final_points and final_raw:
            final_points = [final_raw]

        if final_points:
            checklist_html = "".join(
                f"<div style='margin-bottom:0.34rem;'>✔ {_esc(point)}</div>" for point in final_points
            )
        else:
            checklist_html = "<div>✔ No final recommendation provided.</div>"

        final_html = textwrap.dedent(
            f"""
            <div style="
                padding: 12px;
                border-radius: 10px;
                margin-bottom: 10px;
                background: #ffffff;
                border: 1px solid #e6ebf4;
                box-shadow: 0 4px 12px rgba(17, 37, 63, 0.08);
                color: #2b4058;
            ">
                <div style="font-weight: 800; margin-bottom: 0.4rem; color: #1d3552;">🧑‍⚕️ Final Plan</div>
                <div style="line-height: 1.5;">{checklist_html}</div>
            </div>
            """
        ).strip()
        st.markdown(final_html, unsafe_allow_html=True)

        st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)
        st.markdown(
            "<div style='font-weight:800; color:#1d3552; margin:0.6rem 0 0.45rem 0;'>🔊 Voice Assistant</div>",
            unsafe_allow_html=True,
        )

        voice_col_1, voice_col_2, voice_col_3 = st.columns([1, 1, 1.2])
        with voice_col_1:
            voice_lang = st.selectbox("Language", ["English", "Tamil"], key="voice_lang")
        with voice_col_2:
            st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)
            play_button = st.button("🔊 Play Explanation", key="play_voice")
        with voice_col_3:
            st.caption("Reads selected clinical sections")

        if play_button:
            speech_text = _build_speech_text(section_map, voice_lang)
            try:
                tts = gTTS(text=speech_text, lang="en" if voice_lang == "English" else "ta", slow=False)
                audio_file = "voice_output.mp3"
                tts.save(audio_file)

                with open(audio_file, "rb") as f:
                    st.audio(f.read(), format="audio/mp3")

                st.success(f"✓ Audio generated in {voice_lang}")
            except Exception as e:
                st.error(f"Audio generation error: {str(e)}")

        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

    st.caption("SafeMed AI supports informed decisions and is not a substitute for licensed medical diagnosis.")

else:
    st.markdown('<div class="module">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Ready to Analyze</div>', unsafe_allow_html=True)
    st.markdown(
        '<p class="mini-note">Complete the patient profile and run analysis to view a premium multi-panel safety report with risk posture, interaction intelligence, and AI recommendations.</p>',
        unsafe_allow_html=True,
    )
    st.markdown('</div>', unsafe_allow_html=True)
