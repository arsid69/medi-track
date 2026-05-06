"""
MediTrack Design System — Dark / Light Theme
=============================================
Call apply_theme() at the top of every page.
Theme is stored in st.session_state["theme"] ("light" | "dark").
"""

import streamlit as st

# ── Shared accent colours (same in both themes) ───────────────────────────────
PRIMARY      = "#2563EB"
PRIMARY_DARK = "#1D4ED8"
SUCCESS      = "#10B981"
WARNING      = "#F59E0B"
DANGER       = "#EF4444"
INFO         = "#6366F1"

PALETTE   = [PRIMARY, SUCCESS, WARNING, DANGER, INFO,
             "#F97316", "#06B6D4", "#8B5CF6", "#EC4899"]
COLOR_MAP = {"Completed": SUCCESS, "Cancelled": WARNING, "No-show": DANGER}

# ── Per-theme tokens ──────────────────────────────────────────────────────────
_LIGHT = dict(
    BG_PAGE       = "#F1F5F9",
    BG_CARD       = "#FFFFFF",
    BG_SIDEBAR    = "#0F172A",
    TEXT_PRIMARY  = "#0F172A",
    TEXT_SECONDARY= "#64748B",
    TEXT_MUTED    = "#94A3B8",
    TEXT_SIDEBAR  = "#CBD5E1",
    BORDER        = "#E2E8F0",
    GRID          = "#F1F5F9",
    SHADOW        = "0 1px 3px rgba(0,0,0,0.07),0 4px 12px rgba(0,0,0,0.05)",
    SHADOW_HOVER  = "0 4px 16px rgba(37,99,235,0.18)",
    INPUT_BG      = "#FFFFFF",
    HOVER_OVERLAY = "rgba(0,0,0,0.03)",
)

_DARK = dict(
    BG_PAGE       = "#0D1117",
    BG_CARD       = "#161B22",
    BG_SIDEBAR    = "#060B10",
    TEXT_PRIMARY  = "#E6EDF3",
    TEXT_SECONDARY= "#8B949E",
    TEXT_MUTED    = "#484F58",
    TEXT_SIDEBAR  = "#8B949E",
    BORDER        = "#21262D",
    GRID          = "#21262D",
    SHADOW        = "0 1px 3px rgba(0,0,0,0.4),0 4px 12px rgba(0,0,0,0.3)",
    SHADOW_HOVER  = "0 4px 16px rgba(37,99,235,0.35)",
    INPUT_BG      = "#1C2128",
    HOVER_OVERLAY = "rgba(255,255,255,0.04)",
)


def _tokens():
    t = _DARK if st.session_state.get("theme", "light") == "dark" else _LIGHT
    # expose as module-level names for convenience
    return t

# Proxy globals — always read current theme
def __getattr__(name):
    tokens = _DARK if st.session_state.get("theme", "light") == "dark" else _LIGHT
    if name in tokens:
        return tokens[name]
    raise AttributeError(name)

# Static exports (needed at import time by other modules)
RADIUS    = "12px"
RADIUS_SM = "8px"

# Named accessors used in pages
def _t(key):
    tokens = _DARK if st.session_state.get("theme", "light") == "dark" else _LIGHT
    return tokens[key]

BG_CARD        = property(lambda self: _t("BG_CARD"))
BG_PAGE        = property(lambda self: _t("BG_PAGE"))
TEXT_PRIMARY   = property(lambda self: _t("TEXT_PRIMARY"))
TEXT_SECONDARY = property(lambda self: _t("TEXT_SECONDARY"))
TEXT_MUTED     = property(lambda self: _t("TEXT_MUTED"))
BORDER         = property(lambda self: _t("BORDER"))
SHADOW         = property(lambda self: _t("SHADOW"))


def _get(key: str) -> str:
    tokens = _DARK if st.session_state.get("theme", "light") == "dark" else _LIGHT
    return tokens[key]


