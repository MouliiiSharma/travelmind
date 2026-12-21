"""
TravelMind design system.

* Colours / fonts / radius come from .streamlit/config.toml (native light + dark themes).
* This module adds the polish on top: gradients, glass cards, motion, and small
  reusable HTML components (hero, page header, cards, stat tiles, bars...).

Every surface is tinted with `color-mix(in srgb, currentColor ..%, transparent)`,
so it adapts automatically to whichever theme (light / dark) the user picks.
"""
import html

import streamlit as st

# ----------------------------------------------------------------------------
# Group selection helpers (remember the chosen group across pages)
# ----------------------------------------------------------------------------

def active_index(group_ids):
    """Index of the remembered active group inside `group_ids` (0 if none)."""
    gid = st.session_state.get("active_group_id")
    return group_ids.index(gid) if gid in group_ids else 0


def remember_group(group_id):
    st.session_state["active_group_id"] = group_id


# ----------------------------------------------------------------------------
# CSS
# ----------------------------------------------------------------------------

_CSS = """
<style>
:root {
    --tm-accent: #7c5cff;
    --tm-accent-2: #18c0d9;
    --tm-accent-3: #ff7ab6;
    --tm-good: #22c58b;
    --tm-warn: #f5a524;
    --tm-grad: linear-gradient(120deg, #5b3df5 0%, #7c4dff 38%, #18b4d8 78%, #20d3a4 100%);
    --tm-surface: color-mix(in srgb, currentColor 4.5%, transparent);
    --tm-surface-2: color-mix(in srgb, currentColor 8%, transparent);
    --tm-line: color-mix(in srgb, currentColor 13%, transparent);
    --tm-shadow: 0 10px 30px -12px rgba(60, 40, 160, .28);
}

/* ---------- App canvas ---------- */
.stApp {
    background-image:
        radial-gradient(900px 520px at 8% -8%, rgba(124, 92, 255, .16), transparent 62%),
        radial-gradient(760px 480px at 100% 2%, rgba(24, 192, 217, .12), transparent 58%),
        radial-gradient(700px 520px at 50% 115%, rgba(255, 122, 182, .08), transparent 60%);
    background-attachment: fixed;
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stAppDeployButton"], footer { display: none !important; }
.block-container {
    padding-top: 2.2rem !important;
    padding-bottom: 5rem !important;
    max-width: 1240px;
    animation: tm-rise .55s ease both;
}
@keyframes tm-rise { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }
@keyframes tm-float { 0%,100% { transform: translateY(0) rotate(0); } 50% { transform: translateY(-14px) rotate(4deg); } }
@keyframes tm-shift { 0% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } 100% { background-position: 0% 50%; } }
@keyframes tm-pulse { 0%,100% { box-shadow: 0 0 0 0 rgba(34,197,139,.5); } 50% { box-shadow: 0 0 0 7px rgba(34,197,139,0); } }

/* ---------- Typography ---------- */
h1 { letter-spacing: -.025em !important; }
h2, h3 { letter-spacing: -.015em !important; }
h2 { margin-top: .6rem !important; }
[data-testid="stCaptionContainer"] { opacity: .75; }
::selection { background: rgba(124, 92, 255, .35); }

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] { border-right: 1px solid var(--tm-line); }
[data-testid="stSidebarNav"] a, [data-testid="stSidebar"] a[data-testid="stSidebarNavLink"] {
    border-radius: 12px !important;
    transition: background .2s ease, transform .2s ease;
}
[data-testid="stSidebar"] a[data-testid="stSidebarNavLink"]:hover { transform: translateX(3px); }
[data-testid="stSidebar"] a[data-testid="stSidebarNavLink"][aria-current="page"] {
    background: linear-gradient(120deg, rgba(124,92,255,.22), rgba(24,192,217,.16)) !important;
    font-weight: 700;
    box-shadow: inset 0 0 0 1px rgba(124,92,255,.35);
}
.tm-brand { display: flex; align-items: center; gap: .65rem; padding: .3rem .2rem 1rem; }
.tm-brand-logo {
    width: 40px; height: 40px; border-radius: 13px; display: grid; place-items: center;
    background: var(--tm-grad); background-size: 200% 200%; animation: tm-shift 8s ease infinite;
    font-size: 1.3rem; box-shadow: 0 8px 20px -6px rgba(124,92,255,.7);
}
.tm-brand-name { font-weight: 800; font-size: 1.2rem; letter-spacing: -.02em; line-height: 1.1; }
.tm-brand-tag { font-size: .72rem; opacity: .6; }
.tm-sidebar-note {
    margin-top: 1rem; padding: .8rem .9rem; border-radius: 14px; font-size: .8rem;
    background: var(--tm-surface); border: 1px solid var(--tm-line); opacity: .9;
}

/* ---------- Cards / containers ---------- */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--tm-surface);
    border: 1px solid var(--tm-line) !important;
    border-radius: 18px !important;
    transition: transform .25s ease, box-shadow .25s ease, border-color .25s ease;
}
[data-testid="stVerticalBlockBorderWrapper"]:hover {
    border-color: rgba(124, 92, 255, .45) !important;
    box-shadow: var(--tm-shadow);
}
[data-testid="stForm"] {
    background: var(--tm-surface); border: 1px solid var(--tm-line) !important; border-radius: 18px !important;
}
[data-testid="stExpander"] {
    background: var(--tm-surface); border: 1px solid var(--tm-line) !important; border-radius: 16px !important;
    overflow: hidden;
}
[data-testid="stExpander"] summary { font-weight: 600; }

/* ---------- Metrics ---------- */
[data-testid="stMetric"] {
    background: var(--tm-surface);
    border: 1px solid var(--tm-line);
    border-radius: 16px;
    padding: .9rem 1.1rem;
    position: relative; overflow: hidden;
    transition: transform .2s ease, border-color .2s ease;
}
[data-testid="stMetric"]::before {
    content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 4px; background: var(--tm-grad);
}
[data-testid="stMetric"]:hover { transform: translateY(-2px); border-color: rgba(124,92,255,.45); }
[data-testid="stMetricValue"] { font-weight: 800 !important; letter-spacing: -.02em; }
[data-testid="stMetricValue"], [data-testid="stMetricValue"] > div, [data-testid="stMetricLabel"], [data-testid="stMetricLabel"] > div, [data-testid="stMetricLabel"] p {
    white-space: normal !important; overflow: visible !important; text-overflow: clip !important;
}
[data-testid="stMetricValue"] { font-size: clamp(1.25rem, 2.1vw, 2rem) !important; line-height: 1.15 !important; }
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stMetric"] { padding: .7rem .9rem; }
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stMetricValue"] { font-size: clamp(1.1rem, 1.7vw, 1.6rem) !important; }
[data-testid="stMetricLabel"] p { text-transform: uppercase; letter-spacing: .07em; font-size: .72rem !important; opacity: .7; font-weight: 700; }

/* ---------- Buttons ---------- */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button, a[data-testid="stPageLink-NavLink"] {
    border-radius: 12px !important;
    font-weight: 650 !important;
    transition: transform .18s ease, box-shadow .18s ease, border-color .18s ease, background .18s ease !important;
}
.stButton > button:hover, .stDownloadButton > button:hover { transform: translateY(-1px); }
.stButton > button:active { transform: translateY(0) scale(.98); }
button[data-testid="stBaseButton-primary"], button[kind="primary"], button[kind="primaryFormSubmit"] {
    background: var(--tm-grad) !important;
    background-size: 160% 160% !important;
    color: #fff !important; border: none !important;
    box-shadow: 0 10px 24px -10px rgba(91, 61, 245, .85);
}
button[data-testid="stBaseButton-primary"]:hover, button[kind="primary"]:hover {
    background-position: 100% 50% !important;
    box-shadow: 0 14px 30px -10px rgba(91, 61, 245, 1);
}
button[data-testid="stBaseButton-secondary"], button[kind="secondary"] {
    background: var(--tm-surface) !important; border: 1px solid var(--tm-line) !important;
}
button[data-testid="stBaseButton-secondary"]:hover, button[kind="secondary"]:hover {
    border-color: var(--tm-accent) !important; color: var(--tm-accent) !important;
    box-shadow: 0 8px 20px -12px rgba(124,92,255,.8);
}
a[data-testid="stPageLink-NavLink"] {
    background: var(--tm-surface); border: 1px solid var(--tm-line); padding: .5rem .8rem !important;
}
a[data-testid="stPageLink-NavLink"]:hover { border-color: var(--tm-accent); transform: translateY(-1px); }

/* ---------- Inputs ---------- */
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"], [data-baseweb="base-input"] {
    border-radius: 12px !important;
}
[data-baseweb="input"]:focus-within, [data-baseweb="select"]:focus-within, [data-baseweb="textarea"]:focus-within {
    box-shadow: 0 0 0 3px rgba(124, 92, 255, .25) !important;
}
[data-testid="stSlider"] [role="slider"] { box-shadow: 0 0 0 5px rgba(124,92,255,.22); }
[data-testid="stFileUploaderDropzone"] {
    border: 2px dashed rgba(124, 92, 255, .45) !important; border-radius: 18px !important;
    background: linear-gradient(135deg, rgba(124,92,255,.07), rgba(24,192,217,.06));
    transition: all .2s ease;
}
[data-testid="stFileUploaderDropzone"]:hover { border-color: var(--tm-accent) !important; transform: scale(1.005); }

/* ---------- Tabs / radio ---------- */
[data-baseweb="tab-list"] { gap: .35rem; }
button[data-baseweb="tab"] { border-radius: 10px 10px 0 0; font-weight: 650; }
[data-testid="stRadio"] [role="radiogroup"] label { transition: opacity .2s; }

/* ---------- Alerts ---------- */
[data-testid="stAlert"] { border-radius: 14px !important; border: 1px solid var(--tm-line) !important; }

/* ---------- Tables, charts, chat ---------- */
[data-testid="stDataFrame"], [data-testid="stTable"] { border-radius: 14px; overflow: hidden; border: 1px solid var(--tm-line); }
[data-testid="stChatInput"] { border-radius: 16px !important; }
[data-testid="stProgress"] > div > div > div { background: var(--tm-grad) !important; }
hr { border: none !important; height: 1px !important; margin: 1.6rem 0 !important;
     background: linear-gradient(90deg, transparent, var(--tm-line) 20%, var(--tm-line) 80%, transparent) !important; }
::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-thumb { background: color-mix(in srgb, currentColor 22%, transparent); border-radius: 10px; }

/* ====================== Components ====================== */

/* Hero */
.tm-hero {
    position: relative; overflow: hidden; border-radius: 28px; padding: 3.2rem 2.8rem 2.8rem; color: #fff;
    background: var(--tm-grad); background-size: 220% 220%; animation: tm-shift 14s ease infinite;
    box-shadow: 0 30px 60px -28px rgba(91, 61, 245, .75);
    margin-bottom: 1.6rem;
}
.tm-hero::before, .tm-hero::after {
    content: ""; position: absolute; border-radius: 50%; filter: blur(2px); opacity: .5;
    background: radial-gradient(circle at 30% 30%, rgba(255,255,255,.55), rgba(255,255,255,0) 70%);
}
.tm-hero::before { width: 340px; height: 340px; right: -80px; top: -120px; }
.tm-hero::after { width: 220px; height: 220px; left: 38%; bottom: -130px; }
.tm-hero-emoji { position: absolute; right: 3.2rem; top: 1.8rem; font-size: 4.6rem; animation: tm-float 6s ease-in-out infinite; filter: drop-shadow(0 12px 18px rgba(0,0,0,.25)); }
.tm-hero-emoji.e2 { right: 9.5rem; top: 6.2rem; font-size: 2.6rem; animation-delay: -2s; }
.tm-hero-emoji.e3 { right: 2.4rem; top: 7.8rem; font-size: 2.2rem; animation-delay: -4s; }
.tm-pill {
    display: inline-flex; align-items: center; gap: .4rem; padding: .32rem .8rem; border-radius: 999px; font-size: .78rem; font-weight: 650;
    background: rgba(255,255,255,.18); border: 1px solid rgba(255,255,255,.32); backdrop-filter: blur(8px); margin-right: .4rem;
}
.tm-hero h1 { color: #fff !important; font-size: clamp(2.2rem, 4.4vw, 3.7rem) !important; font-weight: 800 !important; line-height: 1.08 !important; letter-spacing: -.015em !important; word-spacing: .04em; margin: 1rem 0 .7rem !important; padding: 0 !important; max-width: 720px; }
.tm-hero p { max-width: 640px; font-size: 1.08rem; line-height: 1.6; opacity: .95; margin: 0 0 1.3rem; }
.tm-hero-stats { display: flex; gap: 2rem; flex-wrap: wrap; margin-top: 1.2rem; }
.tm-hero-stat b { display: block; font-size: 1.7rem; font-weight: 800; letter-spacing: -.02em; }
.tm-hero-stat span { font-size: .78rem; opacity: .85; text-transform: uppercase; letter-spacing: .08em; }

/* Page header */
.tm-pagehead { display: flex; align-items: center; gap: 1.05rem; margin: .2rem 0 1.5rem; }
.tm-pagehead-icon {
    width: 58px; height: 58px; border-radius: 18px; display: grid; place-items: center; font-size: 1.8rem; flex: none;
    background: linear-gradient(135deg, rgba(124,92,255,.25), rgba(24,192,217,.22));
    border: 1px solid rgba(124,92,255,.4); box-shadow: 0 12px 26px -14px rgba(124,92,255,.9);
}
.tm-pagehead h1 { margin: 0 !important; padding: 0 !important; font-size: 2rem !important; font-weight: 800 !important; line-height: 1.15 !important; }
.tm-pagehead p { margin: .2rem 0 0; opacity: .72; font-size: .98rem; }
.tm-step {
    display: inline-block; font-size: .7rem; font-weight: 700; letter-spacing: .09em; text-transform: uppercase;
    padding: .18rem .6rem; border-radius: 999px; margin-bottom: .35rem;
    background: rgba(124,92,255,.16); color: var(--tm-accent); border: 1px solid rgba(124,92,255,.3);
}

/* Section title */
.tm-section { display: flex; align-items: baseline; gap: .7rem; margin: 1.6rem 0 .8rem; }
.tm-section h2 { margin: 0 !important; padding: 0 !important; font-size: 1.35rem !important; font-weight: 750 !important; }
.tm-section span { opacity: .65; font-size: .9rem; }
.tm-section::before { content: ""; width: 6px; height: 1.35rem; border-radius: 6px; background: var(--tm-grad); align-self: center; }

/* Feature cards */
.tm-card {
    background: var(--tm-surface); border: 1px solid var(--tm-line); border-radius: 20px; padding: 1.35rem 1.4rem; height: 100%;
    transition: transform .25s ease, box-shadow .25s ease, border-color .25s ease; position: relative; overflow: hidden;
}
.tm-card:hover { transform: translateY(-5px); border-color: rgba(124,92,255,.55); box-shadow: var(--tm-shadow); }
.tm-card::after {
    content: ""; position: absolute; inset: auto -30% -60% auto; width: 160px; height: 160px; border-radius: 50%;
    background: radial-gradient(circle, rgba(124,92,255,.22), transparent 70%); transition: transform .4s ease;
}
.tm-card:hover::after { transform: scale(1.6); }
.tm-card-icon {
    width: 48px; height: 48px; border-radius: 15px; display: grid; place-items: center; font-size: 1.5rem; margin-bottom: .85rem;
    background: linear-gradient(135deg, rgba(124,92,255,.28), rgba(24,192,217,.22)); border: 1px solid rgba(124,92,255,.35);
}
.tm-card h4 { margin: 0 0 .35rem; font-size: 1.05rem; font-weight: 750; }
.tm-card p { margin: 0; font-size: .9rem; line-height: 1.55; opacity: .75; }
.tm-tag { display: inline-block; font-size: .68rem; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; padding: .12rem .5rem; border-radius: 6px; margin-top: .8rem; background: rgba(24,192,217,.16); color: #12a9c4; }

/* Journey steps */
.tm-steps { display: grid; grid-template-columns: repeat(auto-fit, minmax(128px, 1fr)); gap: .8rem; counter-reset: s; }
.tm-stepcard { position: relative; padding: 1rem 1rem 1rem 1rem; border-radius: 16px; background: var(--tm-surface); border: 1px solid var(--tm-line); }
.tm-stepcard b { display: grid; place-items: center; width: 32px; height: 32px; border-radius: 10px; background: var(--tm-grad); color: #fff; font-size: .9rem; margin-bottom: .55rem; }
.tm-stepcard h5 { margin: 0 0 .15rem; font-size: .95rem; font-weight: 700; }
.tm-stepcard p { margin: 0; font-size: .8rem; opacity: .7; line-height: 1.4; }

/* Chips */
.tm-chips { display: flex; flex-wrap: wrap; gap: .5rem; }
.tm-chip { padding: .35rem .8rem; border-radius: 999px; font-size: .8rem; font-weight: 600; background: var(--tm-surface-2); border: 1px solid var(--tm-line); }

/* Stat tile */
.tm-stat { background: var(--tm-surface); border: 1px solid var(--tm-line); border-radius: 18px; padding: 1rem 1.2rem; }
.tm-stat small { text-transform: uppercase; letter-spacing: .08em; font-size: .7rem; opacity: .65; font-weight: 700; }
.tm-stat div { font-size: 1.65rem; font-weight: 800; letter-spacing: -.02em; margin-top: .15rem; }

/* Bars */
.tm-bar { margin: .5rem 0; }
.tm-bar-top { display: flex; justify-content: space-between; font-size: .82rem; font-weight: 600; margin-bottom: .25rem; }
.tm-bar-top span:last-child { opacity: .7; }
.tm-bar-track { height: 9px; border-radius: 999px; background: var(--tm-surface-2); overflow: hidden; }
.tm-bar-fill { height: 100%; border-radius: 999px; background: var(--tm-grad); transition: width .8s cubic-bezier(.2,.8,.2,1); }

/* Rank card */
.tm-rank { display: flex; gap: 1rem; align-items: center; padding: 1.1rem 1.3rem; border-radius: 20px; background: var(--tm-surface); border: 1px solid var(--tm-line); margin-bottom: .8rem; transition: transform .22s ease, box-shadow .22s ease; }
.tm-rank:hover { transform: translateX(4px); box-shadow: var(--tm-shadow); }
.tm-rank.first { background: linear-gradient(135deg, rgba(124,92,255,.18), rgba(24,192,217,.12)); border-color: rgba(124,92,255,.5); }
.tm-medal { width: 50px; height: 50px; border-radius: 16px; display: grid; place-items: center; font-size: 1.6rem; background: var(--tm-surface-2); flex: none; }
.tm-rank-main { flex: 1; min-width: 0; }
.tm-rank-main h4 { margin: 0; font-size: 1.2rem; font-weight: 800; }
.tm-rank-main small { opacity: .65; }
.tm-score { text-align: right; flex: none; }
.tm-score b { display: block; font-size: 1.9rem; font-weight: 800; letter-spacing: -.03em; background: var(--tm-grad); -webkit-background-clip: text; background-clip: text; color: transparent; }
.tm-score span { font-size: .7rem; text-transform: uppercase; letter-spacing: .08em; opacity: .6; }

/* Empty state */
.tm-empty { text-align: center; padding: 2.6rem 1.5rem; border-radius: 22px; border: 2px dashed var(--tm-line); background: var(--tm-surface); }
.tm-empty .em { font-size: 3rem; margin-bottom: .4rem; animation: tm-float 5s ease-in-out infinite; display: inline-block; }
.tm-empty h4 { margin: .2rem 0; font-weight: 750; }
.tm-empty p { opacity: .7; margin: 0; }

/* Timeline slot */
.tm-slot { border-radius: 16px; padding: .9rem 1rem; border: 1px solid var(--tm-line); background: var(--tm-surface); height: 100%; }
.tm-slot small.slot { text-transform: uppercase; letter-spacing: .09em; font-size: .68rem; font-weight: 800; color: var(--tm-accent); }
.tm-slot h5 { margin: .2rem 0 .2rem; font-size: 1.02rem; font-weight: 750; }
.tm-slot .meta { font-size: .76rem; opacity: .7; display: flex; flex-wrap: wrap; gap: .25rem .8rem; margin-top: .4rem; }
.tm-slot p { font-size: .85rem; opacity: .8; margin: .3rem 0 0; line-height: 1.45; }

.tm-live { display: inline-block; width: 9px; height: 9px; border-radius: 50%; background: var(--tm-good); animation: tm-pulse 2s infinite; margin-right: .4rem; }

@media (max-width: 760px) {
    .tm-hero { padding: 2rem 1.4rem; border-radius: 22px; }
    .tm-hero-emoji { display: none; }
    .tm-pagehead h1 { font-size: 1.5rem !important; }
}
</style>
"""


