"""
Arbetsmarknadsbarometern — Streamlit-dashboard baserad på Arbetsförmedlingens
historiska annonsdata 2021–2026.

Datakälla: data/historik_kvartal.parquet (huvudaggregat per kvartal × SSYK × kommun)
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ----------------------------------------------------------------------------
# KONFIG
# ----------------------------------------------------------------------------

DATA_PATH = Path(__file__).parent / "data" / "historik_kvartal.parquet"
SSYK_HIERARCHY_PATH = Path(__file__).parent / "data" / "ssyk_hierarchy.json"

ACCENT = "#C8553D"        # tegelrött — accentfärg
INK = "#1A1A1A"           # nästan-svart för text
PAPER = "#FBFAF7"         # off-white bakgrund
MUTED = "#8B8680"         # nedtonad text
GRID = "#E8E5DF"          # subtila linjer

# SSYK-nivåer — namnen som visas i UI
SSYK_LEVELS = {
    1: "Huvudområde",
    2: "Område",
    3: "Yrkesgrupp",
    4: "Yrke",
}

st.set_page_config(
    page_title="Arbetsmarknadsbarometern",
    page_icon="◐",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------------------------------------------------------
# STIL — editorial, refined, inspirerat av DN Insikt / FT Visual
# ----------------------------------------------------------------------------

st.markdown(
    f"""
    <style>
    /* Importera typografi */
    @import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,700&family=Inter+Tight:wght@400;500;600&display=swap');

    :root {{
        --accent: {ACCENT};
        --ink: {INK};
        --paper: {PAPER};
        --muted: {MUTED};
        --grid: {GRID};
    }}

    /* Bas */
    .stApp {{
        background: var(--paper);
        color: var(--ink);
    }}

    html, body, [class*="css"] {{
        font-family: 'Inter Tight', -apple-system, system-ui, sans-serif;
    }}

    /* Rubriker */
    h1, h2, h3 {{
        font-family: 'Fraunces', Georgia, serif;
        font-weight: 500;
        letter-spacing: -0.01em;
        color: var(--ink);
    }}

    h1 {{
        font-size: 2.6rem;
        line-height: 1.1;
        margin-bottom: 0.2rem;
    }}

    h2 {{
        font-size: 1.5rem;
        margin-top: 1.5rem;
        font-weight: 500;
    }}

    h3 {{
        font-size: 1.1rem;
        font-weight: 600;
        margin-top: 1.2rem;
    }}

    /* Hjältesektion */
    .hero-tagline {{
        font-family: 'Fraunces', Georgia, serif;
        font-style: italic;
        font-size: 1.15rem;
        color: var(--muted);
        margin-bottom: 1.5rem;
        letter-spacing: 0.01em;
    }}

    .hero-divider {{
        border: 0;
        border-top: 2px solid var(--ink);
        margin: 0.5rem 0 1.8rem 0;
        width: 80px;
    }}

    /* KPI-kort */
    [data-testid="stMetric"] {{
        background: transparent;
        border-left: 3px solid var(--accent);
        padding: 0.3rem 0 0.3rem 1rem;
    }}

    [data-testid="stMetricLabel"] {{
        font-size: 0.78rem !important;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--muted) !important;
        font-weight: 500;
    }}

    [data-testid="stMetricValue"] {{
        font-family: 'Fraunces', Georgia, serif !important;
        font-size: 2.3rem !important;
        font-weight: 500 !important;
        color: var(--ink) !important;
        line-height: 1.1 !important;
    }}

    [data-testid="stMetricDelta"] {{
        font-size: 0.85rem !important;
    }}

    /* Sidofält */
    [data-testid="stSidebar"] {{
        background: #F4F1EB;
        border-right: 1px solid var(--grid);
    }}

    [data-testid="stSidebar"] h2 {{
        font-size: 1rem;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        font-family: 'Inter Tight', sans-serif;
        font-weight: 600;
        color: var(--muted);
        margin-top: 1rem;
    }}

    /* Tabbar */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 2rem;
        border-bottom: 1px solid var(--grid);
    }}

    .stTabs [data-baseweb="tab"] {{
        background: transparent;
        font-family: 'Inter Tight', sans-serif;
        font-weight: 500;
        font-size: 0.95rem;
        color: var(--muted);
        padding: 0.6rem 0;
    }}

    .stTabs [aria-selected="true"] {{
        color: var(--ink) !important;
        border-bottom: 2px solid var(--accent) !important;
    }}

    /* Subtila lådor för sektioner */
    .insight-box {{
        background: #FFFFFF;
        border: 1px solid var(--grid);
        border-left: 3px solid var(--accent);
        padding: 1rem 1.2rem;
        margin: 1rem 0;
        font-size: 0.93rem;
        line-height: 1.5;
    }}

    .footnote {{
        font-size: 0.78rem;
        color: var(--muted);
        font-style: italic;
        margin-top: 0.5rem;
    }}

    /* Dölj Streamlits default-element */
    #MainMenu {{visibility: hidden;}}
    footer {{visibility: hidden;}}
    header {{visibility: hidden;}}
    </style>
    """,
    unsafe_allow_html=True,
)


# ----------------------------------------------------------------------------
# DATA-INLÄSNING
# ----------------------------------------------------------------------------

@st.cache_data(show_spinner="Laddar arbetsmarknadsdata…")
def load_data() -> pd.DataFrame:
    if not DATA_PATH.exists():
        st.error(f"Hittar inte datafilen: {DATA_PATH}")
        st.stop()
    df = pd.read_parquet(DATA_PATH)
    # Filtrera bort de svaga ytterkanterna (för få annonser för meningsfull analys)
    df = df[df["quarter"].between("2021-Q1", "2026-Q1")].copy()
    df["quarter"] = pd.Categorical(df["quarter"], ordered=True,
                                    categories=sorted(df["quarter"].unique()))
    return df


@st.cache_data
def load_ssyk_hierarchy() -> dict | None:
    """Laddar SSYK-hierarkin från JSON om filen finns. Returnerar None annars
    så att appen kan falla tillbaka till bara nivå 4."""
    if not SSYK_HIERARCHY_PATH.exists():
        return None
    with SSYK_HIERARCHY_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def ssyk_at_level(code: str, level: int) -> str:
    """Returnerar prefixet av en 4-siffrig SSYK-kod för given nivå (1-4)."""
    if not isinstance(code, str) or not code.isdigit():
        return code
    return code[:level]


def add_level_columns(df: pd.DataFrame, hierarchy: dict | None) -> pd.DataFrame:
    """Lägger till kolumner för varje SSYK-nivå (kod + label) baserat på prefix.
    Modifierar inte input — returnerar en utökad copy."""
    out = df.copy()
    if hierarchy is None:
        # Fallback: bara nivå 4 finns. Skapa "tomma" kolumner för andra nivåer
        # så att övrig kod inte kraschar.
        out["ssyk_lvl_4"] = out["ssyk"]
        out["ssyk_lvl_4_label"] = out["ssyk_label"]
        for lvl in (1, 2, 3):
            out[f"ssyk_lvl_{lvl}"] = out["ssyk"].apply(
                lambda c: ssyk_at_level(c, lvl) if isinstance(c, str) else c
            )
            out[f"ssyk_lvl_{lvl}_label"] = out[f"ssyk_lvl_{lvl}"]  # ingen label tillgänglig
        return out

    by_code = hierarchy.get("by_code", {})
    for lvl in (1, 2, 3, 4):
        out[f"ssyk_lvl_{lvl}"] = out["ssyk"].apply(
            lambda c: ssyk_at_level(c, lvl) if isinstance(c, str) else c
        )
        out[f"ssyk_lvl_{lvl}_label"] = out[f"ssyk_lvl_{lvl}"].apply(
            lambda code: by_code.get(code, {}).get("label", code) if code else code
        )
    # Säkerställ att nivå 4-labeln alltid kommer från datan (även om hierarkin missar)
    mask = out["ssyk_lvl_4_label"] == out["ssyk_lvl_4"]
    out.loc[mask, "ssyk_lvl_4_label"] = out.loc[mask, "ssyk_label"]
    return out


def format_number(n: int | float) -> str:
    """Svensk tusenseparator med mellanslag."""
    return f"{int(n):,}".replace(",", "\u00A0")


def make_plotly_layout(fig: go.Figure, height: int = 400, showlegend: bool = True) -> go.Figure:
    """Konsekvent editorial styling för alla grafer."""
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=20, b=10),
        paper_bgcolor=PAPER,
        plot_bgcolor=PAPER,
        font=dict(family="Inter Tight, sans-serif", color=INK, size=12),
        showlegend=showlegend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            font=dict(size=11),
            bgcolor="rgba(0,0,0,0)",
        ),
        hoverlabel=dict(
            bgcolor="white",
            font_family="Inter Tight, sans-serif",
            font_color=INK,
            bordercolor=INK,
        ),
        xaxis=dict(
            showgrid=False,
            zeroline=False,
            showline=True,
            linecolor=GRID,
            tickcolor=GRID,
            tickfont=dict(size=11, color=MUTED),
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor=GRID,
            zeroline=False,
            tickfont=dict(size=11, color=MUTED),
        ),
    )
    return fig


# ----------------------------------------------------------------------------
# LADDA DATA
# ----------------------------------------------------------------------------

df = load_data()
ssyk_hierarchy = load_ssyk_hierarchy()
df = add_level_columns(df, ssyk_hierarchy)
hierarchy_available = ssyk_hierarchy is not None

# ----------------------------------------------------------------------------
# HEADER
# ----------------------------------------------------------------------------

col_title, col_meta = st.columns([3, 1])
with col_title:
    st.markdown("# Arbetsmarknadsbarometern")
    st.markdown(
        '<p class="hero-tagline">Fem år av jobbannonser, kvartal för kvartal — från sommaren 2021 till våren 2026.</p>',
        unsafe_allow_html=True,
    )
    st.markdown('<hr class="hero-divider">', unsafe_allow_html=True)

with col_meta:
    n_ads = int(df["antal_annonser"].sum())
    n_quarters = df["quarter"].nunique()
    st.markdown(
        f"""
        <div style="text-align: right; font-size: 0.85rem; color: {MUTED}; margin-top: 1.5rem;">
        <span style="font-family: 'Fraunces', serif; font-size: 1.4rem; color: {INK};">{format_number(n_ads)}</span><br>
        annonser · {n_quarters} kvartal
        </div>
        """,
        unsafe_allow_html=True,
    )

# ----------------------------------------------------------------------------
# SIDOFÄLT — globala filter
# ----------------------------------------------------------------------------

with st.sidebar:
    st.markdown("## Filter")

    quarters_sorted = sorted(df["quarter"].cat.categories)
    period = st.select_slider(
        "Tidsperiod",
        options=quarters_sorted,
        value=(quarters_sorted[0], quarters_sorted[-1]),
    )

    all_regions = ["Hela Sverige"] + sorted(
        [r for r in df["region"].unique() if r not in ("okänd", "Ospecificerad arbetsort")]
    )
    region_sel = st.multiselect("Region", all_regions, default=["Hela Sverige"])

    # SSYK-nivå-väljare. Standard är nivå 4 (yrkesgrupp) som tidigare.
    if hierarchy_available:
        ssyk_level = st.radio(
            "Yrkesnivå",
            options=[1, 2, 3, 4],
            format_func=lambda lvl: f"{SSYK_LEVELS[lvl]} (nivå {lvl})",
            index=3,
            help="Aggregeringsnivå för yrkesindelning. Lägre nivå = bredare grupper.",
            horizontal=False,
        )
    else:
        ssyk_level = 4
        st.caption(
            f"<span style='color:{MUTED}; font-size:0.78rem;'>"
            f"SSYK-hierarki saknas. Kör <code>fetch_ssyk_taxonomy.py</code> "
            f"för att aktivera nivåval.</span>",
            unsafe_allow_html=True,
        )

    # Yrkesfilter — baserat på vald nivå
    yrke_col = f"ssyk_lvl_{ssyk_level}_label"
    yrke_by_volume = (
        df.groupby(yrke_col, observed=True)["antal_annonser"]
        .sum()
        .sort_values(ascending=False)
        .index.tolist()
    )
    all_yrken_option = f"Alla ({SSYK_LEVELS[ssyk_level].lower()})"
    yrke_options = [all_yrken_option] + yrke_by_volume
    yrke_sel = st.multiselect(
        f"Yrke ({SSYK_LEVELS[ssyk_level].lower()})",
        yrke_options,
        default=[all_yrken_option],
        help=f"Visar yrken på vald SSYK-nivå. Lämna 'Alla' valt för att se hela arbetsmarknaden.",
    )

    all_emp = sorted([e for e in df["employment_type"].unique() if e != "okänd"])
    emp_sel = st.multiselect("Anställningsform", all_emp, default=all_emp)

    st.markdown("---")
    st.markdown(
        f"""
        <div style="font-size: 0.75rem; color: {MUTED}; line-height: 1.5;">
        <strong>Källa:</strong> Arbetsförmedlingens öppna data,
        Historiska platsannonser (berikade 2021–2024, råa 2025–2026).<br><br>
        <strong>Mått:</strong> Antal publicerade annonser. Notera att en annons
        kan motsvara flera vakanser.<br><br>
        <strong>Cut-off:</strong> 2026-Q1 är delvis pågående.
        </div>
        """,
        unsafe_allow_html=True,
    )

# Tillämpa filter
filtered = df[
    (df["quarter"] >= period[0]) & (df["quarter"] <= period[1])
].copy()

if "Hela Sverige" not in region_sel and region_sel:
    filtered = filtered[filtered["region"].isin(region_sel)]

# Yrkesfilter — på vald nivå
yrke_filter_active = bool(yrke_sel) and all_yrken_option not in yrke_sel
if yrke_filter_active:
    filtered = filtered[filtered[yrke_col].isin(yrke_sel)]

if emp_sel:
    filtered = filtered[filtered["employment_type"].isin(emp_sel)]


# ----------------------------------------------------------------------------
# VYER
# ----------------------------------------------------------------------------

tab_overview, tab_yrke, tab_jamfor = st.tabs(
    ["Översikt", "Yrkesutforskaren", "Jämför"]
)

# ============================================================================
# VY 1: ÖVERSIKT
# ============================================================================

with tab_overview:
    # KPI-rad
    total_ads = int(filtered["antal_annonser"].sum())
    total_vac = int(filtered["antal_vakanser"].sum())
    n_yrken = filtered[yrke_col].nunique()
    n_kommuner = filtered[filtered["municipality"] != "okänd"]["municipality"].nunique()

    # Jämför med föregående period av samma längd
    n_quarters_in_period = filtered["quarter"].nunique()
    all_quarters_sorted = sorted(df["quarter"].cat.categories)
    period_start_idx = all_quarters_sorted.index(period[0])
    prev_start_idx = max(0, period_start_idx - n_quarters_in_period)
    prev_end_idx = period_start_idx - 1

    if prev_end_idx >= 0:
        prev_quarters = all_quarters_sorted[prev_start_idx:prev_end_idx + 1]
        prev_filtered = df[df["quarter"].isin(prev_quarters)]
        if "Hela Sverige" not in region_sel and region_sel:
            prev_filtered = prev_filtered[prev_filtered["region"].isin(region_sel)]
        if emp_sel:
            prev_filtered = prev_filtered[prev_filtered["employment_type"].isin(emp_sel)]
        prev_total = int(prev_filtered["antal_annonser"].sum())
        if prev_total > 0:
            delta_pct = 100 * (total_ads - prev_total) / prev_total
            delta_str = f"{delta_pct:+.1f}% mot föreg. period"
        else:
            delta_str = None
    else:
        delta_str = None

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.metric("Annonser", format_number(total_ads), delta=delta_str)
    with k2:
        st.metric("Vakanser", format_number(total_vac))
    with k3:
        st.metric(f"{SSYK_LEVELS[ssyk_level]}", format_number(n_yrken))
    with k4:
        st.metric("Kommuner", format_number(n_kommuner))

    st.markdown("")
    st.markdown("## Annonsvolym över tid")

    # Tidsserie
    trend = (
        filtered.groupby("quarter", observed=True)["antal_annonser"]
        .sum()
        .reset_index()
    )
    trend["quarter_str"] = trend["quarter"].astype(str)

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=trend["quarter_str"],
        y=trend["antal_annonser"],
        mode="lines+markers",
        line=dict(color=ACCENT, width=2.5, shape="spline", smoothing=0.3),
        marker=dict(size=7, color=ACCENT, line=dict(color=PAPER, width=2)),
        fill="tozeroy",
        fillcolor=f"rgba(200, 85, 61, 0.08)",
        hovertemplate="<b>%{x}</b><br>%{y:,.0f} annonser<extra></extra>",
        name="Antal annonser",
    ))
    fig = make_plotly_layout(fig, height=380, showlegend=False)
    fig.update_yaxes(title="", separatethousands=True)
    fig.update_xaxes(title="")
    st.plotly_chart(fig, use_container_width=True)

    # Två kolumner — yrkesområden och regioner
    st.markdown("## Var ligger tyngdpunkten?")
    col_left, col_right = st.columns(2)

    with col_left:
        # Anpassa innehållet baserat på antal filtrerade yrken:
        # - Inget filter eller många yrken → visa topp-yrken på vald nivå
        # - Ett enda yrke → visa kommuner istället (mer informativt)
        n_yrken_filtered = filtered[yrke_col].nunique()
        if yrke_filter_active and n_yrken_filtered <= 3:
            st.markdown("### Kommuner")
            top_kommuner_overview = (
                filtered[filtered["municipality"] != "okänd"]
                .groupby("municipality", observed=True)["antal_annonser"]
                .sum()
                .sort_values(ascending=True)
                .tail(15)
            )
            fig = go.Figure(go.Bar(
                x=top_kommuner_overview.values,
                y=top_kommuner_overview.index,
                orientation="h",
                marker=dict(color=ACCENT, opacity=0.85),
                hovertemplate="<b>%{y}</b><br>%{x:,.0f} annonser<extra></extra>",
            ))
            fig = make_plotly_layout(fig, height=500, showlegend=False)
            fig.update_xaxes(separatethousands=True, title="")
            fig.update_yaxes(title="", tickfont=dict(size=11))
            st.plotly_chart(fig, use_container_width=True)
        else:
            level_label = SSYK_LEVELS[ssyk_level]
            # På nivå 1 finns bara ~10 grupper — visa alla. Annars topp 15.
            n_show = 15 if ssyk_level > 1 else None
            st.markdown(f"### {level_label}")
            top_yrken = (
                filtered.groupby(yrke_col, observed=True)["antal_annonser"]
                .sum()
                .sort_values(ascending=True)
            )
            if n_show:
                top_yrken = top_yrken.tail(n_show)
            fig = go.Figure(go.Bar(
                x=top_yrken.values,
                y=top_yrken.index,
                orientation="h",
                marker=dict(color=ACCENT, opacity=0.85),
                hovertemplate="<b>%{y}</b><br>%{x:,.0f} annonser<extra></extra>",
            ))
            fig = make_plotly_layout(fig, height=500, showlegend=False)
            fig.update_xaxes(separatethousands=True, title="")
            fig.update_yaxes(title="", tickfont=dict(size=11))
            st.plotly_chart(fig, use_container_width=True)

    with col_right:
        st.markdown("### Regioner")
        regions = (
            filtered[~filtered["region"].isin(["okänd", "Ospecificerad arbetsort"])]
            .groupby("region", observed=True)["antal_annonser"]
            .sum()
            .sort_values(ascending=True)
        )
        fig = go.Figure(go.Bar(
            x=regions.values,
            y=regions.index,
            orientation="h",
            marker=dict(color=INK, opacity=0.85),
            hovertemplate="<b>%{y}</b><br>%{x:,.0f} annonser<extra></extra>",
        ))
        fig = make_plotly_layout(fig, height=500, showlegend=False)
        fig.update_xaxes(separatethousands=True, title="")
        fig.update_yaxes(title="", tickfont=dict(size=11))
        st.plotly_chart(fig, use_container_width=True)

    # Anställningsform och arbetstid
    st.markdown("## Villkor")
    col_e, col_w = st.columns(2)

    with col_e:
        st.markdown("### Anställningsform")
        emp = (
            filtered[filtered["employment_type"] != "okänd"]
            .groupby("employment_type", observed=True)["antal_annonser"]
            .sum()
            .sort_values(ascending=False)
        )
        fig = go.Figure(go.Bar(
            x=emp.index,
            y=emp.values,
            marker=dict(color=ACCENT, opacity=0.85),
            hovertemplate="<b>%{x}</b><br>%{y:,.0f} annonser<extra></extra>",
        ))
        fig = make_plotly_layout(fig, height=300, showlegend=False)
        fig.update_xaxes(title="")
        fig.update_yaxes(separatethousands=True, title="")
        st.plotly_chart(fig, use_container_width=True)

    with col_w:
        st.markdown("### Arbetstid")
        # Bara heltid/deltid är robust för jämförelse
        ht = filtered[filtered["working_hours_type"].isin(["Heltid", "Deltid"])]
        hours = (
            ht.groupby("working_hours_type", observed=True)["antal_annonser"]
            .sum()
            .sort_values(ascending=False)
        )
        fig = go.Figure(go.Bar(
            x=hours.index,
            y=hours.values,
            marker=dict(color=INK, opacity=0.85),
            hovertemplate="<b>%{x}</b><br>%{y:,.0f} annonser<extra></extra>",
        ))
        fig = make_plotly_layout(fig, height=300, showlegend=False)
        fig.update_xaxes(title="")
        fig.update_yaxes(separatethousands=True, title="")
        st.plotly_chart(fig, use_container_width=True)

# ============================================================================
# VY 2: YRKESUTFORSKAREN
# ============================================================================

with tab_yrke:
    st.markdown("## Yrkesutforskaren")
    st.markdown(
        '<p style="color:#8B8680; margin-top:-0.5rem;">Välj en yrkesgrupp för djupare analys. '
        'Filtrera ytterligare på region för att zooma in på en specifik del av landet.</p>',
        unsafe_allow_html=True,
    )

    yrke_code_col = f"ssyk_lvl_{ssyk_level}"
    yrke_label_col = f"ssyk_lvl_{ssyk_level}_label"

    yrke_options_df = (
        filtered.groupby([yrke_code_col, yrke_label_col], observed=True)["antal_annonser"]
        .sum()
        .sort_values(ascending=False)
        .reset_index()
    )
    yrke_options_df["display"] = yrke_options_df.apply(
        lambda r: f"{r[yrke_label_col]}  ({format_number(r['antal_annonser'])} ann.)",
        axis=1,
    )

    if len(yrke_options_df) == 0:
        st.warning("Inga yrken matchar nuvarande filter. Justera filtren i sidofältet.")
        st.stop()

    # Två kolumner: yrkesväljare + lokal regionväljare för drill-down
    col_y, col_r = st.columns([2, 1])
    with col_y:
        selected_display = st.selectbox(
            SSYK_LEVELS[ssyk_level],
            options=yrke_options_df["display"].tolist(),
            index=0,
        )
    with col_r:
        local_regions = ["Hela urvalet"] + sorted([
            r for r in filtered["region"].unique()
            if r not in ("okänd", "Ospecificerad arbetsort")
        ])
        local_region = st.selectbox(
            "Region (drill-down)",
            options=local_regions,
            index=0,
            help="Filtrera ytterligare på region inom det valda yrket.",
        )

    selected_idx = yrke_options_df[yrke_options_df["display"] == selected_display].iloc[0]
    selected_code = selected_idx[yrke_code_col]
    selected_label = selected_idx[yrke_label_col]

    yrke_df = filtered[filtered[yrke_code_col] == selected_code]

    # Tillämpa drill-down om vald
    if local_region != "Hela urvalet":
        yrke_df = yrke_df[yrke_df["region"] == local_region]

    # Header med kontext
    context_label = selected_label
    if local_region != "Hela urvalet":
        context_label = f"{selected_label} · {local_region}"

    st.markdown(f"### {context_label}")
    st.markdown(f"<span style='color:{MUTED}; font-size:0.85rem;'>SSYK-kod {selected_code} · nivå {ssyk_level}</span>",
                unsafe_allow_html=True)

    if len(yrke_df) == 0:
        st.info(f"Inga annonser för {selected_label} i {local_region} med nuvarande filter.")
        st.stop()

    # KPI-rad för det valda yrket
    y_ads = int(yrke_df["antal_annonser"].sum())
    y_vac = int(yrke_df["antal_vakanser"].sum())
    avg_per_q = y_ads / max(yrke_df["quarter"].nunique(), 1)

    # Marknadsandel — räknas mot hela det globalt filtrerade urvalet (inte mot regionen)
    total_all = filtered["antal_annonser"].sum()
    share = 100 * y_ads / total_all if total_all > 0 else 0
    share_label = "Andel av urvalet"

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Annonser i perioden", format_number(y_ads))
    k2.metric("Vakanser", format_number(y_vac))
    k3.metric("Snitt/kvartal", format_number(int(avg_per_q)))
    k4.metric(share_label, f"{share:.1f}%")

    # Trend för yrket
    st.markdown("### Utveckling över tid")
    trend = yrke_df.groupby("quarter", observed=True)["antal_annonser"].sum().reset_index()
    trend["quarter_str"] = trend["quarter"].astype(str)

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=trend["quarter_str"], y=trend["antal_annonser"],
        mode="lines+markers",
        line=dict(color=ACCENT, width=2.5),
        marker=dict(size=7, color=ACCENT, line=dict(color=PAPER, width=2)),
        fill="tozeroy",
        fillcolor=f"rgba(200, 85, 61, 0.08)",
        hovertemplate="<b>%{x}</b><br>%{y:,.0f} annonser<extra></extra>",
    ))
    fig = make_plotly_layout(fig, height=320, showlegend=False)
    fig.update_yaxes(separatethousands=True, title="")
    fig.update_xaxes(title="")
    st.plotly_chart(fig, use_container_width=True)

    # Geografisk fördelning
    st.markdown("### Geografisk fördelning")
    col_map_left, col_map_right = st.columns([2, 1])

    with col_map_left:
        regions = (
            yrke_df[~yrke_df["region"].isin(["okänd", "Ospecificerad arbetsort"])]
            .groupby("region", observed=True)["antal_annonser"]
            .sum()
            .sort_values(ascending=True)
        )
        fig = go.Figure(go.Bar(
            x=regions.values, y=regions.index,
            orientation="h",
            marker=dict(color=ACCENT, opacity=0.85),
            hovertemplate="<b>%{y}</b><br>%{x:,.0f} annonser<extra></extra>",
        ))
        fig = make_plotly_layout(fig, height=520, showlegend=False)
        fig.update_xaxes(separatethousands=True, title="")
        fig.update_yaxes(title="", tickfont=dict(size=11))
        st.plotly_chart(fig, use_container_width=True)

    with col_map_right:
        st.markdown("**Topp 10 kommuner**")
        top_kommuner = (
            yrke_df[yrke_df["municipality"] != "okänd"]
            .groupby("municipality", observed=True)["antal_annonser"]
            .sum()
            .sort_values(ascending=False)
            .head(10)
        )
        for kommun, n in top_kommuner.items():
            st.markdown(
                f"<div style='display:flex; justify-content:space-between; padding:0.3rem 0; "
                f"border-bottom:1px solid {GRID}; font-size:0.9rem;'>"
                f"<span>{kommun}</span><span style='color:{MUTED};'>{format_number(int(n))}</span>"
                f"</div>",
                unsafe_allow_html=True,
            )

# ============================================================================
# VY 3: JÄMFÖR
# ============================================================================

with tab_jamfor:
    st.markdown(f"## Jämför {SSYK_LEVELS[ssyk_level].lower()}")

    # Hämta tillgängliga yrken — om globalt yrkesfilter är aktivt, använd det.
    # Annars topp-50 globalt.
    if yrke_filter_active:
        yrke_opts = (
            filtered.groupby(yrke_col, observed=True)["antal_annonser"]
            .sum()
            .sort_values(ascending=False)
            .index.tolist()
        )
        n_in_filter = len(yrke_opts)
        st.markdown(
            f'<p style="color:{MUTED}; margin-top:-0.5rem;">'
            f'Jämför yrken från ditt nuvarande urval ({n_in_filter} st). '
            f'För att jämföra fler — välj "Alla" i sidofältets yrkesfilter.'
            f'</p>',
            unsafe_allow_html=True,
        )
        if n_in_filter < 2:
            st.info(
                "Du har bara valt ett yrke i sidofältet. Lägg till fler yrken där "
                "för att kunna jämföra, eller välj 'Alla' för att jämföra "
                "fritt bland alla på vald nivå."
            )
            st.stop()
    else:
        # På nivå 1 finns bara ~10 alternativ — visa alla. Annars topp 50.
        top_n = 50 if ssyk_level > 1 else 20
        yrke_opts = (
            filtered.groupby(yrke_col, observed=True)["antal_annonser"]
            .sum()
            .sort_values(ascending=False)
            .head(top_n)
            .index.tolist()
        )
        st.markdown(
            f'<p style="color:{MUTED}; margin-top:-0.5rem;">'
            f'Välj upp till fem för sida-vid-sida-analys. '
            f'Listan visar de vanligaste på vald SSYK-nivå.'
            f'</p>',
            unsafe_allow_html=True,
        )

    default_selected = yrke_opts[:min(3, len(yrke_opts))]

    selected = st.multiselect(
        f"{SSYK_LEVELS[ssyk_level]} att jämföra",
        options=yrke_opts,
        default=default_selected,
        max_selections=5,
    )

    if selected:
        comp = filtered[filtered[yrke_col].isin(selected)]
        trend = (
            comp.groupby(["quarter", yrke_col], observed=True)["antal_annonser"]
            .sum()
            .reset_index()
        )
        trend["quarter_str"] = trend["quarter"].astype(str)

        # Färgpalett — varierad men sober
        palette = [ACCENT, INK, "#3D5A6C", "#7A8B5C", "#A0826D"]

        fig = go.Figure()
        for i, yrke in enumerate(selected):
            d = trend[trend[yrke_col] == yrke]
            fig.add_trace(go.Scatter(
                x=d["quarter_str"], y=d["antal_annonser"],
                mode="lines+markers",
                name=yrke,
                line=dict(color=palette[i % len(palette)], width=2.2),
                marker=dict(size=6, line=dict(color=PAPER, width=1.5)),
                hovertemplate=f"<b>{yrke}</b><br>%{{x}}: %{{y:,.0f}}<extra></extra>",
            ))
        fig = make_plotly_layout(fig, height=440, showlegend=True)
        fig.update_yaxes(separatethousands=True, title="")
        fig.update_xaxes(title="")
        st.plotly_chart(fig, use_container_width=True)

        # Tabell med summering
        st.markdown("### Sammanfattning")
        summary = (
            comp.groupby(yrke_col, observed=True)
            .agg(
                annonser=("antal_annonser", "sum"),
                vakanser=("antal_vakanser", "sum"),
                kvartal_med_data=("quarter", "nunique"),
            )
            .sort_values("annonser", ascending=False)
            .reset_index()
        )
        summary.columns = [SSYK_LEVELS[ssyk_level], "Annonser", "Vakanser", "Kvartal med data"]
        st.dataframe(
            summary.style.format({"Annonser": "{:,}", "Vakanser": "{:,}"})
            .set_properties(**{"font-family": "Inter Tight"}),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("Välj minst ett yrke ovan för att se jämförelse.")


# ----------------------------------------------------------------------------
# FOOTER
# ----------------------------------------------------------------------------

st.markdown("---")
st.markdown(
    f"""
    <div style="font-size: 0.78rem; color: {MUTED}; line-height: 1.5; padding: 1rem 0;">
    Arbetsmarknadsbarometern · byggd på öppna data från Arbetsförmedlingens platsbank ·
    <a href="https://data.arbetsformedlingen.se/" style="color: {MUTED};">data.arbetsformedlingen.se</a>
    </div>
    """,
    unsafe_allow_html=True,
)