# Convenience exports — evaluated at call time
def BG_CARD():        return _get("BG_CARD")
def BG_PAGE():        return _get("BG_PAGE")
def BG_SIDEBAR():     return _get("BG_SIDEBAR")
def TEXT_PRIMARY():   return _get("TEXT_PRIMARY")
def TEXT_SECONDARY(): return _get("TEXT_SECONDARY")
def TEXT_MUTED():     return _get("TEXT_MUTED")
def TEXT_SIDEBAR():   return _get("TEXT_SIDEBAR")
def BORDER():         return _get("BORDER")
def SHADOW():         return _get("SHADOW")
def SHADOW_HOVER():   return _get("SHADOW_HOVER")
def INPUT_BG():       return _get("INPUT_BG")


# Plotly layout — rebuilt each call so it respects current theme
def PLOTLY_LAYOUT():
    return dict(
        paper_bgcolor = "rgba(0,0,0,0)",
        plot_bgcolor  = "rgba(0,0,0,0)",
        font          = dict(family="Inter, system-ui, sans-serif",
                             size=12, color=_get("TEXT_PRIMARY")),
        margin        = dict(l=16, r=16, t=40, b=20),
        xaxis         = dict(showgrid=True, gridcolor=_get("GRID"), gridwidth=1,
                             zeroline=False, linecolor=_get("BORDER"),
                             tickfont=dict(size=11, color=_get("TEXT_SECONDARY"))),
        yaxis         = dict(showgrid=True, gridcolor=_get("GRID"), gridwidth=1,
                             zeroline=False, linecolor=_get("BORDER"),
                             tickfont=dict(size=11, color=_get("TEXT_SECONDARY"))),
        legend        = dict(bgcolor="rgba(0,0,0,0)", bordercolor=_get("BORDER"),
                             borderwidth=1, font=dict(size=11, color=_get("TEXT_PRIMARY"))),
        hoverlabel    = dict(bgcolor=_get("BG_CARD"), font_size=12,
                             font_family="Inter, sans-serif",
                             bordercolor=_get("BORDER")),
    )


# ── CSS builder ───────────────────────────────────────────────────────────────
def _build_css() -> str:
    p   = PRIMARY
    pd  = PRIMARY_DARK
    s   = SUCCESS
    w   = WARNING
    d   = DANGER

    bg      = _get("BG_PAGE")
    card    = _get("BG_CARD")
    sidebar = _get("BG_SIDEBAR")
    tp      = _get("TEXT_PRIMARY")
    ts      = _get("TEXT_SECONDARY")
    tm      = _get("TEXT_MUTED")
    tsi     = _get("TEXT_SIDEBAR")
    border  = _get("BORDER")
    grid    = _get("GRID")
    shadow  = _get("SHADOW")
    sh      = _get("SHADOW_HOVER")
    inp     = _get("INPUT_BG")
    hover   = _get("HOVER_OVERLAY")

    is_dark = st.session_state.get("theme", "light") == "dark"

    success_bg = "#0D2818" if is_dark else "#F0FDF4"
    success_tx = "#4ADE80" if is_dark else "#166534"
    warning_bg = "#2D1B00" if is_dark else "#FFFBEB"
    warning_tx = "#FCD34D" if is_dark else "#92400E"
    error_bg   = "#2D0D0D" if is_dark else "#FEF2F2"
    error_tx   = "#F87171" if is_dark else "#991B1B"
    info_bg    = "#0D1B3E" if is_dark else "#EFF6FF"
    info_tx    = "#93C5FD" if is_dark else "#1E3A8A"

    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

html, body, [class*="css"] {{
    font-family: 'Inter', system-ui, -apple-system, sans-serif !important;
    transition: background-color 0.3s ease, color 0.3s ease;
}}

.stApp {{
    background-color: {bg} !important;
}}

#MainMenu, footer, header {{ visibility: hidden; }}
.stDeployButton {{ display: none; }}

.block-container {{
    padding: 1.5rem 2rem 3rem 2rem !important;
    max-width: 1400px !important;
}}

