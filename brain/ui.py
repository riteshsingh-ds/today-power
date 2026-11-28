"""Reusable Streamlit UI helpers: HTML cards, empty/error states and compat shims."""
from __future__ import annotations

import html
import inspect
from typing import Any, Callable, Sequence

import streamlit as st


# --------------------------------------------------------------------- compat
def _has_param(func: Callable, name: str) -> bool:
    try:
        return name in inspect.signature(func).parameters
    except (TypeError, ValueError):
        return False


def call_stretch(func: Callable, *args: Any, **kwargs: Any) -> Any:
    """Call a Streamlit element so it fills its container on any Streamlit 1.3x+."""
    if _has_param(func, "width"):
        try:
            return func(*args, width="stretch", **kwargs)
        except Exception:  # older releases used ``width`` for pixels only
            pass
    if _has_param(func, "use_container_width"):
        return func(*args, use_container_width=True, **kwargs)
    return func(*args, **kwargs)


def show_chart(fig: Any) -> None:
    call_stretch(st.plotly_chart, fig, config={"displayModeBar": False})


def show_table(data: Any, **kwargs: Any) -> None:
    call_stretch(st.dataframe, data, hide_index=True, **kwargs)


# ------------------------------------------------------------------- html bits
def html_block(markup: str) -> None:
    """Render raw HTML. Lines are flattened because Markdown treats 4-space indents as code."""
    flat = " ".join(line.strip() for line in markup.splitlines())
    st.markdown(flat, unsafe_allow_html=True)


def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def card(label: str, value: str, sub: str = "", tone: str = "") -> str:
    sub_html = f'<div class="dbc-sub">{esc(sub)}</div>' if sub else ""
    return (
        f'<div class="dbc-card {tone}"><div class="dbc-label">{esc(label)}</div>'
        f'<div class="dbc-value">{esc(value)}</div>{sub_html}</div>'
    )


def card_grid(cards: Sequence[str], cols: int = 4) -> None:
    html_block(f'<div class="dbc-grid cols-{cols}">{"".join(cards)}</div>')


def badge(text: str, tone: str = "") -> str:
    return f'<span class="dbc-badge {tone}">{esc(text)}</span>'


def section_title(title: str, hint: str = "") -> None:
    hint_html = f'<span class="dbc-hint">{esc(hint)}</span>' if hint else ""
    html_block(f'<div class="dbc-section"><h3>{esc(title)}</h3>{hint_html}</div>')


def empty_state(title: str, body: str, icon: str = "") -> None:
    """``icon`` is accepted for backwards compatibility and ignored (clean, icon-free look)."""
    html_block(
        f'<div class="dbc-empty"><div class="dbc-empty-title">{esc(title)}</div>'
        f'<div class="dbc-empty-body">{esc(body)}</div></div>'
    )


def go(page: str) -> None:
    """Callback helper: switch the top navigation to ``page``."""
    st.session_state["nav"] = page


def page_header(title: str, subtitle: str = "") -> None:
    sub = f'<p class="dbc-page-sub">{esc(subtitle)}</p>' if subtitle else ""
    html_block(f'<div class="dbc-page-head"><h2>{esc(title)}</h2>{sub}</div>')


def progress_bar(fraction: float, color: str = "var(--brand)") -> str:
    return f'<div class="dbc-bar"><i style="width:{max(0.0, min(1.0, fraction)) * 100:.0f}%;background:{color}"></i></div>'


def board_labels(rows: list[dict], me_id: int | None) -> list[str]:
    """Names for a leaderboard: duplicates get ``#id`` and the signed-in user is marked."""
    from collections import Counter
    counts = Counter(r["name"].lower() for r in rows)
    out = []
    for r in rows:
        label = f"{r['name']} #{r['user_id']}" if counts[r["name"].lower()] > 1 else r["name"]
        out.append(label + (" (you)" if r["user_id"] == me_id else ""))
    return out


_MD_SPECIAL = "\\`*_{}[]()#+!|<>~$"


def md_escape(text: str) -> str:
    """Escape Markdown (and LaTeX) so answer options render literally; runs of spaces become non-breaking so they stay visible."""
    import re
    escaped = "".join("\\" + ch if ch in _MD_SPECIAL else ch for ch in str(text))
    return re.sub(r" {2,}", lambda m: "\u00a0" * len(m.group()), escaped)


def choice(label: str, options: Sequence[Any], *, key: str, default: Any, format_func: Callable = str) -> Any:
    """A horizontal pill radio whose value survives the widget being un-rendered between pages."""
    store = f"{key}_value"
    current = st.session_state.get(store, default)
    if current not in options:
        current = default
    picked = st.radio(label, list(options), index=list(options).index(current), horizontal=True, format_func=format_func, key=f"{key}_widget")
    st.session_state[store] = picked
    return picked


def error_state(title: str, body: str) -> None:
    html_block(f'<div class="dbc-error"><div class="dbc-empty-title">{esc(title)}</div><div class="dbc-empty-body">{esc(body)}</div></div>')