def inject_custom_css():
    """Inject the global design system CSS (safe to call on every page)."""
    st.markdown(_CSS, unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# Components
# ----------------------------------------------------------------------------

def _e(text):
    return html.escape(str(text))


def page_header(icon, title, subtitle="", step=None):
    """Consistent gradient page header. `step` e.g. "Step 3 of 7"."""
    step_html = f'<div class="tm-step">{_e(step)}</div>' if step else ""
    # Single-line HTML: blank/indented lines would make Markdown render it as a code block.
    st.markdown(
        f'<div class="tm-pagehead"><div class="tm-pagehead-icon">{icon}</div>'
        f"<div>{step_html}<h1>{_e(title)}</h1><p>{_e(subtitle)}</p></div></div>",
        unsafe_allow_html=True,
    )


def section_title(title, caption=""):
    cap = f"<span>{_e(caption)}</span>" if caption else ""
    st.markdown(f'<div class="tm-section"><h2>{_e(title)}</h2>{cap}</div>', unsafe_allow_html=True)


def feature_card(icon, title, text, tag=""):
    tag_html = f'<div class="tm-tag">{_e(tag)}</div>' if tag else ""
    return (
        f'<div class="tm-card"><div class="tm-card-icon">{icon}</div>'
        f"<h4>{_e(title)}</h4><p>{_e(text)}</p>{tag_html}</div>"
    )


def stat_tile(label, value):
    return f'<div class="tm-stat"><small>{_e(label)}</small><div>{_e(value)}</div></div>'


def progress_bar(label, value, maximum=10, suffix=""):
    pct = max(0, min(100, (float(value) / float(maximum)) * 100)) if maximum else 0
    return (
        f'<div class="tm-bar"><div class="tm-bar-top"><span>{_e(label)}</span>'
        f'<span>{_e(value)}{_e(suffix)}</span></div>'
        f'<div class="tm-bar-track"><div class="tm-bar-fill" style="width:{pct:.0f}%"></div></div></div>'
    )


def rank_card(rank, name, subtitle, score, score_label="match"):
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    first = " first" if rank == 1 else ""
    return (
        f'<div class="tm-rank{first}"><div class="tm-medal">{medals.get(rank, rank)}</div>'
        f'<div class="tm-rank-main"><h4>{_e(name)}</h4><small>{_e(subtitle)}</small></div>'
        f'<div class="tm-score"><b>{_e(score)}</b><span>{_e(score_label)}</span></div></div>'
    )


def empty_state(icon, title, message):
    st.markdown(
        f'<div class="tm-empty"><div class="em">{icon}</div><h4>{_e(title)}</h4><p>{_e(message)}</p></div>',
        unsafe_allow_html=True,
    )


def chips(items):
    inner = "".join(f'<span class="tm-chip">{_e(i)}</span>' for i in items)
    return f'<div class="tm-chips">{inner}</div>'