/* ── Sidebar ── */
[data-testid="stSidebar"] {{
    background-color: {sidebar} !important;
    border-right: 1px solid rgba(255,255,255,0.06) !important;
    transition: background-color 0.3s ease;
}}
[data-testid="stSidebar"] * {{ color: {tsi} !important; }}
[data-testid="stSidebar"] .stSelectbox label,
[data-testid="stSidebar"] .stMultiSelect label,
[data-testid="stSidebar"] .stDateInput label,
[data-testid="stSidebar"] .stSlider label {{
    color: {tm} !important; font-size:0.72rem !important;
    font-weight:600 !important; text-transform:uppercase !important;
    letter-spacing:0.06em !important;
}}
[data-testid="stSidebarNav"] a {{
    color: {tsi} !important; border-radius: 8px !important;
    padding: 0.4rem 0.75rem !important; transition: background 0.15s ease;
}}
[data-testid="stSidebarNav"] a:hover {{
    background: rgba(255,255,255,0.08) !important; color: #fff !important;
}}
[data-testid="stSidebarNav"] [aria-current="page"] {{
    background: {p} !important; color: #fff !important; font-weight: 600 !important;
}}

/* ── Metric cards ── */
[data-testid="stMetric"] {{
    background: {card} !important;
    border: 1px solid {border} !important;
    border-radius: {RADIUS} !important;
    padding: 1.1rem 1.25rem !important;
    box-shadow: {shadow} !important;
    transition: box-shadow 0.2s ease, transform 0.2s ease, background 0.3s ease;
}}
[data-testid="stMetric"]:hover {{
    box-shadow: {sh} !important; transform: translateY(-2px);
}}
[data-testid="stMetricLabel"] {{
    font-size:0.72rem !important; font-weight:600 !important;
    text-transform:uppercase !important; letter-spacing:0.06em !important;
    color:{ts} !important;
}}
[data-testid="stMetricValue"] {{
    font-size:1.6rem !important; font-weight:700 !important;
    color:{tp} !important; line-height:1.2 !important;
}}
[data-testid="stMetricDelta"] {{ font-size:0.78rem !important; font-weight:500 !important; }}

/* ── Buttons ── */
.stButton > button {{
    border-radius: 8px !important; font-weight:600 !important;
    font-size:0.85rem !important; letter-spacing:0.01em !important;
    transition: all 0.2s ease !important; border:none !important;
    padding:0.55rem 1.2rem !important;
}}
.stButton > button[kind="primary"] {{
    background: {p} !important; color:#fff !important;
}}
.stButton > button[kind="primary"]:hover {{
    background: {pd} !important;
    box-shadow: 0 4px 12px rgba(37,99,235,0.4) !important;
    transform: translateY(-1px) !important;
}}
.stButton > button[kind="secondary"] {{
    background: {card} !important; color:{tp} !important;
    border: 1px solid {border} !important;
}}
.stButton > button[kind="secondary"]:hover {{
    border-color: {p} !important; color:{p} !important;
}}
.stDownloadButton > button {{
    background:{card} !important; color:{p} !important;
    border:1.5px solid {p} !important; border-radius:8px !important;
    font-weight:600 !important; font-size:0.82rem !important;
    transition:all 0.2s ease !important;
}}
.stDownloadButton > button:hover {{
    background:{p} !important; color:#fff !important;
}}

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] {{
    background:{card} !important; border-radius:{RADIUS} !important;
    padding:0.3rem !important; border:1px solid {border} !important; gap:0.2rem !important;
}}
.stTabs [data-baseweb="tab"] {{
    border-radius:8px !important; font-weight:500 !important;
    font-size:0.85rem !important; color:{ts} !important;
    padding:0.45rem 1rem !important; transition:all 0.15s ease !important;
    background:transparent !important;
}}
.stTabs [aria-selected="true"] {{
    background:{p} !important; color:#fff !important; font-weight:600 !important;
}}

