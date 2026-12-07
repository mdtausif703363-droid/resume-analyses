import os
import time
import html
import pdfplumber
import streamlit as st
from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel
from typing import List

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODELS = ["gemini-3.5-flash-lite", "gemini-3.8-flash"]


class SkillGap(BaseModel):
    skill: str
    importance: str
    how_to_learn: str


class Improvement(BaseModel):
    section: str
    original: str
    improved: str


class Analysis(BaseModel):
    match_score: int
    ats_score: int
    summary: str
    matched_skills: List[str]
    skill_gaps: List[SkillGap]
    improvements: List[Improvement]
    missing_keywords: List[str]
    interview_questions: List[str]


def extract_text(file):
    if file.type == "application/pdf":
        with pdfplumber.open(file) as pdf:
            return "\n".join((p.extract_text() or "") for p in pdf.pages)
    return file.read().decode("utf-8", errors="ignore")


def analyze(resume_text, role, jd):
    prompt = f"""You are a senior technical recruiter and ATS expert.
Analyze the resume for the target role: "{role}".
Job description (optional): {jd or "Not provided, assume standard industry requirements."}

Rules:
- match_score and ats_score are integers 0-100, be honest and strict.
- summary: 2-3 sentences, direct and specific to this resume.
- importance must be exactly one of: High, Medium, Low.
- skill_gaps: max 6, each with a practical way to learn it quickly.
- improvements: max 4, rewrite weak resume bullets with action verbs and metrics.
- missing_keywords: ATS keywords absent from the resume.
- interview_questions: 5 likely questions for this role based on the resume.

RESUME:
{resume_text}
"""
    for model in MODELS:
        for attempt in range(3):
            try:
                res = client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config={"response_mime_type": "application/json", "response_schema": Analysis},
                )
                if res.parsed is not None:
                    return res.parsed
            except Exception as e:
                msg = str(e)
                if "404" in msg or "NOT_FOUND" in msg:
                    break
                if any(c in msg for c in ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "500", "INTERNAL")):
                    st.toast("Gemini is busy. Retrying...")
                    time.sleep(2 * (attempt + 1))
                    continue
                raise
    raise RuntimeError("Gemini is overloaded right now. Please wait a minute and try again.")


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');
body, .stApp, p, h1, h2, h3, h4, label, input, textarea, button, [data-baseweb="tab"] {font-family:'Manrope',sans-serif;}
.stApp, [data-testid="stAppViewContainer"] {background:#F4F6F8; color:#101828;}
#MainMenu, footer, header[data-testid="stHeader"] {display:none;}
.block-container {max-width:1080px; padding-top:1.6rem; padding-bottom:3rem;}
.brand {display:flex; align-items:center; gap:12px; margin-bottom:34px;}
.logo {width:38px; height:38px; border-radius:11px; background:#0F766E; color:#fff; font-weight:800; display:flex; align-items:center; justify-content:center; font-size:1.1rem;}
.wordmark {font-weight:800; font-size:1.25rem; color:#101828; letter-spacing:-0.01em;}
.hero {margin-bottom:28px; max-width:760px;}
.badge {display:inline-flex; align-items:center; background:#fff; color:#344054; font-size:.84rem; font-weight:600; padding:7px 14px; border-radius:999px; box-shadow:0 1px 2px rgba(16,24,40,.06);}
.badge i {width:8px; height:8px; border-radius:50%; background:#14B8A6; display:inline-block; margin-right:9px;}
.stApp .hero h1 {font-size:3rem; font-weight:800; line-height:1.1; letter-spacing:-0.03em; color:#101828; margin:18px 0 14px; padding:0;}
.stApp .hero p {font-size:1.12rem; line-height:1.65; color:#667085; margin:0;}
div[data-testid="stVerticalBlockBorderWrapper"] {background:#fff; border:0; border-radius:24px; padding:14px; box-shadow:0 1px 2px rgba(16,24,40,.04), 0 16px 40px rgba(16,24,40,.07);}
[data-testid="stFileUploaderDropzone"] {border:1.5px dashed #CBD5E1; border-radius:16px; background:#FAFBFC;}
.stApp input, .stApp textarea {border-radius:12px;}
.stApp .stButton > button, .stApp .stDownloadButton > button {background:#0F766E; border:0; border-radius:12px; padding:.8rem 2.2rem; box-shadow:0 6px 16px rgba(15,118,110,.25);}
.stApp .stButton > button p, .stApp .stDownloadButton > button p {color:#fff; font-weight:700; font-size:1rem;}
.stApp .stButton > button:hover, .stApp .stDownloadButton > button:hover {background:#115E59;}
.card {background:#fff; border-radius:24px; padding:28px; box-shadow:0 1px 2px rgba(16,24,40,.04), 0 16px 40px rgba(16,24,40,.07); height:100%;}
.score-card {text-align:center;}
.card-title {font-weight:700; font-size:1.02rem; color:#344054; margin-bottom:10px;}
.vpill {display:inline-block; font-weight:700; font-size:.88rem; padding:6px 14px; border-radius:999px; margin-top:6px;}
.summary {font-size:1.05rem; line-height:1.75; color:#344054; margin:0;}
.sec-title {font-size:1.2rem; font-weight:800; color:#101828; margin:4px 0 14px;}
.pill {display:inline-block; padding:8px 14px; border-radius:10px; font-size:.9rem; font-weight:600; margin:0 8px 10px 0;}
.pill.ok {background:#E6F6F1; color:#0B6B55;}
.pill.miss {background:#FFF4DD; color:#8A5200;}
.gap {background:#fff; border-radius:18px; padding:20px 22px; margin-bottom:14px; box-shadow:0 1px 2px rgba(16,24,40,.04), 0 8px 24px rgba(16,24,40,.06);}
.gap-head {display:flex; align-items:center; gap:10px; font-weight:700; font-size:1.05rem; margin-bottom:6px;}
.chip {font-size:.78rem; font-weight:700; padding:3px 10px; border-radius:999px;}
.chip.High {background:#FEE4E2; color:#B42318;}
.chip.Medium {background:#FEF0C7; color:#B54708;}
.chip.Low {background:#EAECF0; color:#475467;}
.gap-body {color:#667085; font-size:.96rem; line-height:1.65;}
.rewrite {background:#fff; border-radius:20px; padding:22px; margin-bottom:16px; box-shadow:0 1px 2px rgba(16,24,40,.04), 0 8px 24px rgba(16,24,40,.06);}
.where {font-weight:800; margin-bottom:12px; font-size:1.02rem;}
.ba {display:grid; grid-template-columns:1fr 1fr; gap:14px;}
.before, .after {border-radius:14px; padding:16px; font-size:.94rem; line-height:1.65;}
.before {background:#F2F4F7; color:#475467;}
.after {background:#E6F6F1; color:#0B4F40;}
.lbl {display:block; font-weight:700; font-size:.82rem; margin-bottom:6px; opacity:.8;}
.q {background:#fff; border-radius:16px; padding:18px 22px; margin-bottom:12px; font-weight:600; line-height:1.6; box-shadow:0 1px 2px rgba(16,24,40,.04), 0 8px 24px rgba(16,24,40,.06);}
.hint {text-align:center; color:#667085; padding:44px 20px; height:auto;}
.fine {text-align:center; color:#98A2B3; font-size:.85rem; margin-top:34px;}
.stTabs [data-baseweb="tab-list"] {background:#E7EAEE; border-radius:14px; padding:5px; gap:4px;}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {display:none;}
.stTabs [data-baseweb="tab"] {border-radius:10px; font-weight:700; padding:10px 18px; color:#475467;}
.stTabs [aria-selected="true"] {background:#fff; color:#0F766E; box-shadow:0 1px 3px rgba(16,24,40,.12);}
@media (max-width:700px) {.ba {grid-template-columns:1fr;} .stApp .hero h1 {font-size:2.1rem;}}
</style>
"""

HEAD = """
<div class="brand"><span class="logo">R</span><span class="wordmark">ResumeLens</span></div>
<div class="hero"><span class="badge"><i></i>Powered by Google Gemini</span>
<h1>Know how well your resume fits the job.</h1>
<p>Upload your resume and a target role. Get a match score, the skills you are missing, and rewrites you can paste straight in.</p></div>
"""


def esc(t):
    return html.escape(str(t))


def tone(score):
    if score >= 75:
        return "#12805C", "#E6F6F1", "Strong match"
    if score >= 50:
        return "#B54708", "#FEF0C7", "Partial match"
    return "#B42318", "#FEE4E2", "Needs work"


def ring_card(title, score):
    score = max(0, min(100, int(score)))
    color, bg, verdict = tone(score)
    c = 2 * 3.14159 * 62
    off = c * (1 - score / 100)
    svg = (
        '<svg width="170" height="170" viewBox="0 0 170 170">'
        '<circle cx="85" cy="85" r="62" fill="none" stroke="#EEF1F5" stroke-width="14"/>'
        f'<circle cx="85" cy="85" r="62" fill="none" stroke="{color}" stroke-width="14" '
        f'stroke-linecap="round" stroke-dasharray="{c:.1f}" stroke-dashoffset="{off:.1f}" '
        'transform="rotate(-90 85 85)"/>'
        f'<text x="85" y="94" text-anchor="middle" font-size="40" font-weight="800" fill="#101828">{score}</text>'
        '<text x="85" y="116" text-anchor="middle" font-size="13" font-weight="600" fill="#98A2B3">out of 100</text>'
        "</svg>"
    )
    return (
        f'<div class="card score-card"><div class="card-title">{title}</div>{svg}<br>'
        f'<span class="vpill" style="background:{bg};color:{color}">{verdict}</span></div>'
    )


def report_text(r, role):
    lines = [f"ResumeLens report for: {role}", "", f"Match score: {r.match_score}/100", f"ATS score: {r.ats_score}/100", "", r.summary, "", "Matched skills: " + ", ".join(r.matched_skills), "", "Skill gaps:"]
    lines += [f"- {g.skill} ({g.importance}): {g.how_to_learn}" for g in r.skill_gaps]
    lines += ["", "Rewrites:"]
    lines += [f"- [{i.section}] {i.original}\n  -> {i.improved}" for i in r.improvements]
    lines += ["", "Missing keywords: " + ", ".join(r.missing_keywords), "", "Interview questions:"]
    lines += [f"- {q}" for q in r.interview_questions]
    return "\n".join(lines)


def render(r, role):
    c1, c2, c3 = st.columns([1, 1, 1.6], gap="medium")
    c1.markdown(ring_card("Role match", r.match_score), unsafe_allow_html=True)
    c2.markdown(ring_card("ATS score", r.ats_score), unsafe_allow_html=True)
    c3.markdown(
        f'<div class="card"><div class="card-title">Summary for {esc(role)}</div>'
        f'<p class="summary">{esc(r.summary)}</p></div>',
        unsafe_allow_html=True,
    )
    st.write("")
    t1, t2, t3, t4 = st.tabs(["Skills", "Resume rewrites", "ATS keywords", "Interview prep"])

    with t1:
        st.write("")
        st.markdown('<div class="sec-title">Skills you already show</div>', unsafe_allow_html=True)
        st.markdown("".join(f'<span class="pill ok">{esc(s)}</span>' for s in r.matched_skills), unsafe_allow_html=True)
        st.markdown('<div class="sec-title" style="margin-top:22px">Skills to build next</div>', unsafe_allow_html=True)
        for g in r.skill_gaps:
            imp = g.importance if g.importance in ("High", "Medium", "Low") else "Low"
            st.markdown(
                f'<div class="gap"><div class="gap-head">{esc(g.skill)}'
                f'<span class="chip {imp}">{esc(imp)} priority</span></div>'
                f'<div class="gap-body">{esc(g.how_to_learn)}</div></div>',
                unsafe_allow_html=True,
            )

    with t2:
        st.write("")
        for i in r.improvements:
            st.markdown(
                f'<div class="rewrite"><div class="where">{esc(i.section)}</div><div class="ba">'
                f'<div class="before"><span class="lbl">Before</span>{esc(i.original)}</div>'
                f'<div class="after"><span class="lbl">After</span>{esc(i.improved)}</div></div></div>',
                unsafe_allow_html=True,
            )

    with t3:
        st.write("")
        st.markdown('<div class="sec-title">Add these where they honestly apply</div>', unsafe_allow_html=True)
        st.markdown("".join(f'<span class="pill miss">{esc(k)}</span>' for k in r.missing_keywords), unsafe_allow_html=True)

    with t4:
        st.write("")
        for q in r.interview_questions:
            st.markdown(f'<div class="q">{esc(q)}</div>', unsafe_allow_html=True)

    st.write("")
    st.download_button("Download report", report_text(r, role), file_name="resumelens_report.txt")


st.set_page_config(page_title="ResumeLens - AI Resume Analyzer", page_icon="📄", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
st.markdown(HEAD, unsafe_allow_html=True)

with st.container(border=True):
    col1, col2 = st.columns(2, gap="large")
    with col1:
        file = st.file_uploader("Resume (PDF or TXT)", type=["pdf", "txt"])
    with col2:
        role = st.text_input("Target job role", placeholder="e.g. Python Developer")
        jd = st.text_area("Job description (optional)", height=110, placeholder="Paste the job posting for a sharper match score")
    go = st.button("Analyze my resume")

if go:
    if not file or not role.strip():
        st.warning("Upload a resume and enter a target role to continue.")
    else:
        text = extract_text(file)
        if len(text.strip()) < 50:
            st.error("We couldn't read any text from this file. Try a text-based PDF or a TXT file.")
        else:
            with st.spinner("Analyzing your resume. This takes 10 to 20 seconds..."):
                try:
                    st.session_state["result"] = (analyze(text, role.strip(), jd), role.strip())
                except Exception as e:
                    st.error(f"Analysis failed: {e}")

st.write("")
if "result" in st.session_state:
    render(*st.session_state["result"])
else:
    st.markdown('<div class="card hint">Add a resume and a role above, then press Analyze. Your results will appear here.</div>', unsafe_allow_html=True)

st.markdown('<div class="fine">This app does not store your resume.</div>', unsafe_allow_html=True)