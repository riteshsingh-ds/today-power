"""Global CSS for Daily Brain Challenge."""
from __future__ import annotations

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;700&display=swap');
:root {
  --ink: #0a0f1f; --panel: #111830; --panel-2: #172041; --line: #243056;
  --text: #e8ecf8; --muted: #8b97b8; --brand: #8b9bff; --brand-dk: #5b6bd6;
  --ok: #4ade80; --bad: #fb7185; --amber: #fbbf24;
  --display: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif;
  --mono: 'JetBrains Mono', ui-monospace, Menlo, Consolas, monospace;
}
html, body, [data-testid="stAppViewContainer"], .stApp {
  font-family: var(--display); color: var(--text);
  background: radial-gradient(900px 420px at 12% -10%, rgba(139,155,255,0.16), transparent 60%),
              radial-gradient(700px 360px at 100% 0%, rgba(94,234,212,0.07), transparent 55%), var(--ink);
}
[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer, [data-testid="stAppDeployButton"], [data-testid="stToolbar"] { visibility: hidden; height: 0; }
.block-container { max-width: 1240px; padding: 1.3rem 1.2rem 4rem; }
h1, h2, h3, h4 { font-family: var(--display); letter-spacing: -0.01em; }

/* brand */
.dbc-brand { display: flex; align-items: center; gap: 12px; padding: 4px 0 8px; }
.dbc-logo { width: 42px; height: 42px; border-radius: 12px; display: grid; place-items: center; background: linear-gradient(135deg, #8b9bff, #5eead4);
  color: #0a0f1f; font-family: var(--mono); font-weight: 700; font-size: 15px; box-shadow: 0 8px 22px rgba(139,155,255,0.3); }
.dbc-title { font-size: 1.3rem; font-weight: 800; line-height: 1.1; }
.dbc-tag { color: var(--muted); font-size: 0.82rem; }

/* navigation */
.st-key-nav { width: 100% !important; position: sticky; top: 0; z-index: 50; background: rgba(10,15,31,0.9); backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--line); margin: 0 -1.2rem 14px; padding: 8px 1.2rem; }
.st-key-nav [role="radiogroup"] { gap: 4px !important; flex-wrap: nowrap !important; overflow-x: auto; scrollbar-width: none; }
.st-key-nav [role="radiogroup"] label { border: 0 !important; background: transparent !important; padding: 7px 14px !important; white-space: nowrap; }
.st-key-nav [role="radiogroup"] label p { color: var(--muted); font-weight: 600; font-size: 0.93rem; }
.st-key-nav [role="radiogroup"] label:hover p { color: var(--text); }
.st-key-nav [role="radiogroup"] label:has(input:checked) { background: rgba(139,155,255,0.15) !important; }
.st-key-nav [role="radiogroup"] label:has(input:checked) p { color: var(--brand); }

/* radio pills (version-proof) */
[data-testid="stRadio"] [role="radiogroup"] { gap: 8px; flex-wrap: wrap; }
[data-testid="stRadio"] [role="radiogroup"] label { background: var(--panel); border: 1px solid var(--line); border-radius: 999px; padding: 6px 18px; cursor: pointer; margin: 0; }
[data-testid="stRadio"] [role="radiogroup"] label div:has(+ [data-testid="stMarkdownContainer"]) { display: none; }
[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) { background: rgba(139,155,255,0.15); border-color: var(--brand); }
[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) p { color: var(--brand); font-weight: 700; }

/* answer options: vertical, card-like */
.st-key-options, .st-key-options [data-testid="stElementContainer"], .st-key-options [data-testid="stRadio"], .st-key-options [data-testid="stRadioGroup"] { width: 100% !important; }
.st-key-options [data-testid="stRadioGroup"] { align-items: stretch; }
.st-key-options [data-testid="stRadio"] [role="radiogroup"] { flex-direction: column; flex-wrap: nowrap; gap: 10px; width: 100%; align-items: stretch; }
.st-key-options [data-testid="stRadio"] [role="radiogroup"] label { border-radius: 14px; padding: 14px 18px; width: 100% !important; box-sizing: border-box; background: var(--panel); display: flex; }
.st-key-options [data-testid="stRadio"] [role="radiogroup"] label:hover { border-color: rgba(139,155,255,0.6); }
.st-key-options [data-testid="stRadio"] [role="radiogroup"] label div:has(+ [data-testid="stMarkdownContainer"]) { display: block; }
.st-key-options [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) { background: rgba(139,155,255,0.13); }

/* buttons */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {
  border-radius: 12px; font-family: var(--display); font-weight: 600; border: 1px solid var(--line); background: var(--panel-2); color: var(--text); padding: 0.55rem 1rem;
  transition: transform .08s ease, border-color .15s; }
.stButton > button:hover, .stDownloadButton > button:hover { border-color: var(--brand); color: var(--brand); }
.stButton > button:active { transform: translateY(1px); }
.stButton > button[kind="primary"], button[data-testid="stBaseButton-primary"], [data-testid="stFormSubmitButton"] > button[kind="primaryFormSubmit"] {
  background: var(--brand); color: #0a0f1f; border: 0; box-shadow: 0 3px 0 var(--brand-dk); font-weight: 700; }
.stButton > button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover { color: #0a0f1f; filter: brightness(1.06); }
.stTextInput input, .stSelectbox [data-baseweb="select"] > div, .stMultiSelect [data-baseweb="select"] > div { border-radius: 12px; background: var(--panel); border-color: var(--line); }
[data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: 14px; overflow: hidden; }
[data-testid="stExpander"] { border: 0 !important; background: transparent !important; }
[data-testid="stExpander"] details { border: 1px solid var(--line) !important; border-radius: 14px; background: var(--panel); }
[data-testid="stExpander"] details:hover { border-color: rgba(139,155,255,0.5) !important; }
.stTabs [data-baseweb="tab-list"] { gap: 4px; border-bottom: 1px solid var(--line); }
.stTabs button[data-baseweb="tab"] { font-family: var(--display); font-weight: 600; color: var(--muted); }
.stTabs button[data-baseweb="tab"][aria-selected="true"] { color: var(--brand); }
.stTabs [data-baseweb="tab-highlight"] { background-color: var(--brand); }
[data-testid="stForm"] { border: 1px solid var(--line); border-radius: 16px; background: var(--panel); padding: 16px; }

/* cards */
.dbc-grid { display: grid; gap: 12px; margin: 6px 0 18px; }
.dbc-grid.cols-2 { grid-template-columns: repeat(2, 1fr); } .dbc-grid.cols-3 { grid-template-columns: repeat(3, 1fr); }
.dbc-grid.cols-4 { grid-template-columns: repeat(4, 1fr); } .dbc-grid.cols-5 { grid-template-columns: repeat(5, 1fr); }
.dbc-card { background: var(--panel); border: 1px solid var(--line); border-radius: 16px; padding: 14px 16px; min-width: 0; }
.dbc-card .dbc-label { color: var(--muted); font-size: 0.82rem; font-weight: 500; }
.dbc-card .dbc-value { font-family: var(--mono); font-size: 1.75rem; font-weight: 700; line-height: 1.2; margin-top: 4px; }
.dbc-card .dbc-sub { color: var(--muted); font-size: 0.78rem; margin-top: 2px; }
.dbc-card.brand .dbc-value { color: var(--brand); } .dbc-card.ok .dbc-value { color: var(--ok); } .dbc-card.bad .dbc-value { color: var(--bad); } .dbc-card.amber .dbc-value { color: var(--amber); }
.dbc-section { display: flex; align-items: baseline; gap: 12px; margin: 22px 0 8px; }
.dbc-section h3 { margin: 0; font-size: 1.15rem; font-weight: 800; } .dbc-hint { color: var(--muted); font-size: 0.86rem; }
.dbc-page-head h2 { margin: 6px 0 2px; font-size: 1.7rem; font-weight: 800; padding: 0; } .dbc-page-sub { margin: 0 0 14px; color: var(--muted); }
.dbc-badge { display: inline-block; padding: 4px 11px; border-radius: 999px; font-size: 0.8rem; font-weight: 700; background: var(--panel-2); border: 1px solid var(--line); }
.dbc-badge.ok { background: rgba(74,222,128,0.12); border-color: rgba(74,222,128,0.4); color: var(--ok); }
.dbc-badge.bad { background: rgba(251,113,133,0.12); border-color: rgba(251,113,133,0.4); color: var(--bad); }
.dbc-badge.brand { background: rgba(139,155,255,0.14); border-color: rgba(139,155,255,0.45); color: var(--brand); }
.dbc-chips { display: flex; gap: 8px; flex-wrap: wrap; margin: 2px 0 12px; }
.dbc-bar { height: 7px; background: rgba(255,255,255,0.08); border-radius: 99px; overflow: hidden; margin: 8px 0 4px; }
.dbc-bar i { display: block; height: 100%; border-radius: 99px; }
.dbc-empty, .dbc-error { text-align: center; border: 1px dashed var(--line); border-radius: 16px; padding: 36px 20px; margin: 10px 0; background: rgba(255,255,255,0.015); }
.dbc-error { border-color: rgba(251,113,133,0.5); background: rgba(251,113,133,0.06); }
.dbc-empty-title { font-weight: 800; font-size: 1.1rem; } .dbc-empty-body { color: var(--muted); margin-top: 4px; }

/* subject cards */
.dbc-subject { background: var(--panel); border: 1px solid var(--line); border-left: 4px solid var(--c, var(--brand)); border-radius: 16px; padding: 16px 18px; margin-bottom: 8px; }
.dbc-subject .code { display: inline-grid; place-items: center; min-width: 44px; height: 30px; padding: 0 8px; border-radius: 8px; font-family: var(--mono); font-weight: 700; font-size: 0.8rem; color: #0a0f1f; background: var(--c, var(--brand)); }
.dbc-subject h4 { margin: 10px 0 4px; font-size: 1.05rem; font-weight: 800; padding: 0; }
.dbc-subject p { margin: 0; color: var(--muted); font-size: 0.88rem; line-height: 1.45; min-height: 2.6em; }
.dbc-subject .meta { display: flex; justify-content: space-between; color: var(--muted); font-size: 0.8rem; margin-top: 10px; }

/* question card */
.dbc-q { background: var(--panel); border: 1px solid var(--line); border-radius: 18px; padding: 20px 22px 10px; margin: 8px 0 12px; }
.dbc-q-meta { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 10px; }
.dbc-q code, .dbc-q pre { font-family: var(--mono); }
.dbc-feedback { border-radius: 14px; padding: 14px 18px; margin: 10px 0; border: 1px solid var(--line); }
.dbc-feedback.ok { background: rgba(74,222,128,0.08); border-color: rgba(74,222,128,0.4); }
.dbc-feedback.bad { background: rgba(251,113,133,0.08); border-color: rgba(251,113,133,0.4); }
.dbc-feedback b { display: block; margin-bottom: 4px; }
.dbc-timer { font-family: var(--mono); font-size: 1.6rem; font-weight: 700; color: var(--brand); }
.dbc-timer.warn { color: var(--bad); }
.dbc-palette { display: grid; grid-template-columns: repeat(10, 1fr); gap: 6px; margin: 6px 0 12px; }
.dbc-palette span { display: grid; place-items: center; height: 34px; border-radius: 9px; background: var(--panel-2); border: 1px solid var(--line); font-family: var(--mono); font-size: 0.82rem; color: var(--muted); }
.dbc-palette span.done { background: rgba(139,155,255,0.18); border-color: var(--brand); color: var(--brand); }
.dbc-palette span.cur { outline: 2px solid var(--text); }

/* result */
.dbc-result { display: flex; align-items: center; justify-content: space-between; gap: 18px; flex-wrap: wrap; padding: 24px 28px; border-radius: 20px; margin: 8px 0 14px; border: 1px solid var(--line); background: var(--panel); }
.dbc-result.pass { border-color: rgba(74,222,128,0.5); background: radial-gradient(500px 200px at 0% 0%, rgba(74,222,128,0.12), transparent 70%), var(--panel); }
.dbc-result.fail { border-color: rgba(251,113,133,0.45); background: radial-gradient(500px 200px at 0% 0%, rgba(251,113,133,0.10), transparent 70%), var(--panel); }
.dbc-pct { font-family: var(--mono); font-size: 4.2rem; font-weight: 700; line-height: 1; }
.dbc-result .note { color: var(--muted); max-width: 360px; font-size: 0.95rem; line-height: 1.5; }

/* landing */
.lp-pill { margin-top: 10px; display: inline-flex; align-items: center; padding: 6px 14px; border-radius: 999px; font-size: 0.85rem; font-weight: 700; color: var(--brand); background: rgba(139,155,255,0.1); border: 1px solid rgba(139,155,255,0.4); }
.lp-h1 { margin: 22px 0 14px; font-size: clamp(2.3rem, 5vw, 3.9rem); line-height: 1.04; letter-spacing: -0.035em; font-weight: 800; }
.lp-h1 span { display: block; } .lp-h1 span.hl { background: linear-gradient(90deg, #8b9bff, #5eead4); -webkit-background-clip: text; background-clip: text; color: transparent; }
.lp-sub { color: #b4bdd8; font-size: 1.08rem; line-height: 1.6; max-width: 52ch; margin: 0 0 20px; }
.lp-heading { text-align: center; margin: 48px 0 18px; } .lp-heading .t { font-size: clamp(1.6rem, 3vw, 2.3rem); font-weight: 800; letter-spacing: -0.02em; line-height: 1.15; }
.lp-heading p { color: var(--muted); margin: 8px 0 0; }
.lp-strip { display: grid; grid-template-columns: repeat(4, 1fr); margin: 24px 0 36px; border: 1px solid var(--line); border-radius: 18px; background: var(--panel); }
.lp-strip div { padding: 18px 22px; border-right: 1px solid var(--line); } .lp-strip div:last-child { border-right: 0; }
.lp-strip b { display: block; font-family: var(--mono); font-size: 1.5rem; color: var(--brand); } .lp-strip span { color: var(--muted); font-size: 0.86rem; }
.lp-preview-wrap { position: relative; padding: 16px 8px 28px; }
.lp-preview { border-radius: 20px; background: var(--panel); border: 1px solid var(--line); padding: 18px 20px; box-shadow: 0 30px 80px rgba(0,0,0,0.5), 0 0 110px rgba(139,155,255,0.12); }
.lp-preview .top { display: flex; justify-content: space-between; margin-bottom: 12px; }
.lp-preview .q { font-size: 1.02rem; line-height: 1.55; margin-bottom: 12px; } .lp-preview code { font-family: var(--mono); color: var(--brand); }
.lp-opt { border: 1px solid var(--line); border-radius: 12px; padding: 10px 14px; margin-bottom: 8px; background: var(--ink); font-size: 0.92rem; }
.lp-opt.right { border-color: rgba(74,222,128,0.6); background: rgba(74,222,128,0.09); }
.lp-float { position: absolute; padding: 10px 14px; border-radius: 14px; background: var(--panel-2); border: 1px solid rgba(139,155,255,0.45); box-shadow: 0 12px 30px rgba(0,0,0,0.45); font-size: 0.82rem; }
.lp-float b { display: block; color: var(--brand); } .lp-float span { color: var(--muted); font-size: 0.76rem; }
.lp-float.one { left: -10px; bottom: 4px; } .lp-float.two { right: -6px; top: -4px; }
.lp-feature { padding: 20px; border-radius: 16px; background: var(--panel); border: 1px solid var(--line); }
.lp-feature h4 { margin: 0 0 6px; font-size: 1.05rem; padding: 0; } .lp-feature p { margin: 0; color: var(--muted); font-size: 0.92rem; line-height: 1.5; }
.lp-final { margin-top: 48px; text-align: center; padding: 34px 20px 28px; border-radius: 22px; border: 1px solid rgba(139,155,255,0.4);
  background: radial-gradient(520px 220px at 50% 0%, rgba(139,155,255,0.16), transparent 70%), var(--panel); }
.lp-final .t { font-size: 2rem; font-weight: 800; } .lp-final p { color: var(--muted); margin: 6px 0 0; }
.dbc-footer { margin-top: 34px; padding: 20px 0 6px; border-top: 1px solid var(--line); display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap; color: var(--muted); font-size: 0.9rem; }
.dbc-footer b { color: var(--text); }

/* splash */
.dbc-splash { position: fixed; inset: 0; z-index: 999999; display: grid; place-items: center; background: radial-gradient(700px 400px at 50% 35%, rgba(139,155,255,0.2), transparent 65%), #0a0f1f; }
.dbc-splash-inner { text-align: center; width: min(420px, 86vw); animation: dbcFade .5s ease both; }
.dbc-splash .dbc-logo { width: 74px; height: 74px; font-size: 26px; border-radius: 20px; margin: 0 auto 18px; }
.dbc-splash-title { font-size: 2.2rem; font-weight: 800; letter-spacing: -0.02em; } .dbc-splash-tag { color: var(--muted); margin: 4px 0 24px; }
.dbc-splash-bar { height: 4px; border-radius: 99px; background: rgba(255,255,255,0.08); overflow: hidden; }
.dbc-splash-bar i { display: block; height: 100%; width: 0; background: linear-gradient(90deg, #8b9bff, #5eead4); animation: dbcLoad var(--splash, 2.5s) cubic-bezier(.4,.1,.2,1) forwards; }
.dbc-splash-steps { position: relative; height: 22px; margin-top: 14px; color: var(--muted); font-size: 0.9rem; }
.dbc-splash-steps span { position: absolute; inset: 0; opacity: 0; animation: dbcStep var(--step, 0.8s) ease both; }
.dbc-splash-steps span:nth-child(2) { animation-delay: var(--step, 0.8s); } .dbc-splash-steps span:nth-child(3) { animation-delay: calc(var(--step, 0.8s) * 2); }
.dbc-splash-by { position: absolute; bottom: 28px; left: 0; right: 0; text-align: center; color: var(--muted); font-size: 0.85rem; } .dbc-splash-by b { color: var(--text); }
@keyframes dbcLoad { to { width: 100%; } } @keyframes dbcFade { from { opacity: 0; transform: translateY(8px); } }
@keyframes dbcStep { 0% { opacity: 0; transform: translateY(6px); } 18%, 82% { opacity: 1; transform: none; } 100% { opacity: 0; } }

.st-key-lp_nav_cta { align-items: flex-end; }
.st-key-lp_cta button, .st-key-lp_final button { padding: 0.85rem 1.9rem; font-size: 1.02rem; border-radius: 14px; min-width: 220px; }
.st-key-lp_final { align-items: center; }

@media (max-width: 860px) {
  .dbc-grid.cols-4, .dbc-grid.cols-5, .dbc-grid.cols-3 { grid-template-columns: repeat(2, 1fr); }
  .lp-strip { grid-template-columns: repeat(2, 1fr); } .lp-strip div:nth-child(2) { border-right: 0; } .lp-strip div:nth-child(-n+2) { border-bottom: 1px solid var(--line); }
  .dbc-palette { grid-template-columns: repeat(7, 1fr); } .dbc-pct { font-size: 3.2rem; }
  .st-key-nav { margin: 0 -0.7rem 10px; padding: 6px 0.7rem; } .block-container { padding: 0.8rem 0.7rem 3rem; }
}
@media (max-width: 520px) { .dbc-grid.cols-2, .dbc-grid.cols-3, .dbc-grid.cols-4, .dbc-grid.cols-5 { grid-template-columns: 1fr 1fr; } }
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