/* ── Inputs ── */
.stSelectbox > div > div,
.stMultiSelect > div > div {{
    background:{inp} !important; border-radius:8px !important;
    border:1px solid {border} !important; font-size:0.88rem !important;
    color:{tp} !important;
}}
.stSelectbox label, .stMultiSelect label,
.stSlider label, .stDateInput label,
.stRadio label, .stFileUploader label,
.stTextInput label, .stNumberInput label {{
    font-size:0.78rem !important; font-weight:600 !important;
    text-transform:uppercase !important; letter-spacing:0.05em !important;
    color:{ts} !important; margin-bottom:0.2rem !important;
}}
.stTextInput input, .stNumberInput input {{
    background:{inp} !important; color:{tp} !important;
    border:1px solid {border} !important; border-radius:8px !important;
}}
.stDateInput input {{
    background:{inp} !important; color:{tp} !important;
}}

/* ── Dataframe ── */
[data-testid="stDataFrame"] {{
    border-radius:{RADIUS} !important; overflow:hidden !important;
    border:1px solid {border} !important; box-shadow:{shadow} !important;
}}
.dvn-scroller {{ background:{card} !important; }}

/* ── Expander ── */
[data-testid="stExpander"] {{
    background:{card} !important; border:1px solid {border} !important;
    border-radius:{RADIUS} !important; box-shadow:{shadow} !important;
    transition: background 0.3s ease;
}}
[data-testid="stExpander"] summary {{
    font-weight:600 !important; font-size:0.88rem !important; color:{tp} !important;
}}

/* ── Alerts ── */
.stAlert {{ border-radius:8px !important; font-size:0.88rem !important; border-left-width:4px !important; }}
[data-testid="stSuccess"] {{ background:{success_bg} !important; border-color:{s} !important; color:{success_tx} !important; }}
[data-testid="stWarning"] {{ background:{warning_bg} !important; border-color:{w} !important; color:{warning_tx} !important; }}
[data-testid="stError"]   {{ background:{error_bg}   !important; border-color:{d} !important; color:{error_tx}   !important; }}
[data-testid="stInfo"]    {{ background:{info_bg}    !important; border-color:{p} !important; color:{info_tx}    !important; }}

/* ── Typography ── */
hr {{ border:none !important; border-top:1px solid {border} !important; margin:1.25rem 0 !important; }}
h1 {{ font-size:1.65rem !important; font-weight:700 !important; color:{tp} !important; letter-spacing:-0.02em !important; line-height:1.2 !important; }}
h2 {{ font-size:1.1rem !important;  font-weight:600 !important; color:{tp} !important; letter-spacing:-0.01em !important; }}
h3 {{ font-size:0.95rem !important; font-weight:600 !important; color:{tp} !important; }}
p, li {{ color:{tp} !important; font-size:0.88rem !important; line-height:1.6 !important; }}
[data-testid="stCaptionContainer"] p {{ color:{tm} !important; font-size:0.8rem !important; }}
[data-testid="stMarkdownContainer"] p {{ color:{tp} !important; }}

/* ── File uploader ── */
[data-testid="stFileUploader"] {{
    background:{card} !important; border:2px dashed {border} !important;
    border-radius:{RADIUS} !important; transition:border-color 0.2s ease !important;
}}
[data-testid="stFileUploader"]:hover {{ border-color:{p} !important; }}

/* ── Scrollbar ── */
::-webkit-scrollbar {{ width:6px; height:6px; }}
::-webkit-scrollbar-track {{ background:{bg}; }}
::-webkit-scrollbar-thumb {{ background:{border}; border-radius:99px; }}
::-webkit-scrollbar-thumb:hover {{ background:{ts}; }}

/* ── Multiselect tags ── */
[data-testid="stMultiSelect"] span[data-baseweb="tag"] {{
    background:{p}22 !important; color:{p} !important;
    border:1px solid {p}44 !important; border-radius:99px !important;
}}

/* ── Radio pills ── */
.stRadio > div {{ gap:0.5rem !important; }}
.stRadio [data-testid="stWidgetLabel"] {{
    font-size:0.78rem !important; font-weight:600 !important;
    text-transform:uppercase !important; letter-spacing:0.05em !important; color:{ts} !important;
}}

