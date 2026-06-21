"""
CareerFit AI — Premium SaaS Frontend
A production-grade career intelligence platform with dark glassmorphism design,
interactive career explorer, animated loading states, timeline roadmaps,
and video resource cards.
"""

import os
import csv
import json
import time
import math
import threading
import requests
import streamlit as st
import plotly.graph_objects as go
from pathlib import Path

# ─────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────
API_BASE = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
_base_dir = Path(__file__).parent
if not (_base_dir / "data").exists():
    _base_dir = _base_dir.parent
ROLES_CSV = _base_dir / "data" / "processed" / "roles_master.csv"
print(f"DEBUG: ROLES_CSV path resolved to {ROLES_CSV}")

st.set_page_config(
    page_title="CareerFit AI — AI Career Intelligence",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize Session State
for key, default in {
    "workflow_step": 1, "resume_id": "", "candidate_id": "",
    "candidate_name": "", "parsed_data": {}, "selected_role": "",
    "last_analysis": None, "recommended_roles": [], "history": [],
    "role_search_query": "", "selected_category": "All",
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ─────────────────────────────────────────────
# Data Loading — All 205 Roles
# ─────────────────────────────────────────────
ROLE_CATEGORIES = {
    "AI / ML": ["artificial intelligence", "machine learning", "ml ", "ai ", "deep learning", "nlp", "computer vision"],
    "DevOps": ["devops", "devsecops", "sre", "site reliability", "build engineer", "release engineer", "ansible", "terraform", "puppet", "chef", "jenkins", "docker engineer", "kubernetes", "ci/cd", "consul", "vault", "nomad", "packer", "octopus", "bamboo", "teamcity"],
    "Cloud": ["cloud", "aws", "azure", "gcp", "openstack", "openshift"],
    "Data": ["data ", "big data", "database", "etl", "data analyst", "data architect", "data engineer", "data model", "data scien", "admin big data", "elk", "splunk", "datadog", "fluentd"],
    "Web Dev": ["web ", "front end", "full stack", "react", "javascript", "php", "wordpress", ".net", "ruby on rails", "mulesoft", "sharepoint", "ui developer", "ui designer", "ux designer"],
    "Security": ["security", "cyber", "fortify", "falco", "twistlock", "sonarqube", "notary"],
    "Mobile": ["mobile", "android", "ios"],
    "QA / Testing": ["qa ", "quality assurance", "selenium", "junit", "pytest", "jacoco", "coverage"],
}

@st.cache_data(ttl=3600)
def load_all_roles():
    roles = []
    try:
        with open(ROLES_CSV, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                name = row.get("role_name", "").strip()
                if not name:
                    continue
                skills = row.get("skills", "")
                certs = row.get("certifications", "")
                source = row.get("source", "")
                job_desc = row.get("job_description", "")
                category = _categorize(name, skills)
                skill_list = [s.strip() for s in skills.split(",") if s.strip()]
                roles.append({
                    "name": name, "skills": skill_list, "skills_str": skills,
                    "certifications": certs, "source": source, "category": category,
                    "job_description": job_desc
                })
    except Exception as e:
        print(f"ERROR: Failed to load roles: {e}")
        pass
    print(f"DEBUG: Successfully loaded {len(roles)} roles from CSV.")
    return roles

def _categorize(name: str, skills: str) -> str:
    combined = (name + " " + skills).lower()
    for cat, keywords in ROLE_CATEGORIES.items():
        for kw in keywords:
            if kw in combined:
                return cat
    return "Engineering"


# ─────────────────────────────────────────────
# Premium CSS — Design System
# ─────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500&display=swap');

    /* ── CSS Custom Properties ── */
    :root {
        --bg-primary: #080b16;
        --bg-card: rgba(255, 255, 255, 0.05);
        --bg-card-hover: rgba(139, 92, 246, 0.1);
        --border-subtle: rgba(139, 92, 246, 0.18);
        --border-accent: rgba(139, 92, 246, 0.4);
        --text-primary: #FFFFFF;
        --text-secondary: #D1D5DB;
        --text-muted: #9CA3AF;
        --accent-purple: #a78bfa;
        --accent-violet: #7c3aed;
        --accent-blue: #60a5fa;
        --accent-green: #4ade80;
        --accent-red: #f87171;
        --accent-yellow: #fbbf24;
        --accent-pink: #f472b6;
        --accent-cyan: #22d3ee;
        --radius-sm: 8px;
        --radius-md: 12px;
        --radius-lg: 16px;
        --radius-xl: 20px;
        --radius-full: 50px;
        --shadow-glow: 0 0 30px rgba(139, 92, 246, 0.15);
        --transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }

    /* ── Reset & Base ── */
    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
        font-size: 18px !important;
        line-height: 1.65 !important;
        color: var(--text-primary) !important;
    }
    code, pre, .stCode { font-family: 'JetBrains Mono', monospace !important; }
    
    /* Global contrast overrides for native components */
    p, li, .stMarkdown, .stText { color: var(--text-secondary) !important; }
    h1, h2, h3, h4, h5, h6, strong, b { color: var(--text-primary) !important; }
    div[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { 
        color: var(--text-muted) !important; 
        font-size: 0.85rem !important;
    }
    .stSelectbox label, .stRadio label, .stTextInput label, .stTextArea label, [data-testid="stSidebar"] label p { 
        color: var(--text-secondary) !important; 
        font-weight: 600 !important;
    }
    /* Fix Dropdown options text color to be black on white backgrounds */
    div[role="listbox"] ul li, div[data-baseweb="select"] ul li, ul[role="listbox"] li, div[data-baseweb="popover"] li, div[data-baseweb="popover"] span {
        color: #000000 !important;
    }
    /* Increase brightness on subtle borders */
    hr { border-color: rgba(255,255,255,0.1) !important; }

    .stApp {
        background: var(--bg-primary);
        background-image:
            radial-gradient(ellipse 80% 50% at 20% 40%, rgba(88, 28, 235, 0.12), transparent),
            radial-gradient(ellipse 60% 40% at 80% 20%, rgba(15, 160, 230, 0.08), transparent),
            radial-gradient(ellipse 50% 50% at 50% 90%, rgba(168, 85, 247, 0.06), transparent);
    }

    /* ── Hide Streamlit defaults ── */
    #MainMenu, footer, header { visibility: hidden; }
    .stDeployButton { display: none; }

    /* ── Sidebar ── */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0c0f1e 0%, #0a0d1a 100%) !important;
        border-right: 1px solid var(--border-subtle) !important;
    }
    section[data-testid="stSidebar"] .stMarkdown p,
    section[data-testid="stSidebar"] .stMarkdown span { color: var(--text-secondary) !important; }

    /* ── Glass Card ── */
    .glass-card {
        background: linear-gradient(135deg, rgba(255,255,255,0.04) 0%, rgba(255,255,255,0.01) 100%);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-lg);
        padding: 1.25rem;
        margin: 0.5rem 0;
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        box-shadow: 0 8px 32px rgba(0,0,0,0.3), inset 0 1px 0 rgba(255,255,255,0.05);
        transition: var(--transition);
    }
    .glass-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 12px 40px rgba(139, 92, 246, 0.15), inset 0 1px 0 rgba(255,255,255,0.08);
    }

    /* ── Animated Gradient Border Card ── */
    .glow-card {
        position: relative;
        background: linear-gradient(135deg, rgba(255,255,255,0.04), rgba(255,255,255,0.01));
        border-radius: var(--radius-lg);
        padding: 1.25rem;
        overflow: hidden;
        transition: var(--transition);
    }
    .glow-card::before {
        content: '';
        position: absolute;
        inset: 0;
        border-radius: var(--radius-lg);
        padding: 1px;
        background: linear-gradient(135deg, var(--accent-purple), var(--accent-blue), var(--accent-pink));
        -webkit-mask: linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0);
        -webkit-mask-composite: xor;
        mask-composite: exclude;
        opacity: 0.5;
        transition: opacity 0.3s ease;
    }
    .glow-card:hover::before { opacity: 1; }
    .glow-card:hover { transform: translateY(-3px); box-shadow: var(--shadow-glow); }

    /* ── Hero ── */
    .hero-title {
        font-size: 4.2rem;
        font-weight: 900;
        text-align: center;
        letter-spacing: -2.5px;
        line-height: 1.05;
        margin-top: 1rem;
        margin-bottom: 0.5rem;
        background: linear-gradient(135deg, #a78bfa 0%, #7c3aed 25%, #c084fc 50%, #60a5fa 75%, #a78bfa 100%);
        background-size: 200% auto;
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        animation: gradient-shift 4s ease infinite;
    }
    @keyframes gradient-shift {
        0%, 100% { background-position: 0% center; }
        50% { background-position: 200% center; }
    }
    .hero-sub {
        text-align: center;
        font-size: 1.15rem;
        color: var(--text-muted);
        font-weight: 500;
        letter-spacing: 3px;
        text-transform: uppercase;
        margin-bottom: 0.5rem;
    }
    .hero-tagline {
        text-align: center;
        font-size: 1.05rem;
        color: var(--text-secondary);
        max-width: 600px;
        margin: 0 auto 2rem;
        line-height: 1.7;
    }

    /* ── Stat Counter ── */
    .stat-row {
        display: flex;
        justify-content: center;
        gap: 3rem;
        margin: 2rem 0 2.5rem;
        flex-wrap: wrap;
    }
    .stat-item {
        text-align: center;
    }
    .stat-number {
        font-size: 2.4rem;
        font-weight: 900;
        letter-spacing: -1px;
        background: linear-gradient(135deg, var(--accent-purple), var(--accent-blue));
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .stat-label {
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 2px;
        color: var(--text-muted);
        margin-top: 2px;
    }

    /* ── Feature Cards ── */
    .feature-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 1.25rem;
        margin: 1.5rem 0 2.5rem;
    }
    .feature-card {
        background: linear-gradient(135deg, rgba(255,255,255,0.03), rgba(255,255,255,0.01));
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-lg);
        padding: 1.75rem 1.5rem;
        text-align: center;
        transition: var(--transition);
    }
    .feature-card:hover {
        transform: translateY(-4px);
        border-color: var(--border-accent);
        box-shadow: var(--shadow-glow);
    }
    .feature-icon {
        font-size: 2.5rem;
        margin-bottom: 0.75rem;
        filter: drop-shadow(0 0 15px rgba(139,92,246,0.4));
    }
    .feature-title {
        font-size: 1.05rem;
        font-weight: 800;
        color: var(--text-primary);
        margin-bottom: 0.5rem;
    }
    .feature-desc {
        font-size: 0.82rem;
        color: var(--text-muted);
        line-height: 1.5;
    }

    /* ── Workflow Progress ── */
    .workflow-container {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: rgba(255,255,255,0.02);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-md);
        padding: 0.75rem 2rem;
        margin-bottom: 2rem;
        backdrop-filter: blur(10px);
    }
    .workflow-step {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 0.85rem;
        font-weight: 600;
        color: var(--text-muted);
        transition: color 0.3s ease;
    }
    .workflow-step.active { color: var(--accent-purple); }
    .workflow-step.completed { color: var(--accent-green); }
    .workflow-badge {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 26px; height: 26px;
        border-radius: 50%;
        border: 2px solid #475569;
        font-size: 0.75rem;
        font-weight: 700;
        transition: var(--transition);
    }
    .workflow-step.active .workflow-badge {
        border-color: var(--accent-violet);
        background: var(--accent-violet);
        color: white;
        box-shadow: 0 0 12px rgba(124,58,237,0.5);
    }
    .workflow-step.completed .workflow-badge {
        border-color: #22c55e;
        background: #22c55e;
        color: white;
    }
    .workflow-connector {
        flex-grow: 1; height: 2px;
        background: #334155; margin: 0 1rem;
    }
    .workflow-connector.completed { background: linear-gradient(90deg, #22c55e, #4ade80); }

    /* ── Metric Card ── */
    .metric-card {
        background: linear-gradient(135deg, rgba(139,92,246,0.06), rgba(59,130,246,0.04));
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-md);
        padding: 1.25rem;
        text-align: center;
        position: relative;
        overflow: hidden;
        transition: var(--transition);
    }
    .metric-card:hover { border-color: var(--border-accent); }
    .metric-card::after {
        content: '';
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 3px;
        background: linear-gradient(90deg, var(--accent-purple), var(--accent-blue));
        opacity: 0;
        transition: opacity 0.3s ease;
    }
    .metric-card:hover::after { opacity: 1; }
    .metric-value {
        font-size: 2rem;
        font-weight: 900;
        letter-spacing: -1px;
    }
    .metric-label {
        font-size: 0.7rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 1.5px;
        color: var(--text-secondary);
        margin-top: 0.4rem;
    }

    /* ── Skill Chips ── */
    .chip-container { display: flex; flex-wrap: wrap; gap: 8px; margin: 0.5rem 0; }
    .skill-chip {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        padding: 5px 14px;
        border-radius: var(--radius-full);
        font-size: 0.76rem;
        font-weight: 600;
        letter-spacing: 0.3px;
        transition: var(--transition);
        cursor: default;
    }
    .skill-chip:hover { transform: scale(1.06); }
    .chip-matched { background: rgba(34,197,94,0.1); border: 1px solid rgba(34,197,94,0.3); color: #4ade80; }
    .chip-critical { background: rgba(239,68,68,0.1); border: 1px solid rgba(239,68,68,0.3); color: #f87171; }
    .chip-high { background: rgba(249,115,22,0.1); border: 1px solid rgba(249,115,22,0.3); color: #fb923c; }
    .chip-medium { background: rgba(234,179,8,0.1); border: 1px solid rgba(234,179,8,0.3); color: #facc15; }
    .chip-low { background: rgba(59,130,246,0.1); border: 1px solid rgba(59,130,246,0.3); color: #60a5fa; }
    .chip-generic { background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.1); color: #cbd5e1; }

    /* ── Category Badges ── */
    .cat-badge {
        display: inline-block;
        padding: 3px 10px;
        border-radius: var(--radius-full);
        font-size: 0.65rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.8px;
    }
    .cat-ai { background: rgba(168,85,247,0.12); color: #c084fc; border: 1px solid rgba(168,85,247,0.3); }
    .cat-devops { background: rgba(59,130,246,0.12); color: #60a5fa; border: 1px solid rgba(59,130,246,0.3); }
    .cat-cloud { background: rgba(34,211,238,0.12); color: #22d3ee; border: 1px solid rgba(34,211,238,0.3); }
    .cat-data { background: rgba(251,191,36,0.12); color: #fbbf24; border: 1px solid rgba(251,191,36,0.3); }
    .cat-web { background: rgba(236,72,153,0.12); color: #f472b6; border: 1px solid rgba(236,72,153,0.3); }
    .cat-security { background: rgba(239,68,68,0.12); color: #f87171; border: 1px solid rgba(239,68,68,0.3); }
    .cat-mobile { background: rgba(34,197,94,0.12); color: #4ade80; border: 1px solid rgba(34,197,94,0.3); }
    .cat-qa { background: rgba(99,102,241,0.12); color: #818cf8; border: 1px solid rgba(99,102,241,0.3); }
    .cat-eng { background: rgba(148,163,184,0.12); color: #94a3b8; border: 1px solid rgba(148,163,184,0.3); }

    /* ── Role Card (Explorer) ── */
    .role-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 0.75rem;
    }
    .role-card {
        background: var(--bg-card);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-md);
        padding: 1rem 1.15rem;
        transition: var(--transition);
        cursor: pointer;
    }
    .role-card:hover {
        background: var(--bg-card-hover);
        border-color: var(--border-accent);
        transform: translateY(-2px);
        box-shadow: var(--shadow-glow);
    }
    .role-card-name {
        font-size: 0.95rem;
        font-weight: 800;
        color: var(--text-primary);
        margin-bottom: 6px;
        line-height: 1.3;
    }

    /* ── Skeleton Loaders ── */
    .skeleton {
        background: linear-gradient(90deg, rgba(255,255,255,0.03) 25%, rgba(255,255,255,0.08) 50%, rgba(255,255,255,0.03) 75%);
        background-size: 200% 100%;
        animation: loading 1.5s infinite;
        border-radius: var(--radius-sm);
    }
    @keyframes loading {
        0% { background-position: 200% 0; }
        100% { background-position: -200% 0; }
    }
    
    /* ── Polished Progress Bar ── */
    .stProgress > div > div > div > div {
        background: linear-gradient(90deg, var(--accent-purple), var(--accent-blue));
        border-radius: var(--radius-full);
        box-shadow: 0 0 10px rgba(139, 92, 246, 0.4);
    }
    .role-card-meta {
        font-size: 0.72rem;
        color: var(--text-muted);
        display: flex;
        align-items: center;
        gap: 8px;
    }

    /* ── Tabs ── */
    .stTabs [data-baseweb="tab-list"] {
        background: rgba(255,255,255,0.02);
        border: 1px solid var(--border-subtle);
        border-radius: 14px;
        padding: 5px;
        gap: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 10px;
        font-weight: 600;
        font-size: 0.88rem;
        color: var(--text-muted);
        padding: 10px 20px;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #7c3aed, #a855f7) !important;
        color: white !important;
        box-shadow: 0 4px 15px rgba(139,92,246,0.3);
    }

    /* ── Buttons ── */
    .stButton > button {
        background: linear-gradient(135deg, #7c3aed 0%, #a855f7 50%, #6366f1 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: var(--radius-md) !important;
        padding: 0.7rem 2rem !important;
        font-weight: 700 !important;
        font-size: 0.92rem !important;
        letter-spacing: 0.3px !important;
        transition: var(--transition) !important;
        box-shadow: 0 4px 15px rgba(139,92,246,0.25) !important;
    }
    .stButton > button:hover {
        transform: translateY(-3px) !important;
        box-shadow: 0 8px 30px rgba(139,92,246,0.4) !important;
    }

    /* ── Inputs ── */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea {
        border-radius: var(--radius-sm) !important;
        font-size: 0.95rem !important;
        transition: border-color 0.2s ease !important;
    }

    /* ── File uploader ── */
    .stFileUploader > div { border-radius: var(--radius-md) !important; }
    .stFileUploader > div > div {
        background: rgba(255,255,255,0.02) !important;
        border: 2px dashed rgba(139,92,246,0.2) !important;
        border-radius: var(--radius-md) !important;
    }

    /* ── Status Dots ── */
    .status-dot {
        width: 8px; height: 8px;
        border-radius: 50%;
        display: inline-block;
        margin-right: 6px;
    }
    .dot-online { background: #4ade80; box-shadow: 0 0 8px rgba(74,222,128,0.6); }
    .dot-offline { background: #f87171; box-shadow: 0 0 8px rgba(248,113,113,0.6); }

    /* ── Timeline (Roadmap) ── */
    .timeline {
        position: relative;
        padding-left: 40px;
        margin: 1.5rem 0;
    }
    .timeline::before {
        content: '';
        position: absolute;
        left: 15px; top: 0; bottom: 0;
        width: 2px;
        background: linear-gradient(180deg, var(--accent-purple), var(--accent-pink), var(--accent-green));
        border-radius: 2px;
    }
    .timeline-node {
        position: relative;
        margin-bottom: 1.25rem;
        padding: 1rem 1.25rem;
        background: var(--bg-card);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-md);
        transition: var(--transition);
    }
    .timeline-node:hover {
        border-color: var(--border-accent);
        background: var(--bg-card-hover);
    }
    .timeline-node::before {
        content: '';
        position: absolute;
        left: -33px; top: 1.25rem;
        width: 12px; height: 12px;
        border-radius: 50%;
        border: 2px solid var(--accent-purple);
        background: var(--bg-primary);
    }
    .timeline-node.phase-1::before { border-color: var(--accent-purple); box-shadow: 0 0 8px rgba(167,139,250,0.5); }
    .timeline-node.phase-2::before { border-color: var(--accent-pink); box-shadow: 0 0 8px rgba(244,114,182,0.5); }
    .timeline-node.phase-3::before { border-color: var(--accent-green); box-shadow: 0 0 8px rgba(74,222,128,0.5); }
    .tl-week {
        font-size: 0.7rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 1.5px;
        margin-bottom: 4px;
    }
    .tl-week.p1 { color: var(--accent-purple); }
    .tl-week.p2 { color: var(--accent-pink); }
    .tl-week.p3 { color: var(--accent-green); }
    .tl-focus {
        font-size: 1rem;
        font-weight: 700;
        color: var(--text-primary);
        margin-bottom: 8px;
    }
    .tl-task {
        font-size: 0.82rem;
        color: var(--text-secondary);
        padding: 3px 0;
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .tl-task::before {
        content: '▸';
        color: var(--accent-purple);
        font-weight: 700;
    }

    /* ── Video Resource Card ── */
    .video-card {
        background: var(--bg-card);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-md);
        overflow: hidden;
        transition: var(--transition);
    }
    .video-card:hover {
        border-color: var(--border-accent);
        transform: translateY(-3px);
        box-shadow: var(--shadow-glow);
    }
    .video-thumb {
        height: 100px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 2.5rem;
        position: relative;
    }
    .video-thumb .play-btn {
        width: 44px; height: 44px;
        background: rgba(255,255,255,0.15);
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        backdrop-filter: blur(10px);
        font-size: 1.2rem;
        transition: var(--transition);
    }
    .video-card:hover .play-btn {
        background: rgba(139,92,246,0.6);
        transform: scale(1.15);
    }
    .video-body {
        padding: 0.85rem 1rem;
    }
    .video-title {
        font-size: 0.82rem;
        font-weight: 700;
        color: var(--text-primary);
        line-height: 1.4;
        height: 2.8em;
        overflow: hidden;
        display: -webkit-box;
        -webkit-line-clamp: 2;
        -webkit-box-orient: vertical;
    }
    .video-channel {
        font-size: 0.7rem;
        color: var(--text-muted);
        margin: 4px 0 8px;
        display: flex;
        align-items: center;
        gap: 5px;
    }
    .channel-dot {
        width: 5px; height: 5px;
        border-radius: 50%;
        background: var(--accent-purple);
    }
    .video-cta {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        font-size: 0.75rem;
        font-weight: 700;
        color: var(--accent-purple);
        text-decoration: none;
        transition: color 0.2s ease;
    }
    .video-cta:hover { color: var(--accent-blue); }

    .diff-badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 0.6rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .diff-beginner { background: rgba(34,197,94,0.12); color: #4ade80; border: 1px solid rgba(34,197,94,0.25); }
    .diff-intermediate { background: rgba(59,130,246,0.12); color: #60a5fa; border: 1px solid rgba(59,130,246,0.25); }
    .diff-advanced { background: rgba(239,68,68,0.12); color: #f87171; border: 1px solid rgba(239,68,68,0.25); }

    /* ── Pipeline Loader ── */
    .pipeline-stage {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 0.65rem 1rem;
        border-radius: var(--radius-sm);
        margin-bottom: 6px;
        font-size: 0.88rem;
        font-weight: 600;
        transition: var(--transition);
    }
    .pipeline-stage.pending { color: var(--text-muted); background: transparent; }
    .pipeline-stage.active {
        color: var(--accent-purple);
        background: rgba(139,92,246,0.06);
        border: 1px solid rgba(139,92,246,0.15);
    }
    .pipeline-stage.done {
        color: var(--accent-green);
        background: rgba(34,197,94,0.04);
    }
    .stage-icon { font-size: 1.1rem; width: 24px; text-align: center; }

    /* ── Rank Badge ── */
    .rank-badge {
        width: 28px; height: 28px;
        border-radius: 8px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 0.75rem;
        font-weight: 900;
    }
    .rank-1 { background: linear-gradient(135deg, #fbbf24, #f59e0b); color: #1a1a2e; }
    .rank-2 { background: linear-gradient(135deg, #94a3b8, #64748b); color: white; }
    .rank-3 { background: linear-gradient(135deg, #cd7f32, #b8860b); color: white; }
    .rank-n { background: rgba(255,255,255,0.06); color: var(--text-secondary); }

    /* ── Score Bar ── */
    .score-bar-container {
        height: 6px;
        background: rgba(255,255,255,0.06);
        border-radius: 3px;
        overflow: hidden;
        margin-top: 6px;
    }
    .score-bar-fill {
        height: 100%;
        border-radius: 3px;
        background: linear-gradient(90deg, var(--accent-purple), var(--accent-blue));
        transition: width 0.6s ease;
    }

    /* ── Responsive ── */
    @media (max-width: 1024px) {
        .hero-title { font-size: 2.8rem; }
        .feature-grid { grid-template-columns: repeat(2, 1fr); }
        .role-grid { grid-template-columns: repeat(2, 1fr); }
        .stat-row { gap: 2rem; }
    }
    @media (max-width: 768px) {
        .hero-title { font-size: 2.2rem; letter-spacing: -1px; }
        .hero-sub { font-size: 0.85rem; letter-spacing: 2px; }
        .feature-grid { grid-template-columns: 1fr; }
        .role-grid { grid-template-columns: 1fr; }
        .stat-row { gap: 1.5rem; }
        .stat-number { font-size: 1.8rem; }
        .workflow-container { padding: 0.5rem 1rem; flex-wrap: wrap; gap: 0.5rem; }
        .workflow-step { font-size: 0.75rem; }
    }
    /* ── Premium UI Overhaul ── */
    h1, h2, h3 { letter-spacing: -0.5px; }
    .premium-title { 
        font-size: 2.2rem !important; 
        font-weight: 900 !important; 
        background: linear-gradient(90deg, #a78bfa, #60a5fa); 
        -webkit-background-clip: text; 
        -webkit-text-fill-color: transparent; 
        margin-bottom: 0px;
    }
    .premium-subtitle {
        font-size: 0.85rem; font-weight: 700; text-transform: uppercase;
        letter-spacing: 2px; color: var(--text-muted);
    }
    
    /* Chips */
    .chip-container { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 10px; }
    .skill-chip { 
        font-size: 0.95rem; font-weight: 600; padding: 6px 14px; 
        border-radius: 20px; transition: all 0.3s ease; 
        display: inline-block;
    }
    .chip-matched { background: rgba(74, 222, 128, 0.15); color: #4ade80; border: 1px solid rgba(74, 222, 128, 0.4); }
    .chip-critical { background: rgba(248, 113, 113, 0.15); color: #f87171; border: 1px solid rgba(248, 113, 113, 0.4); }
    .chip-high { background: rgba(251, 191, 36, 0.15); color: #fbbf24; border: 1px solid rgba(251, 191, 36, 0.4); }
    .chip-medium { background: rgba(96, 165, 250, 0.15); color: #60a5fa; border: 1px solid rgba(96, 165, 250, 0.4); }
    .chip-low { background: rgba(156, 163, 175, 0.15); color: #9ca3af; border: 1px solid rgba(156, 163, 175, 0.4); }
    .skill-chip:hover { transform: scale(1.05); filter: brightness(1.2); cursor: default; }

    /* Gap Cards */
    .gap-card { 
        background: rgba(255, 255, 255, 0.03); 
        border-left: 4px solid var(--accent-red); 
        padding: 16px; 
        border-radius: 8px; 
        margin-bottom: 12px; 
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        display: flex;
        flex-direction: column;
        gap: 6px;
    }
    .gap-card:hover { 
        background: rgba(248, 113, 113, 0.08); 
        transform: translateX(5px); 
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
    }
    .gap-card-title {
        font-size: 1.1rem;
        font-weight: 800;
        color: var(--text-primary);
    }
    .gap-card-desc {
        font-size: 0.9rem;
        color: var(--text-secondary);
        line-height: 1.4;
    }

    /* ── Streamlit Tabs Overhaul ── */
    div[data-testid="stTabs"] {
        background: rgba(255, 255, 255, 0.02);
        padding: 10px;
        border-radius: var(--radius-lg);
        border: 1px solid var(--border-subtle);
        box-shadow: inset 0 2px 10px rgba(0,0,0,0.2);
        margin-top: 1rem;
        margin-bottom: 1rem;
    }
    button[data-baseweb="tab"] {
        background: rgba(255, 255, 255, 0.05) !important;
        border: 1px solid rgba(255,255,255,0.1) !important;
        border-radius: var(--radius-md) !important;
        margin-right: 8px !important;
        padding: 8px 16px !important;
        transition: all 0.3s ease !important;
    }
    button[data-baseweb="tab"]:hover {
        background: rgba(139, 92, 246, 0.15) !important;
        border-color: rgba(139, 92, 246, 0.4) !important;
        transform: translateY(-2px);
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        background: linear-gradient(135deg, var(--accent-violet), var(--accent-blue)) !important;
        border-color: transparent !important;
        box-shadow: 0 4px 15px rgba(139, 92, 246, 0.3) !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] p {
        color: white !important;
        font-weight: 800 !important;
    }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# API Helpers
# ─────────────────────────────────────────────
def api_health() -> dict:
    try:
        r = requests.get(f"{API_BASE}/health", timeout=3)
        return r.json()
    except Exception:
        return {"status": "offline", "database": "unknown"}


def api_upload_resume(file, full_name, email, phone) -> dict | None:
    try:
        files = {"file": (file.name, file.read(), "application/pdf")}
        data = {"full_name": full_name, "email": email}
        if phone:
            data["phone"] = phone
        r = requests.post(f"{API_BASE}/resumes/upload", files=files, data=data, timeout=60)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.HTTPError as e:
        error_msg = str(e)
        if e.response is not None:
            try:
                error_data = e.response.json()
                if "detail" in error_data:
                    error_msg = error_data["detail"]
            except ValueError:
                pass
        if "Validation Failed" in error_msg:
            # Cute, friendly error formatting
            st.markdown(f"""
            <div style="background: rgba(251, 191, 36, 0.05); border: 1px solid rgba(251, 191, 36, 0.3); border-left: 4px solid #fbbf24; padding: 16px; border-radius: 12px; margin-bottom: 1rem;">
                <div style="font-size: 1.05rem; font-weight: 800; color: #fbbf24; display: flex; align-items: center; gap: 8px;">
                    <span>🥺</span> Oops! I couldn't quite read that
                </div>
                <div style="color: var(--text-secondary); margin-top: 8px; font-size: 0.95rem; line-height: 1.5;">
                    It looks like this document doesn't have standard resume sections (like Skills, Experience, or Education). Could you please upload a valid resume PDF?
                </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.error(f"❌ Upload failed: {error_msg}")
        return None
    except Exception as e:
        st.error(f"❌ Upload failed. Ensure the API server is running. Detail: {e}")
        return None


def api_search_roles(query: str, mode: str = "career_goal", top_k: int = 5) -> list:
    try:
        r = requests.get(f"{API_BASE}/roles/search", params={"query": query, "mode": mode, "top_k": top_k}, timeout=15)
        r.raise_for_status()
        return r.json()
    except Exception:
        return []


def api_resolve_role(query: str) -> dict:
    try:
        r = requests.get(f"{API_BASE}/roles/resolve", params={"query": query}, timeout=15)
        r.raise_for_status()
        return r.json()
    except Exception:
        return {"resolved": False, "query": query, "exact_match": None, "closest_roles": []}


def api_run_analysis(resume_id, job_description, analysis_mode, roadmap_duration) -> dict | None:
    try:
        payload = {
            "resume_id": str(resume_id),
            "job_description": job_description,
            "analysis_mode": analysis_mode,
            "roadmap_duration": roadmap_duration
        }
        print(f"[DEBUG] Analysis Request Payload: {payload}")
        r = requests.post(f"{API_BASE}/analysis", json=payload, timeout=180)
        print(f"[DEBUG] Analysis Response Status: {r.status_code}")
        if r.status_code != 201:
            print(f"[DEBUG] Analysis Response Body: {r.text[:2000]}")
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Analysis pipeline execution failed: {e}"}


def api_get_candidate_analyses(candidate_id) -> list:
    try:
        r = requests.get(f"{API_BASE}/candidates/{candidate_id}/analyses", timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception:
        return []


def api_rewrite_resume(resume_id, target_role) -> dict | None:
    try:
        r = requests.post(f"{API_BASE}/resumes/{resume_id}/rewrite", params={"target_role": target_role}, timeout=60)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return None

def api_run_studio_analysis(resume_id, target_role) -> dict | None:
    try:
        payload = {"resume_id": str(resume_id), "target_role": target_role}
        r = requests.post(f"{API_BASE}/studio/analyze", json=payload, timeout=180)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        return {"error": "Cannot connect to the backend server. Please ensure it is running."}
    except Exception as e:
        return {"error": "AI provider temporarily unavailable. Switching to backup intelligence mode."}

def api_interview_setup(resume_id, target_role, difficulty, num_questions=5, gap_analysis=None, studio_analysis=None) -> dict | None:
    try:
        payload = {
            "resume_id": str(resume_id),
            "target_role": target_role,
            "difficulty": difficulty,
            "num_questions": num_questions,
            "gap_analysis": gap_analysis,
            "studio_analysis": studio_analysis
        }
        r = requests.post(f"{API_BASE}/interview/setup", json=payload, timeout=180)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        return {"error": "Cannot connect to the backend server. Please ensure it is running."}
    except Exception as e:
        return {"error": "AI provider temporarily unavailable. Switching to backup intelligence mode."}

def api_interview_evaluate(question, answer, expected_concepts, difficulty) -> dict | None:
    try:
        payload = {
            "question": question,
            "candidate_answer": answer,
            "expected_concepts": expected_concepts,
            "difficulty": difficulty
        }
        r = requests.post(f"{API_BASE}/interview/evaluate", json=payload, timeout=60)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        return {"error": "Cannot connect to the backend server."}
    except Exception as e:
        return {"error": "AI provider temporarily unavailable. Switching to backup intelligence mode."}

def api_interview_report(target_role, difficulty, transcript, overall_readiness) -> dict | None:
    try:
        payload = {
            "target_role": target_role,
            "difficulty": difficulty,
            "transcript": transcript,
            "overall_readiness": overall_readiness
        }
        r = requests.post(f"{API_BASE}/interview/report", json=payload, timeout=180)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        return {"error": "Cannot connect to the backend server."}
    except Exception as e:
        return {"error": "AI provider temporarily unavailable. Switching to backup intelligence mode."}

def api_generate_executive_report(candidate_name, target_role, analysis_data, studio_data, interview_data) -> dict | None:
    try:
        payload = {
            "candidate_name": candidate_name,
            "target_role": target_role,
            "analysis_data": analysis_data or {},
            "studio_data": studio_data or {},
            "interview_data": interview_data or {}
        }
        r = requests.post(f"{API_BASE}/report/generate", json=payload, timeout=180)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        return {"error": "Cannot connect to the backend server. Please ensure it is running."}
    except Exception as e:
        return {"error": "AI provider temporarily unavailable. Switching to backup intelligence mode."}

def api_download_executive_report(report_data: dict) -> bytes | None:
    try:
        r = requests.post(f"{API_BASE}/report/download", json=report_data, timeout=60)
        r.raise_for_status()
        return r.content
    except Exception as e:
        import traceback
        traceback.print_exc()
        return None


def api_download_pdf(analysis_id) -> bytes | None:
    try:
        r = requests.get(f"{API_BASE}/analysis/{analysis_id}/download", timeout=60)
        r.raise_for_status()
        return r.content
    except Exception:
        return None


# ─────────────────────────────────────────────
# Chart & Style Generators
# ─────────────────────────────────────────────
def create_score_gauge(score: float) -> go.Figure:
    if score >= 80:   bar_color = "#4ade80"
    elif score >= 60: bar_color = "#60a5fa"
    elif score >= 40: bar_color = "#fbbf24"
    else:             bar_color = "#f87171"

    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        number={"suffix": "%", "font": {"size": 48, "color": bar_color, "family": "Inter", "weight": 800}},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 0, "tickcolor": "rgba(0,0,0,0)",
                     "tickfont": {"color": "#475569", "size": 10}},
            "bar": {"color": bar_color, "thickness": 0.35},
            "bgcolor": "rgba(255,255,255,0.03)",
            "borderwidth": 0,
            "steps": [
                {"range": [0, 40], "color": "rgba(248,113,113,0.03)"},
                {"range": [40, 60], "color": "rgba(251,191,36,0.03)"},
                {"range": [60, 80], "color": "rgba(96,165,250,0.03)"},
                {"range": [80, 100], "color": "rgba(74,222,128,0.03)"},
            ],
            "threshold": {"line": {"color": bar_color, "width": 3}, "thickness": 0.75, "value": score},
        },
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        height=200, margin=dict(t=10, b=0, l=30, r=30), font={"family": "Inter"},
    )
    return fig


def get_score_info(score):
    if score >= 80:   return "Senior Readiness", "#4ade80", "rgba(34,197,94,0.1)"
    elif score >= 60: return "Intermediate Match", "#60a5fa", "rgba(59,130,246,0.1)"
    elif score >= 30: return "Beginner Readiness", "#fbbf24", "rgba(251,191,36,0.1)"
    else:             return "Needs Upskilling", "#f87171", "rgba(248,113,113,0.1)"


def get_cat_class(cat: str) -> str:
    return {
        "AI / ML": "cat-ai", "DevOps": "cat-devops", "Cloud": "cat-cloud",
        "Data": "cat-data", "Web Dev": "cat-web", "Security": "cat-security",
        "Mobile": "cat-mobile", "QA / Testing": "cat-qa",
    }.get(cat, "cat-eng")


def get_video_gradient(diff: str) -> str:
    if diff == "beginner":     return "linear-gradient(135deg, rgba(34,197,94,0.15), rgba(34,197,94,0.05))"
    elif diff == "intermediate": return "linear-gradient(135deg, rgba(59,130,246,0.15), rgba(59,130,246,0.05))"
    else:                        return "linear-gradient(135deg, rgba(239,68,68,0.15), rgba(239,68,68,0.05))"


# ─────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='text-align:center; padding: 1rem 0;'>
        <div style='font-size: 2.2rem; margin-bottom: 0.25rem;
                    filter: drop-shadow(0 0 15px rgba(139,92,246,0.6));'>🎯</div>
        <div style='font-size: 1.3rem; font-weight: 900; letter-spacing: -0.5px;
                    background: linear-gradient(135deg, #a78bfa, #7c3aed, #c084fc);
                    -webkit-background-clip: text; -webkit-text-fill-color: transparent;'>
            CareerFit AI
        </div>
    </div>
    """, unsafe_allow_html=True)

    health = api_health()
    api_on = health.get("status") not in ("offline", None)
    db_on = health.get("database") == "healthy"

    cand = st.session_state.get("candidate_name") or "—"
    rid = st.session_state.get("resume_id", "")
    rid_short = rid[:8] + "…" if rid else "—"
    target = st.session_state.get("selected_role") or "—"

    # Unified Profile Card (Native Streamlit)
    st.markdown("---")
    st.markdown("##### 🟢 Active Session")
    st.markdown(f"**Candidate:** {cand}")
    st.markdown(f"**Resume ID:** {rid_short}")
    st.markdown(f"**Target Role:** {target}")
    st.markdown("---")

    # System Status Mini-Pills
    st.markdown(f"""
    <div style='display: flex; gap: 8px; margin-bottom: 1.5rem;'>
        <div style='flex: 1; padding: 0.5rem; background: rgba(255,255,255,0.02); border-radius: 8px; border: 1px solid rgba(255,255,255,0.05); text-align: center;'>
            <div style='font-size: 0.6rem; color: #64748b; text-transform: uppercase; font-weight: 700; margin-bottom: 4px;'>Engine</div>
            <div style='font-size: 0.75rem; font-weight: 800; color: {"#4ade80" if api_on else "#f87171"};'>
                <span class="status-dot {"dot-online" if api_on else "dot-offline"}"></span>{"Online" if api_on else "Offline"}
            </div>
        </div>
        <div style='flex: 1; padding: 0.5rem; background: rgba(255,255,255,0.02); border-radius: 8px; border: 1px solid rgba(255,255,255,0.05); text-align: center;'>
            <div style='font-size: 0.6rem; color: #64748b; text-transform: uppercase; font-weight: 700; margin-bottom: 4px;'>Vector DB</div>
            <div style='font-size: 0.75rem; font-weight: 800; color: {"#4ade80" if db_on else "#f87171"};'>
                <span class="status-dot {"dot-online" if db_on else "dot-offline"}"></span>{"Synced" if db_on else "Down"}
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    all_roles = load_all_roles()
    st.markdown(f"""
    <div style='padding: 0.75rem; background: rgba(139,92,246,0.08); border-radius: 8px; border: 1px solid rgba(139,92,246,0.2); display: flex; align-items: center; justify-content: space-between;'>
        <div style='font-size: 0.7rem; color: #cbd5e1; font-weight: 600;'>Role Catalog</div>
        <div style='font-size: 0.9rem; font-weight: 900; color: var(--accent-purple);'>{len(all_roles)} roles</div>
    </div>
    """, unsafe_allow_html=True)


# ─────────────────────────────────────────────
# Workflow Progress Stepper
# ─────────────────────────────────────────────
st.markdown('<div class="hero-title">CareerFit AI</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-sub">AI-Powered Career Intelligence Platform</div>', unsafe_allow_html=True)

ws = st.session_state["workflow_step"]
s_cls = lambda s: "completed" if ws > s else ("active" if ws == s else "")
c_cls = lambda s: "completed" if ws > s else ""

st.markdown(f"""
<div class="workflow-container">
    <div class="workflow-step {s_cls(1)}"><span class="workflow-badge">1</span>Upload Resume</div>
    <div class="workflow-connector {c_cls(1)}"></div>
    <div class="workflow-step {s_cls(2)}"><span class="workflow-badge">2</span>Explore Careers</div>
    <div class="workflow-connector {c_cls(2)}"></div>
    <div class="workflow-step {s_cls(3)}"><span class="workflow-badge">3</span>AI Analysis</div>
    <div class="workflow-connector {c_cls(3)}"></div>
    <div class="workflow-step {s_cls(4)}"><span class="workflow-badge">4</span>Results</div>
</div>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════
# STEP 1: Landing + Upload
# ══════════════════════════════════════════════
if st.session_state["workflow_step"] == 1:
    # Hero tagline
    st.markdown("""
    <div class="hero-tagline">
        Upload your resume and discover your ideal career path. Our AI analyzes your skills,
        identifies gaps, and creates a personalized learning roadmap.
    </div>
    """, unsafe_allow_html=True)

    # Stat counters
    n_roles = len(all_roles)
    n_skills = len(set(s for r in all_roles for s in r["skills"]))
    st.markdown(f"""
    <div class="stat-row">
        <div class="stat-item">
            <div class="stat-number">{n_roles}+</div>
            <div class="stat-label">Career Roles</div>
        </div>
        <div class="stat-item">
            <div class="stat-number">{n_skills}+</div>
            <div class="stat-label">Unique Skills</div>
        </div>
        <div class="stat-item">
            <div class="stat-number">AI</div>
            <div class="stat-label">Powered Analysis</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Feature cards
    st.markdown("""
    <div class="feature-grid">
        <div class="feature-card">
            <div class="feature-icon">🎯</div>
            <div class="feature-title">Smart Role Matching</div>
            <div class="feature-desc">Semantic similarity matching against 200+ roles using ChromaDB vector search</div>
        </div>
        <div class="feature-card">
            <div class="feature-icon">🗺️</div>
            <div class="feature-title">Learning Roadmaps</div>
            <div class="feature-desc">AI-generated week-by-week learning plans with topological skill ordering</div>
        </div>
        <div class="feature-card">
            <div class="feature-icon">📚</div>
            <div class="feature-title">Curated Resources</div>
            <div class="feature-desc">YouTube tutorials matched per skill at beginner, intermediate, and advanced levels</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Upload form
    st.markdown("""
    <div style="text-align: center; margin-bottom: 0.5rem;">
        <span style="font-size: 1.2rem; font-weight: 800; color: #e2e8f0;">Get Started</span>
        <span style="color: #64748b; font-size: 0.85rem; margin-left: 8px;">Upload your resume to begin</span>
    </div>
    """, unsafe_allow_html=True)

    with st.form("resume_uploader_form"):
        col_l, col_r = st.columns([1, 1], gap="large")
        with col_l:
            full_name = st.text_input("👤 Full Name", placeholder="Jane Doe")
            email = st.text_input("📧 Email Address", placeholder="jane@example.com")
            phone = st.text_input("📞 Phone (optional)", placeholder="+1-555-123-4567")
        with col_r:
            st.markdown("<div style='margin-bottom: 0.5rem;'></div>", unsafe_allow_html=True)
            uploaded_file = st.file_uploader(
                "📎 Drop your Resume PDF here", type=["pdf"],
                help="PDF format only. Up to 10MB.",
            )
            if uploaded_file:
                st.markdown(f"""
                <div style='padding: 0.75rem; background: rgba(34,197,94,0.06);
                            border: 1px solid rgba(34,197,94,0.2); border-radius: 10px;
                            color: #4ade80; font-size: 0.85rem;'>
                    ✅ <strong>{uploaded_file.name}</strong> — {uploaded_file.size / 1024:.0f} KB ready
                </div>
                """, unsafe_allow_html=True)

        submit_upload = st.form_submit_button("🚀 Upload & Parse Resume")

        if submit_upload:
            if not full_name.strip() or not email.strip() or not uploaded_file:
                st.error("⚠️ Name, email, and resume PDF are all required.")
            else:
                with st.status("⚙️ Processing your resume...", expanded=True) as status:
                    status.write("📤 Uploading resume...")
                    result = api_upload_resume(uploaded_file, full_name, email, phone)
                    if result:
                        status.write("🧠 Extracting skills & normalizing...")
                        resume = result.get("resume", {})
                        candidate = resume.get("candidate", {})

                        st.session_state["resume_id"] = str(resume.get("id", ""))
                        st.session_state["candidate_id"] = str(candidate.get("id", ""))
                        st.session_state["candidate_name"] = full_name
                        parsed = resume.get("parsed_data") or {}
                        st.session_state["resume_skills"] = parsed.get("skills", [])
                        st.session_state["parsed_data"] = resume.get("parsed_data", {})

                        status.update(label="✅ Resume parsed successfully!", state="complete")
                        st.session_state["workflow_step"] = 1.5
                        st.rerun()

# ══════════════════════════════════════════════
# STEP 1.5: Executive Summary Dashboard
# ══════════════════════════════════════════════
elif st.session_state["workflow_step"] == 1.5:
    parsed = st.session_state.get("parsed_data", {})
    name = st.session_state.get("candidate_name", "Candidate")
    skills = parsed.get("skills", [])
    
    st.markdown(f"""
    <div class="glass-card">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <div>
                <div style="font-size: 1.2rem; font-weight: 800; color: var(--accent-purple); margin-bottom: 4px;">
                    Executive Summary
                </div>
                <div style="color: var(--text-secondary); font-size: 0.88rem;">
                    We've parsed your resume, <strong style="color: var(--accent-blue);">{name}</strong>. Here is a high-level overview.
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    col_l, col_r = st.columns([1, 1])
    
    with col_l:
        st.markdown("#### 🛠️ Extracted Skills")
        if skills:
            chips = ""
            for s in skills[:15]:
                skill_name = s.get("skill", "") if isinstance(s, dict) else s
                chips += f'<span class="skill-chip chip-medium">{skill_name}</span>'
            st.markdown(f"<div class='chip-container'>{chips}</div>", unsafe_allow_html=True)
        else:
            st.info("No technical skills detected.")
            
    with col_r:
        st.markdown("#### 🎯 Smart Role Discovery")
        st.markdown("<div style='font-size: 0.85rem; color: var(--text-muted); margin-bottom: 1rem;'>Based on your skills, we recommend these career paths:</div>", unsafe_allow_html=True)
        
        # Smart Role Discovery logic
        if skills:
            skill_list = [s.get("skill", "") if isinstance(s, dict) else s for s in skills]
            query = " ".join(skill_list[:10])
            recommended = api_search_roles(query, mode="skills", top_k=3)
            
            if recommended:
                for r in recommended:
                    r_name = r.get("role_name", "")
                    sim = int(r.get("similarity_score", 0) * 100)
                    if st.button(f"🚀 {r_name} ({sim}% Match)", use_container_width=True, key=f"rec_{r_name}"):
                        st.session_state["selected_role"] = r_name
                        st.session_state["workflow_step"] = 3
                        st.rerun()
            else:
                st.info("Unable to generate recommendations automatically.")
    
    st.markdown("<hr style='margin: 1.5rem 0; border-color: rgba(255,255,255,0.05);'>", unsafe_allow_html=True)
    st.markdown("#### Or explore the full catalog manually:")
    if st.button("Explore Role Catalog →", type="primary"):
        st.session_state["workflow_step"] = 2
        st.rerun()



# ══════════════════════════════════════════════
# STEP 2: Career Explorer
# ══════════════════════════════════════════════
elif st.session_state["workflow_step"] == 2:
    st.markdown(f"""
    <div class="glass-card">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <div>
                <div style="font-size: 1.2rem; font-weight: 800; color: var(--accent-purple); margin-bottom: 4px;">
                    Career Explorer
                </div>
                <div style="color: var(--text-secondary); font-size: 0.88rem;">
                    Welcome, <strong style="color: var(--accent-blue);">{st.session_state["candidate_name"]}</strong> — Choose your target career path from {len(all_roles)} roles.
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Trending roles
    trending = ["AI Engineer", "Data Scientist", "DevOps Engineer", "Full Stack Developer",
                "Cloud Engineer", "Machine Learning Engineer", "Cyber Security", "Software Engineer"]

    st.markdown("#### 🔥 Trending Career Paths")
    tcols = st.columns(4)
    for i, role_name in enumerate(trending):
        with tcols[i % 4]:
            if st.button(role_name, key=f"trend_{i}", use_container_width=True):
                st.session_state["selected_role"] = role_name
                st.session_state["workflow_step"] = 3
                st.rerun()

    st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)

    # Search + Category filter
    col_search, col_cat = st.columns([2, 1])
    with col_search:
        search_q = st.text_input("🔍 Search roles...", value="", placeholder="Type to filter roles...", key="role_search_input")
    with col_cat:
        categories = ["All"] + sorted(set(r["category"] for r in all_roles))
        selected_cat = st.selectbox("📂 Category", categories, key="cat_select")

    # Filter and Search
    if search_q:
        with st.spinner("Searching roles..."):
            api_results = api_search_roles(search_q, mode="career_goal", top_k=20)
        
        filtered_roles = []
        if api_results:
            for r in api_results:
                name = r.get("role_name", "")
                skills = r.get("skills", "")
                cat = _categorize(name, skills)
                
                if selected_cat != "All" and cat != selected_cat:
                    continue
                    
                filtered_roles.append({
                    "name": name,
                    "skills": [s.strip() for s in skills.split(",") if s.strip()],
                    "skills_str": skills,
                    "certifications": r.get("certifications", ""),
                    "source": r.get("source", ""),
                    "category": cat,
                    "job_description": r.get("job_description", "")
                })
    else:
        filtered_roles = all_roles
        if selected_cat != "All":
            filtered_roles = [r for r in filtered_roles if r["category"] == selected_cat]

    st.markdown(f"<div style='color: var(--text-muted); font-size: 0.82rem; margin-bottom: 0.5rem;'>{len(filtered_roles)} roles found</div>", unsafe_allow_html=True)

    @st.dialog("Role Details", width="large")
    def show_role_details(role_dict):
        st.markdown(f"### {role_dict['name']}")
        st.markdown(f"**Category:** {role_dict['category']}")
        
        col_left, col_right = st.columns([3, 2])
        
        with col_left:
            st.markdown("#### Description")
            st.markdown(role_dict.get("job_description", "No description available."))
            st.markdown("#### Required Skills")
            st.markdown(", ".join(role_dict.get("skills", [])))
            st.markdown("#### Certifications")
            st.markdown(role_dict.get("certifications", "None specified."))
            
        with col_right:
            st.markdown("#### Related Roles")
            skills_query = f"{role_dict['name']}: " + ", ".join(role_dict.get("skills", []))
            related = api_search_roles(skills_query, mode="job_description", top_k=4)
            related_filtered = [r for r in related if r.get("role_name", "").lower() != role_dict['name'].lower()]
            
            if related_filtered:
                for r_item in related_filtered[:3]:
                    r_name = r_item.get("role_name", "")
                    st.markdown(f"""
                    <div style="background: rgba(255, 255, 255, 0.05); padding: 0.75rem; border-radius: 8px; border: 1px solid rgba(255, 255, 255, 0.1); margin-bottom: 0.5rem;">
                        <div style="font-weight: bold; font-size: 0.9rem; color: var(--accent-blue);">{r_name}</div>
                        <div style="font-size: 0.75rem; color: var(--text-muted);">Match Score: {int(r_item.get('similarity_score', 0) * 100)}%</div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.markdown("<span style='color: var(--text-muted); font-size: 0.85rem;'>No related roles found.</span>", unsafe_allow_html=True)
        
        st.markdown("<hr>", unsafe_allow_html=True)
        col1, col2 = st.columns([2, 1])
        with col2:
            if st.button("🎯 Target this Role", key=f"tgt_{role_dict['name']}", use_container_width=True):
                st.session_state["selected_role"] = role_dict["name"]
                st.session_state["workflow_step"] = 2.5
                st.rerun()

    # Display role cards in a grid using Streamlit columns
    PAGE_SIZE = 12
    page_roles = filtered_roles[:PAGE_SIZE]

    cols = st.columns(3)
    for i, role in enumerate(page_roles):
        with cols[i % 3]:
            cat_cls = get_cat_class(role["category"])
            n_skills = len(role["skills"])
            st.markdown(f"""
            <div class="role-card">
                <div class="role-card-name">{role['name']}</div>
                <div class="role-card-meta">
                    <span class="cat-badge {cat_cls}">{role['category']}</span>
                    <span>{n_skills} skills</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Two buttons per card: Details and Select
            bc1, bc2 = st.columns(2)
            with bc1:
                if st.button("ℹ️ Details", key=f"det_{i}_{role['name']}", use_container_width=True):
                    show_role_details(role)
            with bc2:
                if st.button("Select →", key=f"role_{i}_{role['name']}", use_container_width=True):
                    st.session_state["selected_role"] = role["name"]
                    st.session_state["workflow_step"] = 2.5
                    st.rerun()

    if len(filtered_roles) > PAGE_SIZE:
        st.markdown(f"<div style='text-align:center; color: var(--text-muted); font-size: 0.82rem; margin-top: 0.75rem;'>Showing {PAGE_SIZE} of {len(filtered_roles)} roles. Use search to narrow down.</div>", unsafe_allow_html=True)

    # Custom input section
    st.markdown("<hr style='margin: 1.5rem 0; opacity: 0.15;'>", unsafe_allow_html=True)
    st.markdown("#### ✍️ Or paste a custom Job Description")
    custom_input = st.text_area(
        "Paste a job description or type a custom role name:",
        placeholder="e.g., Senior MLOps Engineer or paste a full JD from LinkedIn...",
        height=90, label_visibility="collapsed"
    )

    st.markdown("<div style='margin-top: 1rem;'></div>", unsafe_allow_html=True)
    c_back, c_custom = st.columns([1, 1])
    with c_back:
        if st.button("⬅️ Back", key="step2_back"):
            st.session_state["workflow_step"] = 1
            st.rerun()
    with c_custom:
        if st.button("Continue with Custom →", key="step2_custom"):
            if custom_input.strip():
                st.session_state["selected_role"] = custom_input.strip()
                st.session_state["workflow_step"] = 2.5
                st.rerun()
            else:
                st.error("Please enter a custom role or select one from above.")


# ══════════════════════════════════════════════
# STEP 2.5: Goal Resolution
# ══════════════════════════════════════════════
elif st.session_state["workflow_step"] == 2.5:
    target_goal = st.session_state["selected_role"]
    
    with st.spinner(f"Resolving career goal: {target_goal}..."):
        resolution = api_resolve_role(target_goal)
        
    if resolution.get("resolved", False):
        # Exact match, auto-proceed
        st.session_state["workflow_step"] = 3
        st.rerun()
    else:
        st.markdown(f"""
        <div class="glass-card">
            <div style="font-size: 1.2rem; font-weight: 800; color: var(--accent-purple); margin-bottom: 4px;">
                Goal Resolution
            </div>
            <div style="color: var(--text-secondary); font-size: 0.88rem;">
                We didn't find an exact match for <strong>"{target_goal}"</strong>. Let's map it to our standardized roles.
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)
        
        closest = resolution.get("closest_roles", [])
        if closest:
            top_match = closest[0]
            role_name = top_match.get("role_name", "")
            skills = top_match.get("skills", "")
            sim = top_match.get("similarity_score", 0.0)
            
            st.markdown(f"""
            <div class="glow-card">
                <div style="font-size: 1.1rem; font-weight: 800; margin-bottom: 1rem;">
                    Recommended Mapping: <span style="color: var(--accent-blue);">{role_name}</span>
                </div>
                <div style="font-size: 0.85rem; color: var(--text-muted); margin-bottom: 0.5rem;">
                    <strong>Reason:</strong> High semantic similarity to your input.
                </div>
                <div style="font-size: 0.85rem; color: var(--text-muted);">
                    <strong>Shared Skills:</strong> {skills}
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)
            c1, c2 = st.columns(2)
            with c1:
                if st.button(f"✅ Accept: {role_name}", use_container_width=True):
                    st.session_state["selected_role"] = role_name
                    st.session_state["workflow_step"] = 3
                    st.rerun()
            with c2:
                if st.button(f"➡️ Keep Custom: {target_goal}", use_container_width=True):
                    st.session_state["workflow_step"] = 3
                    st.rerun()
        else:
            st.warning("Could not find any matching roles in the database. You can proceed with your custom role, but the analysis might be less accurate.")
            if st.button("Proceed Anyway", use_container_width=True):
                st.session_state["workflow_step"] = 3
                st.rerun()


# ══════════════════════════════════════════════
# STEP 3: Run Analysis (Premium Loading)
# ══════════════════════════════════════════════
elif st.session_state["workflow_step"] == 3:
    target_goal = st.session_state["selected_role"]

    st.markdown(f"""
    <div class="glow-card">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 1rem;">
            <div>
                <div style="font-size: 0.7rem; font-weight: 700; text-transform: uppercase;
                            letter-spacing: 1.5px; color: var(--text-muted); margin-bottom: 4px;">Pipeline Configuration</div>
                <div style="font-size: 1.15rem; font-weight: 800; color: var(--text-primary);">
                    Target: <span style="color: var(--accent-blue);">{target_goal}</span>
                </div>
            </div>
            <div style="font-size: 0.78rem; color: var(--text-muted);">
                Resume: <span style="color: var(--accent-yellow);">{st.session_state['resume_id'][:8]}…</span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2, gap="large")
    with col1:
        analysis_mode = st.selectbox(
            "🎯 Analysis Mode",
            ["career_goal", "job_description"],
            format_func=lambda x: "Semantic Career Goal Match" if x == "career_goal" else "Full Job Description Parse"
        )
    with col2:
        roadmap_duration = st.slider("🗺️ Roadmap Duration (Days)", min_value=30, max_value=180, value=90, step=30)

    st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)
    c_back, c_run = st.columns([1, 1])
    with c_back:
        if st.button("⬅️ Back", key="step3_back"):
            st.session_state["workflow_step"] = 2
            st.rerun()
    with c_run:
        if st.button("🧠 Run AI Analysis", key="step3_run"):
            # Pipeline stages
            stages = [
                ("📄", "Parsing Resume & Building Tokens"),
                ("🧬", "Generating Semantic Embeddings"),
                ("🔍", "Role Retrieval & Exact Match Boosting"),
                ("🧩", "Computing Skill Gaps & Matrix"),
                ("🗺️", "Generating Learning Roadmap"),
                ("📚", "Collecting Learning Resources"),
                ("💾", "Saving & Finalizing Results"),
            ]

            # Create pipeline UI container
            stage_container = st.container()
            progress_bar = st.progress(0, text="Initializing pipeline...")

            result_holder = [None]
            current_resume_id = st.session_state.get("resume_id")

            def run_api_thread():
                result_holder[0] = api_run_analysis(
                    current_resume_id, target_goal, analysis_mode, roadmap_duration
                )

            t = threading.Thread(target=run_api_thread)
            t.start()

            # Animate through stages
            with stage_container:
                stage_placeholder = st.empty()

            stage_idx = 0
            while t.is_alive():
                # Build stage display
                html_parts = []
                for i, (icon, label) in enumerate(stages):
                    if i < stage_idx:
                        html_parts.append(f'<div class="pipeline-stage done"><span class="stage-icon">✅</span>{label}</div>')
                    elif i == stage_idx:
                        html_parts.append(f'<div class="pipeline-stage active"><span class="stage-icon">{icon}</span>{label}…</div>')
                    else:
                        html_parts.append(f'<div class="pipeline-stage pending"><span class="stage-icon">○</span>{label}</div>')

                stage_placeholder.markdown(
                    '<div class="glass-card" style="padding: 1rem;">' + "".join(html_parts) + '</div>',
                    unsafe_allow_html=True
                )

                pct = min((stage_idx + 1) / len(stages), 0.95)
                progress_bar.progress(pct, text=f"{stages[min(stage_idx, len(stages)-1)][1]}…")

                if stage_idx < len(stages) - 1:
                    stage_idx += 1
                time.sleep(2.2)

            t.join()

            # Show all done
            done_html = "".join(f'<div class="pipeline-stage done"><span class="stage-icon">✅</span>{label}</div>' for _, label in stages)
            stage_placeholder.markdown(
                '<div class="glass-card" style="padding: 1rem;">' + done_html + '</div>',
                unsafe_allow_html=True
            )
            progress_bar.progress(1.0, text="✅ Pipeline Completed!")
            time.sleep(0.5)
            progress_bar.empty()
            stage_placeholder.empty()

            analysis_result = result_holder[0]
            if analysis_result:
                if "error" in analysis_result:
                    st.error(analysis_result["error"])
                else:
                    st.session_state["last_analysis"] = analysis_result
                    try:
                        # Recommend roles based on the resume skills, not the target goal!
                        # Join resume skills into a single query string for semantic search.
                        resume_skills = st.session_state.get("resume_skills", [])
                        skills_list = [
                            s.get("skill", "") if isinstance(s, dict) else str(s)
                            for s in resume_skills
                        ]
                        query = " ".join(skills_list) if skills_list else target_goal
                        similar_roles = api_search_roles(query, mode=analysis_mode, top_k=15)
                        st.session_state["recommended_roles"] = similar_roles
                    except Exception:
                        st.session_state["recommended_roles"] = []
                    st.session_state["workflow_step"] = 4
                    st.rerun()


# ══════════════════════════════════════════════
# STEP 4: Results Dashboard
# ══════════════════════════════════════════════
elif st.session_state["workflow_step"] == 4:
    analysis = st.session_state["last_analysis"]

    if not analysis:
        st.warning("No analysis data. Please restart.")
        if st.button("🔄 Restart"):
            st.session_state["workflow_step"] = 1
            st.rerun()
    else:
        score = analysis.get("similarity_score") or 0.0
        label, score_color, bg_color = get_score_info(score)
        gaps = analysis.get("skill_gaps") or []
        matched = analysis.get("matched_skills") or []
        roadmap = analysis.get("learning_roadmap") or {}
        weeks = roadmap.get("weeks") or []

        # Action bar
        col_lbl, col_btn = st.columns([2.5, 1])
        with col_lbl:
            title = roadmap.get("title", st.session_state.get("selected_role", "Career Analysis"))
            st.markdown(f"""
            <div class="premium-subtitle">Analysis Results</div>
            <div class="premium-title">{title}</div>
            """, unsafe_allow_html=True)
        with col_btn:
            if st.button("🔄 New Analysis", use_container_width=True):
                st.session_state["workflow_step"] = 1
                st.session_state["last_analysis"] = None
                st.session_state["selected_role"] = ""
                st.rerun()

        # Tabs
        tab_overview, tab_roadmap, tab_roles, tab_resources, tab_studio, tab_interview, tab_report = st.tabs([
            "📊 Overview", "🗺️ Roadmap", "🎯 Roles", "📚 Resources", "✨ Resume Studio", "🎤 Interview Lab", "📄 Career Report"
        ])

        # ── Overview Tab ──
        with tab_overview:
            # Metric cards row
            c_gauge, c_metrics = st.columns([1, 1.5], gap="large")
            with c_gauge:
                st.plotly_chart(create_score_gauge(score), use_container_width=True)
                st.markdown(f"""
                <div style="text-align: center; padding: 0.6rem; border-radius: 10px;
                            background: {bg_color}; border: 1px solid {score_color}33;">
                    <span style="color: {score_color}; font-weight: 800; font-size: 0.95rem;">{label}</span>
                </div>
                """, unsafe_allow_html=True)

            with c_metrics:
                m1, m2 = st.columns(2)
                m1.markdown(f"""<div class="glow-card">
                    <div class="metric-value" style="color: {score_color}; font-size: 2.2rem;">{score:.1f}%</div>
                    <div class="metric-label" style="font-size: 0.85rem;">Match Score</div></div>""", unsafe_allow_html=True)

                readiness = "Senior" if score >= 80 else ("Intermediate" if score >= 60 else ("Beginner" if score >= 30 else "Entry"))
                r_color = "#4ade80" if score >= 80 else ("#60a5fa" if score >= 60 else ("#fbbf24" if score >= 30 else "#f87171"))
                m2.markdown(f"""<div class="glow-card">
                    <div class="metric-value" style="color: {r_color}; font-size: 2.2rem;">{readiness}</div>
                    <div class="metric-label" style="font-size: 0.85rem;">Readiness Level</div></div>""", unsafe_allow_html=True)

                st.markdown("<div style='margin-top: 0.75rem;'></div>", unsafe_allow_html=True)
                m3, m4 = st.columns(2)
                m3.markdown(f"""<div class="glow-card">
                    <div class="metric-value" style="color: #f87171; font-size: 2.2rem;">{len(gaps)}</div>
                    <div class="metric-label" style="font-size: 0.85rem;">Missing Skills</div></div>""", unsafe_allow_html=True)
                m4.markdown(f"""<div class="glow-card">
                    <div class="metric-value" style="color: #c084fc; font-size: 2.2rem;">{len(weeks)}W</div>
                    <div class="metric-label" style="font-size: 0.85rem;">Roadmap Duration</div></div>""", unsafe_allow_html=True)

            # Summary
            summary = roadmap.get("summary", "")
            if summary:
                st.markdown(f"""
                <div class="glass-card" style="margin-top: 1.5rem; border-left: 4px solid var(--accent-purple);">
                    <div class="premium-subtitle" style="margin-bottom: 12px;">Executive Summary</div>
                    <p style="color: var(--text-primary); font-size: 1.05rem; line-height: 1.8; font-weight: 500; margin: 0;">{summary}</p>
                </div>
                """, unsafe_allow_html=True)

            # Gap Analysis section
            st.markdown("<hr style='margin: 1.5rem 0; opacity: 0.1;'>", unsafe_allow_html=True)
            st.markdown("""<div class="premium-subtitle" style="margin-bottom: 1rem; margin-top: 1.5rem;">
                Skill Gap Analysis</div>""", unsafe_allow_html=True)

            if not matched:
                parsed = st.session_state.get("parsed_data", {})
                matched = parsed.get("skills", [])

            col_m, col_g = st.columns(2, gap="large")
            with col_m:
                st.markdown(f"##### ✅ Matched Skills ({len(matched)})")
                if matched:
                    chips = " ".join(f'<span class="skill-chip chip-matched">✓ {s}</span>' for s in matched)
                    st.markdown(f'<div class="chip-container">{chips}</div>', unsafe_allow_html=True)
                else:
                    st.info("No skills matched yet.")

            with col_g:
                st.markdown(f"##### 🔴 Missing Skills ({len(gaps)})")
                if gaps:
                    for gap in gaps:
                        pri = gap.get("priority", "high")
                        chip_cls = {"critical": "chip-critical", "high": "chip-high",
                                    "medium": "chip-medium", "low": "chip-low"}.get(pri, "chip-high")
                        st.markdown(f"""
                        <div class="gap-card">
                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                <strong class="gap-card-title">{gap.get('skill')}</strong>
                                <span class="skill-chip {chip_cls}" style="padding: 2px 8px; font-size: 0.7rem;">{pri.upper()}</span>
                            </div>
                            <div class="gap-card-desc">{gap.get('description', '')}</div>
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    st.success("🎉 Zero skill gaps! You're ready to apply!")

            # PDF download
            st.markdown("<div style='margin-top: 1rem;'></div>", unsafe_allow_html=True)
            pdf_bytes = api_download_pdf(analysis.get("id", ""))
            if pdf_bytes:
                st.download_button(
                    label="⬇️ Download PDF Report",
                    data=pdf_bytes,
                    file_name=f"CareerFit_{st.session_state.get('candidate_name', 'Report').replace(' ', '_')}.pdf",
                    mime="application/pdf"
                )

        # ── Roadmap Tab (Timeline) ──
        with tab_roadmap:
            if not weeks:
                st.info("No roadmap generated.")
            else:
                # Phase indicators
                c1, c2, c3 = st.columns(3, gap="medium")
                n_weeks = len(weeks)
                p1_end = max(1, n_weeks // 3)
                p2_end = max(p1_end + 1, 2 * n_weeks // 3)

                c1.markdown(f"""<div class="metric-card" style="border-color: rgba(167,139,250,0.2);">
                    <div style="color: var(--accent-purple); font-weight: 800; font-size: 0.8rem;">PHASE 1: FOUNDATION</div>
                    <div style="color: var(--text-muted); font-size: 0.72rem; margin-top: 2px;">Weeks 1–{p1_end}</div></div>""", unsafe_allow_html=True)
                c2.markdown(f"""<div class="metric-card" style="border-color: rgba(244,114,182,0.2);">
                    <div style="color: var(--accent-pink); font-weight: 800; font-size: 0.8rem;">PHASE 2: INTERMEDIATE</div>
                    <div style="color: var(--text-muted); font-size: 0.72rem; margin-top: 2px;">Weeks {p1_end+1}–{p2_end}</div></div>""", unsafe_allow_html=True)
                c3.markdown(f"""<div class="metric-card" style="border-color: rgba(74,222,128,0.2);">
                    <div style="color: var(--accent-green); font-weight: 800; font-size: 0.8rem;">PHASE 3: CAPSTONE</div>
                    <div style="color: var(--text-muted); font-size: 0.72rem; margin-top: 2px;">Weeks {p2_end+1}–{n_weeks}</div></div>""", unsafe_allow_html=True)

                # Timeline
                timeline_html = '<div class="timeline">'
                for w_data in weeks:
                    w = w_data.get("week", 1)
                    focus = w_data.get("focus", "")
                    tasks = w_data.get("tasks", [])

                    if w <= p1_end:     phase_cls, p_cls = "phase-1", "p1"
                    elif w <= p2_end:   phase_cls, p_cls = "phase-2", "p2"
                    else:               phase_cls, p_cls = "phase-3", "p3"

                    tasks_html = "".join(f'<div class="tl-task">{t}</div>' for t in tasks)
                    timeline_html += f"""<div class="timeline-node {phase_cls}">
    <div class="tl-week {p_cls}">Week {w}</div>
    <div class="tl-focus">{focus}</div>
    {tasks_html}
</div>"""
                timeline_html += '</div>'
                st.markdown(timeline_html, unsafe_allow_html=True)

        # ── Roles Tab ──
        with tab_roles:
            st.markdown("#### Recommended Roles Based on Your Resume")
            st.markdown("<p style='font-size: 0.85rem; color: var(--text-secondary);'>These roles match your current skills, independent of your desired career goal.</p>", unsafe_allow_html=True)
            
            roles_list = st.session_state.get("recommended_roles", [])
            if not roles_list:
                st.info("No role recommendations found.")
            else:
                for idx, r in enumerate(roles_list):
                    role_name = r.get("role_name", "")
                    sim_score = r.get("similarity_score", 0.0)
                    skills_str = r.get("skills", "")
                    skill_chips = [s.strip() for s in skills_str.split(",") if s.strip()]
                    source = r.get("source", "KB")

                    rank_cls = {0: "rank-1", 1: "rank-2", 2: "rank-3"}.get(idx, "rank-n")
                    score_pct = min(sim_score * 100, 100) if sim_score <= 1 else min(sim_score, 100)

                    chips_html = " ".join(f'<span class="skill-chip chip-generic" style="font-size:0.68rem; padding: 3px 10px;">{s}</span>' for s in skill_chips[:8])
                    more = f'<span style="color: var(--text-muted); font-size: 0.72rem;"> +{len(skill_chips)-8} more</span>' if len(skill_chips) > 8 else ""

                    st.markdown(f"""
                    <div class="glow-card" style="margin-bottom: 0.75rem; padding: 1.15rem;">
                        <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 8px;">
                            <span class="rank-badge {rank_cls}">#{idx+1}</span>
                            <div style="flex: 1;">
                                <div style="font-size: 1.05rem; font-weight: 800; color: var(--text-primary);">{role_name}</div>
                                <div style="font-size: 0.72rem; color: var(--text-muted);">Source: {source} · {len(skill_chips)} skills</div>
                            </div>
                            <div style="text-align: right;">
                                <div style="font-size: 1.1rem; font-weight: 900; color: var(--accent-purple);">{sim_score:.3f}</div>
                                <div style="font-size: 0.65rem; color: var(--text-muted);">Similarity</div>
                            </div>
                        </div>
                        <div class="score-bar-container">
                            <div class="score-bar-fill" style="width: {score_pct}%;"></div>
                        </div>
                        <div style="margin-top: 10px;">
                            <div class="chip-container">{chips_html}{more}</div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

        # ── Resources Tab ──
        with tab_resources:
            if not gaps:
                st.success("You have all required skills! No learning resources needed.")
            else:
                for gap in gaps:
                    skill_name = gap.get("skill", "")
                    resources = gap.get("resources") or {}

                    st.markdown(f"""
                    <div style="font-size: 1rem; font-weight: 800; color: var(--text-primary);
                                margin: 1.25rem 0 0.75rem; display: flex; align-items: center; gap: 8px;">
                        <span style="font-size: 0.65rem; padding: 3px 8px; border-radius: 4px;
                                     background: rgba(139,92,246,0.1); color: var(--accent-purple);
                                     font-weight: 700; text-transform: uppercase;">Skill</span>
                        {skill_name}
                    </div>
                    """, unsafe_allow_html=True)

                    col_b, col_i, col_a = st.columns(3, gap="medium")
                    levels = [("beginner", col_b), ("intermediate", col_i), ("advanced", col_a)]

                    for diff, col in levels:
                        with col:
                            res_info = resources.get(diff)
                            gradient = get_video_gradient(diff)
                            diff_cls = f"diff-{diff}"

                            if not res_info or not isinstance(res_info, dict):
                                st.markdown(f"""
                                <div class="video-card">
                                    <div class="video-thumb" style="background: {gradient};">
                                        <div class="play-btn">—</div>
                                    </div>
                                    <div class="video-body">
                                        <span class="diff-badge {diff_cls}">{diff}</span>
                                        <div class="video-title" style="margin-top: 6px;">No resource available</div>
                                    </div>
                                </div>
                                """, unsafe_allow_html=True)
                            else:
                                title = res_info.get("title", f"Learn {skill_name}")
                                url = res_info.get("url", "#")
                                channel = res_info.get("channel", "YouTube")

                                st.markdown(f"""
                                <div class="video-card">
                                    <div class="video-thumb" style="background: {gradient};">
                                        <div class="play-btn">▶</div>
                                    </div>
                                    <div class="video-body">
                                        <span class="diff-badge {diff_cls}">{diff}</span>
                                        <div class="video-title" style="margin-top: 6px;">{title}</div>
                                        <div class="video-channel">
                                            <span class="channel-dot"></span>{channel}
                                        </div>
                                        <a href="{url}" target="_blank" class="video-cta">▶ Watch Tutorial →</a>
                                    </div>
                                </div>
                                """, unsafe_allow_html=True)

                    st.markdown("<hr style='margin: 0.5rem 0; opacity: 0.08;'>", unsafe_allow_html=True)

        # ── Resume Studio Tab ──
        with tab_studio:
            st.markdown("### Resume Studio & ATS Optimization")
            st.markdown("Get personalized, role-aware feedback to optimize your resume and beat the ATS.")
            
            target_role = st.session_state.get("selected_role") or "Unknown Role"
            if not target_role or target_role == "Career Analysis":
                st.warning("Please set a specific Target Career Goal to unlock personalized Resume Studio insights.")
            else:
                resume_id = st.session_state.get("resume_id")
                
                if st.button("🚀 Generate Studio Analysis", key="btn_run_studio"):
                    with st.spinner(f"Analyzing your resume for {target_role}..."):
                        result = api_run_studio_analysis(resume_id, target_role)
                        if result and "error" not in result:
                            st.session_state["studio_result"] = result
                        else:
                            st.error(result.get("error", "An unknown error occurred."))
                
                studio_data = st.session_state.get("studio_result")
                if studio_data:
                    # Readiness Score & Overall ATS
                    readiness = studio_data.get("resume_readiness", {})
                    ats = studio_data.get("ats_score_card", {})
                    r_score = readiness.get('overall_score', 0)
                    a_score = ats.get('overall_score', 0)
                    
                    col1, col2 = st.columns(2, gap="large")
                    with col1:
                        st.markdown(f"""
                        <div class="glow-card" style="padding: 1.5rem; text-align: center; margin-bottom: 1rem;">
                            <div style="font-size: 0.85rem; font-weight: 700; color: var(--text-muted); text-transform: uppercase; letter-spacing: 1px;">Overall Readiness</div>
                            <div style="font-size: 3rem; font-weight: 900; color: var(--accent-purple); line-height: 1.2;">{r_score}<span style="font-size: 1.5rem; color: var(--text-muted);">/100</span></div>
                        </div>
                        """, unsafe_allow_html=True)
                        if readiness.get("explainability_block"):
                            st.info(f"💡 **Readiness Insight:** {readiness.get('explainability_block')}")
                    with col2:
                        st.markdown(f"""
                        <div class="glow-card" style="padding: 1.5rem; text-align: center; margin-bottom: 1rem;">
                            <div style="font-size: 0.85rem; font-weight: 700; color: var(--text-muted); text-transform: uppercase; letter-spacing: 1px;">Overall ATS Score</div>
                            <div style="font-size: 3rem; font-weight: 900; color: var(--accent-blue); line-height: 1.2;">{a_score}<span style="font-size: 1.5rem; color: var(--text-muted);">/100</span></div>
                        </div>
                        """, unsafe_allow_html=True)
                        if ats.get("explainability_block"):
                            st.info(f"💡 **ATS Insight:** {ats.get('explainability_block')}")
                    
                    st.divider()
                    
                    # ATS Breakdown
                    st.markdown("#### 📈 ATS Breakdown")
                    ats_cols = st.columns(5)
                    keys = [("Summary", "summary"), ("Skills", "skills"), ("Projects", "projects"), ("Experience", "experience"), ("Education", "education")]
                    for i, (label, key) in enumerate(keys):
                        sec_score = ats.get(key, {}).get("score", 0)
                        score_color = "#4ade80" if sec_score >= 80 else "#fbbf24" if sec_score >= 50 else "#f87171"
                        with ats_cols[i]:
                            st.markdown(f"""
                            <div class="metric-card" style="padding: 1rem; border-color: {score_color}33;">
                                <div class="metric-value" style="font-size: 1.5rem; color: {score_color};">{sec_score}%</div>
                                <div class="metric-label" style="font-size: 0.65rem;">{label}</div>
                                <div class="score-bar-container" style="margin-top: 8px;">
                                    <div class="score-bar-fill" style="width: {sec_score}%; background: {score_color};"></div>
                                </div>
                            </div>
                            """, unsafe_allow_html=True)
                            
                    st.divider()
                    
                    # Role Audit (Strengths / Weaknesses)
                    audit = studio_data.get("role_audit", {})
                    col_str, col_weak = st.columns(2)
                    with col_str:
                        st.markdown("#### 🌟 Strengths")
                        for s in audit.get("strengths", []):
                            st.markdown(f"- ✅ {s}")
                    with col_weak:
                        st.markdown("#### ⚠️ Weaknesses")
                        for w in audit.get("weaknesses", []):
                            st.markdown(f"- ❌ {w}")
                            
                    st.divider()
                    
                    # Keyword Gaps
                    st.markdown("#### 🔑 Missing Keywords")
                    gaps = studio_data.get("keyword_gaps", [])
                    if gaps:
                        gap_cols = st.columns(3)
                        for i, g in enumerate(gaps):
                            imp = g.get("importance", "Medium")
                            time_est = g.get("estimated_learning_time", "Unknown")
                            why = g.get("why_it_matters", "")
                            
                            color_map = {"High": "#f87171", "Medium": "#fbbf24", "Low": "#60a5fa"}
                            color = color_map.get(imp, "gray")
                            
                            with gap_cols[i % 3]:
                                st.markdown(f"""
                                <div class="glow-card" style="margin-bottom: 0.75rem; padding: 1rem;">
                                    <div style="font-weight: 800; color: var(--text-primary); font-size: 1.05rem;">{g.get('keyword')}</div>
                                    <div style="font-size: 0.75rem; color: {color}; margin-bottom: 8px;">Priority: {imp.upper()}</div>
                                    <div style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 8px;">⏱️ Est. Time: {time_est}</div>
                                    <div style="font-size: 0.8rem; color: var(--text-secondary);">{why}</div>
                                </div>
                                """, unsafe_allow_html=True)
                    else:
                        st.success("No missing keywords detected!")
                    
                    st.divider()
                    
                    # Section Evaluations (Status Cards)
                    st.markdown("#### 📝 Section Evaluations")
                    evals = studio_data.get("section_evaluations", [])
                    eval_cols = st.columns(len(evals) if evals else 1)
                    for i, sec in enumerate(evals):
                        status = sec.get("status", "")
                        bg_color = "rgba(34,197,94,0.1)" if "Excellent" in status else "rgba(248,113,113,0.1)" if "Needs Improvement" in status else "rgba(59,130,246,0.1)"
                        border_color = "#4ade80" if "Excellent" in status else "#f87171" if "Needs Improvement" in status else "#60a5fa"
                        
                        with eval_cols[i]:
                            st.markdown(f"""
                            <div style="background: {bg_color}; border: 1px solid {border_color}; border-radius: 8px; padding: 1rem; height: 100%;">
                                <div style="font-weight: 800; font-size: 0.95rem; margin-bottom: 4px;">{sec.get('section_name')}</div>
                                <div style="font-weight: 700; font-size: 0.75rem; color: {border_color}; margin-bottom: 8px;">STATUS: {status.upper()}</div>
                                <div style="font-size: 0.8rem; color: var(--text-secondary);">{sec.get('explanation')}</div>
                            </div>
                            """, unsafe_allow_html=True)
                    
                    st.divider()
                    
                    # Bullet Enhancements
                    st.markdown("#### ✨ Bullet Enhancements")
                    for idx, bullet in enumerate(studio_data.get("bullet_enhancements", [])):
                        st.markdown(f"**Example {idx+1}:**")
                        st.error(f"❌ Before: {bullet.get('before')}")
                        st.success(f"✅ After: {bullet.get('after')}")
                    
                    st.divider()
                    
                    # Project & Cert Recommendations
                    col_proj, col_cert = st.columns(2)
                    with col_proj:
                        st.markdown("#### 🛠️ Recommended Projects")
                        for p in studio_data.get("project_recommendations", []):
                            st.markdown(f"**{p.get('name')}** ({p.get('difficulty')})")
                            st.caption(p.get('why_it_matters'))
                    with col_cert:
                        st.markdown("#### 📜 Recommended Certifications")
                        for c in studio_data.get("certification_recommendations", []):
                            st.markdown(f"**{c.get('name')}** ({c.get('provider')}) - {c.get('difficulty')}")
                            st.caption(c.get('reason'))

        # ── Interview Lab Tab ──
        with tab_interview:
            st.markdown("### 🎤 Interview Lab")
            st.markdown("Practice role-specific interview questions powered by AI, tailored to your resume gaps.")
            
            target_role = st.session_state.get("selected_role") or "Unknown Role"
            resume_id = st.session_state.get("resume_id")
            
            if not target_role or target_role == "Career Analysis":
                st.warning("Please set a specific Target Career Goal to unlock the Interview Lab.")
            else:
                col_diff, col_mode = st.columns(2)
                with col_diff:
                    interview_diff = st.selectbox("Difficulty", ["Beginner", "Intermediate", "Advanced"], index=1)
                with col_mode:
                    interview_mode = st.radio("Mode", ["Practice", "Assessment"], horizontal=True)
                
                # Setup phase
                if st.button("🚀 Start Interview", key="btn_start_interview"):
                    with st.spinner("Preparing your personalized interview..."):
                        # pass gap analysis and studio analysis if available
                        gap_analysis = st.session_state.get("last_analysis", {}).get("skill_gaps", [])
                        studio_analysis = st.session_state.get("studio_result")
                        
                        setup = api_interview_setup(
                            resume_id, target_role, interview_diff, 
                            num_questions=5, 
                            gap_analysis={"gaps": gap_analysis}, 
                            studio_analysis=studio_analysis
                        )
                        if setup and "error" not in setup:
                            st.session_state["interview_active"] = True
                            st.session_state["interview_questions"] = setup.get("questions", [])
                            st.session_state["interview_readiness"] = setup.get("readiness_score", 0)
                            st.session_state["interview_current_q"] = 0
                            st.session_state["interview_transcript"] = []
                            st.session_state["interview_report"] = None
                            st.rerun()
                        else:
                            st.error(setup.get("error", "Failed to setup interview."))
                
                # Active Interview UI
                if st.session_state.get("interview_active"):
                    st.divider()
                    questions = st.session_state.get("interview_questions", [])
                    idx = st.session_state.get("interview_current_q", 0)
                    
                    st.markdown(f"**Readiness Score for {target_role}: {st.session_state.get('interview_readiness', 0)}/100**")
                    st.progress(st.session_state.get("interview_readiness", 0) / 100.0)
                    
                    if idx < len(questions):
                        q = questions[idx]
                        progress_pct = int(((idx) / len(questions)) * 100)
                        
                        st.markdown(f"""
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
                            <div style="font-size: 0.85rem; font-weight: 700; color: var(--text-muted); text-transform: uppercase;">Question {idx+1} of {len(questions)}</div>
                            <div style="font-size: 0.85rem; font-weight: 700; color: var(--accent-blue);">{progress_pct}% Completed</div>
                        </div>
                        <div class="score-bar-container" style="margin-bottom: 1.5rem;">
                            <div class="score-bar-fill" style="width: {progress_pct}%; background: linear-gradient(90deg, var(--accent-purple), var(--accent-blue));"></div>
                        </div>
                        
                        <div class="glow-card" style="margin-bottom: 1.5rem; border-left: 4px solid var(--accent-purple);">
                            <div style="display: flex; gap: 8px; margin-bottom: 10px;">
                                <span class="cat-badge cat-ai">{q.get('focus_area', 'Technical')}</span>
                                <span class="skill-chip chip-high" style="font-size: 0.6rem; padding: 2px 8px;">{interview_diff.upper()}</span>
                            </div>
                            <div style="font-size: 1.15rem; font-weight: 800; color: var(--text-primary); line-height: 1.5;">
                                {q.get('question_text')}
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        answer = st.text_area("Your Answer:", key=f"ans_{idx}", height=150)
                        
                        if st.button("Submit Answer", key=f"btn_submit_{idx}"):
                            if not answer.strip():
                                st.warning("Please provide an answer.")
                            else:
                                with st.spinner("Recording answer..." if interview_mode == "Assessment" else "Evaluating..."):
                                    eval_res = api_interview_evaluate(
                                        q.get('question_text'), 
                                        answer, 
                                        q.get('expected_concepts', []), 
                                        interview_diff
                                    )
                                    
                                    # Store in transcript
                                    st.session_state["interview_transcript"].append({
                                        "question": q.get('question_text'),
                                        "answer": answer,
                                        "evaluation": eval_res
                                    })
                                    
                                    # Follow-up questions have been disabled to keep the total question count fixed.
                                    
                                    st.session_state[f"eval_{idx}"] = eval_res
                                    st.rerun()
                        
                        # Show evaluation if available
                        eval_data = st.session_state.get(f"eval_{idx}")
                        if eval_data:
                            if interview_mode == "Practice":
                                st.success(f"**Score:** {eval_data.get('overall_score')}/100")
                                st.markdown(f"**Feedback:** {eval_data.get('feedback')}")
                                st.markdown(f"**Suggested Answer:** {q.get('suggested_answer')}")
                                
                                c1, c2, c3, c4 = st.columns(4)
                                metrics_data = [
                                    ("Technical", eval_data.get('technical_accuracy', 0)),
                                    ("Communication", eval_data.get('communication', 0)),
                                    ("Completeness", eval_data.get('completeness', 0)),
                                    ("Problem Solving", eval_data.get('problem_solving', 0))
                                ]
                                for i, col in enumerate([c1, c2, c3, c4]):
                                    lbl, val = metrics_data[i]
                                    m_color = "#4ade80" if val >= 8 else "#fbbf24" if val >= 5 else "#f87171"
                                    with col:
                                        st.markdown(f"""
                                        <div class="metric-card" style="padding: 1rem; border-color: {m_color}33;">
                                            <div class="metric-value" style="font-size: 1.8rem; color: {m_color};">{val}<span style="font-size: 1rem; color: var(--text-muted);">/10</span></div>
                                            <div class="metric-label" style="font-size: 0.65rem;">{lbl}</div>
                                        </div>
                                        """, unsafe_allow_html=True)
                                
                                follow_up = eval_data.get("follow_up_question")
                                if follow_up and follow_up.lower() != "none" and follow_up.lower() != "null":
                                    st.warning("⚠️ **Adaptive Follow-up Triggered:** Your answer missed some details. A follow-up question has been added.")
                            else:
                                st.success("✅ Answer securely recorded. Proceed to the next question.")

                            if st.button("Next Question ➡", key=f"btn_next_{idx}"):
                                st.session_state["interview_current_q"] += 1
                                st.rerun()
                                
                    else:
                        st.markdown("#### 🎉 Interview Complete!")
                        if st.button("Generate Final Report"):
                            with st.spinner("Analyzing transcript..."):
                                report = api_interview_report(
                                    target_role, 
                                    interview_diff, 
                                    st.session_state["interview_transcript"], 
                                    st.session_state["interview_readiness"]
                                )
                                st.session_state["interview_report"] = report
                                st.session_state["interview_active"] = False
                                st.rerun()
                
                # Show Report
                report = st.session_state.get("interview_report")
                if report and not st.session_state.get("interview_active"):
                    st.divider()
                    st.markdown("### 📋 Interview Report")
                    
                    c1, c2, c3 = st.columns(3)
                    c1.metric("Final Readiness Score", f"{report.get('final_readiness_score')}/100")
                    c2.metric("Average Answer Score", f"{report.get('average_score')}/100")
                    c3.metric("Questions Answered", report.get('total_questions'))
                    
                    col_str, col_weak = st.columns(2)
                    with col_str:
                        st.markdown("#### 🌟 Strong Areas")
                        for s in report.get("strong_areas", []):
                            st.markdown(f"- {s}")
                    with col_weak:
                        st.markdown("#### ⚠️ Areas To Improve")
                        for w in report.get("weak_areas", []):
                            st.markdown(f"- {w}")
                            
                    st.info(f"**Recommended Learning Focus:** {report.get('recommended_learning_focus')}")

        # ── Career Report Tab ──
        with tab_report:
            st.markdown("### 📄 Executive Career Report")
            st.markdown("Generate a comprehensive, downloadable PDF summarizing your career transition strategy.")
            
            # Button to generate report
            if st.button("Generate Executive Report", key="btn_gen_exec_report"):
                with st.spinner("Synthesizing your 30/60/90 day action plan..."):
                    candidate_name = st.session_state.get("candidate_name", "Candidate")
                    target_role = st.session_state.get("selected_role", "Target Role")
                    analysis_data = st.session_state.get("last_analysis", {})
                    studio_data = st.session_state.get("studio_result", {})
                    interview_data = st.session_state.get("interview_report", {})
                    
                    report_data = api_generate_executive_report(
                        candidate_name=candidate_name,
                        target_role=target_role,
                        analysis_data=analysis_data,
                        studio_data=studio_data,
                        interview_data=interview_data
                    )
                    
                    if report_data and "error" not in report_data:
                        st.session_state["exec_report_data"] = report_data
                    else:
                        st.error(report_data.get("error", "Failed to generate report."))
            
            # Display Report Preview and Download Button
            exec_report = st.session_state.get("exec_report_data")
            if exec_report:
                st.success("✅ Report Generated Successfully!")
                
                # Download Button
                pdf_bytes = api_download_executive_report(exec_report)
                if pdf_bytes:
                    st.download_button(
                        label="⬇️ Download PDF Report",
                        data=pdf_bytes,
                        file_name=f"CareerFit_Report_{exec_report.get('candidate_name', 'Candidate').replace(' ', '_')}.pdf",
                        mime="application/pdf",
                        type="primary"
                    )
                else:
                    st.error("Failed to compile PDF.")
                
                st.divider()
                st.markdown("#### 📈 Career Trajectory Analysis")
                
                # Heuristic Career Transition Detection
                parsed = st.session_state.get("parsed_data", {})
                exp = parsed.get("experience", [])
                latest_title = exp[0].get("title", "Unknown Role") if exp and isinstance(exp[0], dict) else "Unknown Role"
                target = exec_report.get("target_role", "Target Role")
                
                latest_lower = latest_title.lower()
                target_lower = target.lower()
                
                is_transition = False
                if latest_lower and target_lower and latest_lower != "unknown role":
                    # Simple heuristic: if key words are vastly different, it's a transition
                    latest_words = set(latest_lower.split())
                    target_words = set(target_lower.split())
                    common = latest_words.intersection(target_words)
                    if len(common) == 0:
                        is_transition = True
                
                c_traj1, c_traj2 = st.columns(2)
                with c_traj1:
                    st.markdown("**Current Path:**")
                    st.info(f"🔄 **From:** {latest_title} \n\n🎯 **To:** {target}")
                with c_traj2:
                    st.markdown("**Transition Type:**")
                    if is_transition:
                        st.warning("🚀 **Career Pivot Detected** - You are changing domains or specializations.")
                    else:
                        st.success("📈 **Career Progression** - You are advancing in your current domain.")
                
                # Career Progress Visualization
                readiness_score = exec_report.get("final_readiness_score", exec_report.get("current_readiness_score", 0))
                st.markdown(f"""
                <div class="glow-card" style="margin-top: 1.5rem; margin-bottom: 2rem;">
                    <div style="font-size: 0.9rem; font-weight: 700; color: var(--text-muted); text-transform: uppercase;">Overall Match & Readiness</div>
                    <div style="font-size: 2.5rem; font-weight: 900; color: var(--accent-green); line-height: 1.2;">{readiness_score}<span style="font-size: 1.2rem; color: var(--text-muted);">/100</span></div>
                    <div class="score-bar-container" style="margin-top: 8px;">
                        <div class="score-bar-fill" style="width: {readiness_score}%; background: linear-gradient(90deg, var(--accent-green), var(--accent-blue));"></div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                st.divider()
                st.markdown("#### 📅 Preview: Personalized Action Plan")
                plan = exec_report.get("action_plan", {})
                
                col1, col2, col3 = st.columns(3)
                for i, (col, key, title, color) in enumerate([
                    (col1, "day_30", "First 30 Days", "var(--accent-purple)"), 
                    (col2, "day_60", "Days 31-60", "var(--accent-blue)"), 
                    (col3, "day_90", "Days 61-90", "var(--accent-green)")
                ]):
                    items = "".join(f"<li style='margin-bottom: 6px; font-size: 0.82rem; color: var(--text-secondary);'>{item}</li>" for item in plan.get(key, []))
                    with col:
                        st.markdown(f"""
                        <div class="glass-card" style="border-top: 4px solid {color}; height: 100%;">
                            <div style="font-size: 1rem; font-weight: 800; color: var(--text-primary); margin-bottom: 12px;">{title}</div>
                            <ul style="padding-left: 1.2rem; margin: 0;">{items}</ul>
                        </div>
                        """, unsafe_allow_html=True)