/* ── Page link ── */
[data-testid="stPageLink"] a {{
    color:{p} !important; font-weight:600 !important;
    font-size:0.82rem !important; text-decoration:none !important;
}}
[data-testid="stPageLink"] a:hover {{ text-decoration:underline !important; }}
</style>
"""


# ── Public API ────────────────────────────────────────────────────────────────

def apply_theme() -> None:
    """Inject CSS — call once at top of every page."""
    if "theme" not in st.session_state:
        st.session_state["theme"] = "light"
    st.markdown(_build_css(), unsafe_allow_html=True)


def render_sidebar_brand() -> None:
    tsi = _get("TEXT_SIDEBAR")
    tm  = _get("TEXT_MUTED")

    st.sidebar.markdown(f"""
    <div style="padding:0.5rem 0 1rem 0;border-bottom:1px solid rgba(255,255,255,0.08);
                margin-bottom:1rem;">
        <div style="font-size:1.4rem;font-weight:800;color:#fff;letter-spacing:-0.02em;">
            🏥 MediTrack
        </div>
        <div style="font-size:0.72rem;color:{tm};font-weight:500;margin-top:0.15rem;
                    text-transform:uppercase;letter-spacing:0.08em;">
            Analytics Dashboard
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Theme toggle ──────────────────────────────────────────────────────────
    is_dark = st.session_state.get("theme", "light") == "dark"
    icon    = "☀️ Light Mode" if is_dark else "🌙 Dark Mode"

    if st.sidebar.button(icon, use_container_width=True, key="theme_toggle"):
        st.session_state["theme"] = "light" if is_dark else "dark"
        st.rerun()

    st.sidebar.markdown("<br>", unsafe_allow_html=True)


def sidebar_filters(df):
    import streamlit as st
    import pandas as pd

    # ── Sidebar Title ─────────────────────────────
    st.sidebar.title("📊 Filters")

    # ── City Filter ───────────────────────────────
    cities = st.sidebar.multiselect(
        "Select City",
        options=sorted(df["city"].dropna().unique()),
        default=sorted(df["city"].dropna().unique())
    )

    # ── Department Filter ─────────────────────────
    departments = st.sidebar.multiselect(
        "Select Department",
        options=sorted(df["department"].dropna().unique()),
        default=sorted(df["department"].dropna().unique())
    )

    # ── Date Filter ───────────────────────────────
    df["appointment_date"] = pd.to_datetime(df["appointment_date"])

    min_date = df["appointment_date"].min().date()
    max_date = df["appointment_date"].max().date()

    date_range = st.sidebar.date_input(
        "Select Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )

    # ── Apply Filters ─────────────────────────────
    filtered_df = df.copy()

    if cities:
        filtered_df = filtered_df[filtered_df["city"].isin(cities)]

    if departments:
        filtered_df = filtered_df[filtered_df["department"].isin(departments)]

    if len(date_range) == 2:
        filtered_df = filtered_df[
            (filtered_df["appointment_date"].dt.date >= date_range[0]) &
            (filtered_df["appointment_date"].dt.date <= date_range[1])
        ]

    # ── Info Box ──────────────────────────────────
    st.sidebar.markdown("---")
    st.sidebar.success(f"Showing {len(filtered_df):,} records")

    return filtered_df


def kpi_row(total_rev, total_appts, noshow_rate, avg_fee,
            prev_rev=None, prev_appts=None, prev_ns=None, prev_fee=None):
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("💰 Total Revenue",   f"Rs. {total_rev:,.0f}",
              delta=f"Rs. {total_rev-prev_rev:,.0f}" if prev_rev else None)
    c2.metric("📅 Appointments",    f"{total_appts:,}",
              delta=f"{total_appts-prev_appts:,}" if prev_appts else None)
    c3.metric("⚠️ No-show Rate",    f"{noshow_rate:.1f}%",
              delta=f"{noshow_rate-prev_ns:.1f}%" if prev_ns else None,
              delta_color="inverse")
    c4.metric("💊 Avg Fee",         f"Rs. {avg_fee:,.0f}",
              delta=f"Rs. {avg_fee-prev_fee:,.0f}" if prev_fee else None)


def page_header(title: str, subtitle: str = "", icon: str = "") -> None:
    tp = _get("TEXT_PRIMARY")
    ts = _get("TEXT_SECONDARY")
    bd = _get("BORDER")
    st.markdown(f"""
    <div style="margin-bottom:1.5rem;padding-bottom:1rem;border-bottom:1px solid {bd};">
        <h1 style="margin:0;font-size:1.6rem;font-weight:700;color:{tp}!important;
                   letter-spacing:-0.02em;">
            {icon + " " if icon else ""}{title}
        </h1>
        {"" if not subtitle else f'<p style="color:{ts};font-size:0.88rem;margin:0.3rem 0 0 0;">{subtitle}</p>'}
    </div>
    """, unsafe_allow_html=True)


def section_header(title: str, subtitle: str = "", icon: str = "") -> str:
    tp = _get("TEXT_PRIMARY")
    ts = _get("TEXT_SECONDARY")
    sub = f'<p style="color:{ts};font-size:0.82rem;margin:0.15rem 0 0 0;">{subtitle}</p>' if subtitle else ""
    return f"""
    <div style="margin-bottom:1rem;">
        <h2 style="margin:0;font-size:1rem;font-weight:700;color:{tp};letter-spacing:-0.01em;">
            {icon + " " if icon else ""}{title}
        </h2>{sub}
    </div>
    """


def card(content: str, padding: str = "1.25rem 1.5rem") -> str:
    bc = _get("BG_CARD")
    bd = _get("BORDER")
    sh = _get("SHADOW")
    return f"""
    <div style="background:{bc};border:1px solid {bd};border-radius:{RADIUS};
                padding:{padding};box-shadow:{sh};margin-bottom:0.75rem;">
        {content}
    </div>"""


def stat_card(icon: str, label: str, value: str,
              delta: str = "", delta_positive: bool = True,
              accent: str = PRIMARY) -> str:
    bc  = _get("BG_CARD")
    bd  = _get("BORDER")
    sh  = _get("SHADOW")
    tp  = _get("TEXT_PRIMARY")
    ts  = _get("TEXT_SECONDARY")
    dc  = SUCCESS if delta_positive else DANGER
    dh  = f'<div style="font-size:0.75rem;font-weight:500;color:{dc};margin-top:0.2rem;">{"▲" if delta_positive else "▼"} {delta}</div>' if delta else ""
    return f"""
    <div style="background:{bc};border:1px solid {bd};border-radius:{RADIUS};
                padding:1.1rem 1.25rem;box-shadow:{sh};border-left:4px solid {accent};">
        <div style="font-size:1.3rem;margin-bottom:0.35rem;">{icon}</div>
        <div style="font-size:0.68rem;font-weight:600;text-transform:uppercase;
                    letter-spacing:0.07em;color:{ts};margin-bottom:0.2rem;">{label}</div>
        <div style="font-size:1.5rem;font-weight:700;color:{tp};line-height:1.1;">{value}</div>
        {dh}
    </div>"""


def badge(text: str, color: str = PRIMARY) -> str:
    return f"""<span style="display:inline-block;background:{color}18;color:{color};
        border:1px solid {color}40;border-radius:99px;padding:0.15rem 0.6rem;
        font-size:0.72rem;font-weight:600;letter-spacing:0.03em;">{text}</span>"""


def risk_badge(pct: float) -> str:
    if pct >= 40: return badge("🔴 High Risk",   DANGER)
    if pct >= 20: return badge("🟡 Medium Risk",  WARNING)
    return             badge("🟢 Low Risk",    SUCCESS)

def render_theme_toggle():
    import streamlit as st
    
    if "theme" not in st.session_state:
        st.session_state.theme = "light"

    if st.button("Change theme"):
        st.session_state.theme = "dark" if st.session_state.theme == "light" else "light"
