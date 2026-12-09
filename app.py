import io
import re
import urllib.parse

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

st.set_page_config(
    page_title="Smart Lab — Mekanika Fluida & Perpindahan Panas",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

DEFAULT_SHEET_URL = (
    "https://docs.google.com/spreadsheets/d/"
    "1WtZzNoRbFieGRijHyLtDKBjFnxPu56XXmb1_nt034dA/edit?usp=drivesdk"
)

G_DEFAULT = 9.81
SIGMA_SB = 5.670374419e-8


# ==============================================================================
# IKON SVG & GAYA ANTARMUKA
# ==============================================================================
def get_svg_icon(name: str, color: str = "currentColor", size: int = 24) -> str:
    icons = {
        "brand": (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" style="display:block;flex-shrink:0;">'
            f'<rect x="3" y="3" width="18" height="18" rx="4"/>'
            f'<path d="M7 14l3-3 3 2 4-5"/>'
            f'<circle cx="17" cy="8" r="1.5" fill="{color}"/></svg>'
        ),
        "fluida": (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" style="display:block;flex-shrink:0;">'
            f'<path d="M12 2.69l5.66 5.66a8 8 0 1 1-11.31 0z"/></svg>'
        ),
        "panas": (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" style="display:block;flex-shrink:0;">'
            f'<path d="M14 14.76V3.5a2.5 2.5 0 0 0-5 0v11.26a4.5 4.5 0 1 0 5 0z"/>'
            f'<circle cx="11.5" cy="17.5" r="1.5" fill="{color}"/></svg>'
        ),
        "database": (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" style="display:block;flex-shrink:0;">'
            f'<ellipse cx="12" cy="5" rx="9" ry="3"/>'
            f'<path d="M3 5v14c0 1.66 4.03 3 9 3s9-1.34 9-3V5"/>'
            f'<path d="M3 12c0 1.66 4.03 3 9 3s9-1.34 9-3"/></svg>'
        ),
    }
    return icons.get(name, icons["brand"])


def inject_custom_ui_styles() -> None:
    st.markdown(
        """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

:root {
    --bg-canvas: #F8FAFC;
    --bg-surface: #FFFFFF;
    --bg-subtle: #F1F5F9;
    --text-primary: #0F172A;
    --text-secondary: #334155;
    --text-muted: #475569;
    --border-color: #CBD5E1;
    --accent-primary: #1D4ED8;
    --accent-primary-hover: #1E40AF;
    --accent-soft: #EFF6FF;
    --shadow-sm: 0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04);
    --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);
    --radius-md: 12px;
    --radius-lg: 16px;
}

html, body, .stApp, [data-testid="stAppViewContainer"] {
    background-color: var(--bg-canvas) !important;
    color: var(--text-primary) !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    font-size: 16px !important;
    line-height: 1.6 !important;
    overflow-x: hidden !important;
    scroll-behavior: smooth;
}

.block-container {
    max-width: 1280px !important;
    padding-top: 1.5rem !important;
    padding-bottom: 3.5rem !important;
    padding-left: 2rem !important;
    padding-right: 2rem !important;
}

h1, h2, h3, h4, [data-testid="stMetricValue"] {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
    color: var(--text-primary) !important;
    letter-spacing: -0.02em !important;
}

h1 {
    font-size: clamp(1.75rem, 3vw, 2.3rem) !important;
    font-weight: 800 !important;
    line-height: 1.2 !important;
    margin-bottom: 0.5rem !important;
}

h2 {
    font-size: clamp(1.2rem, 2vw, 1.5rem) !important;
    font-weight: 700 !important;
    line-height: 1.3 !important;
    margin-top: 0.25rem !important;
    margin-bottom: 0.75rem !important;
}

h3 {
    font-size: 1.1rem !important;
    font-weight: 700 !important;
    line-height: 1.4 !important;
}

p, li, label,
[data-testid="stMarkdownContainer"] p,
[data-testid="stWidgetLabel"] p {
    font-family: 'Inter', sans-serif !important;
    font-size: 0.98rem !important;
    line-height: 1.6 !important;
    color: var(--text-secondary) !important;
}

.sms-navbar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    background: var(--bg-surface);
    border: 1px solid var(--border-color);
    border-radius: var(--radius-lg);
    padding: 0.75rem 1.25rem;
    margin-bottom: 1.25rem;
    box-shadow: var(--shadow-sm);
}

.sms-nav-brand {
    display: inline-flex;
    align-items: center;
    gap: 0.6rem;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-weight: 800;
    font-size: 1.05rem;
    color: var(--text-primary);
}

.sms-nav-links {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.35rem;
}

.sms-nav-link {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-height: 38px;
    padding: 0.4rem 0.9rem;
    border-radius: 10px;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 0.92rem;
    font-weight: 600;
    color: var(--text-secondary) !important;
    text-decoration: none !important;
    border: 1px solid transparent;
    transition: all 0.18s ease;
}

.sms-nav-link:hover {
    background: var(--accent-soft);
    color: var(--accent-primary) !important;
    border-color: #BFDBFE;
}

.sms-anchor {
    scroll-margin-top: 1.25rem;
}

.sms-hero {
    background: var(--bg-surface);
    border: 1px solid var(--border-color);
    border-radius: var(--radius-lg);
    padding: 1.65rem 2rem;
    margin-bottom: 1.5rem;
    box-shadow: var(--shadow-sm);
}

.sms-hero-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    padding: 0.3rem 0.85rem;
    border-radius: 999px;
    background: var(--accent-soft);
    color: var(--accent-primary);
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 0.85rem;
    font-weight: 700;
    margin-bottom: 0.65rem;
}

.sms-readable-text {
    max-width: 72ch;
    font-size: 0.98rem;
    line-height: 1.65;
    color: var(--text-secondary);
    margin: 0 0 0.9rem 0;
}

.sms-workflow-box {
    max-width: 72ch;
    padding-top: 0.85rem;
    border-top: 1px solid #E2E8F0;
}

.sms-workflow-title {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 0.98rem;
    font-weight: 700;
    color: var(--text-primary);
    margin-bottom: 0.3rem;
}

.sms-workflow-list {
    margin: 0;
    padding-left: 1.35rem;
    color: var(--text-secondary);
}

.sms-workflow-list li {
    margin-bottom: 0.2rem;
    font-size: 0.96rem;
    line-height: 1.55;
}

[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: var(--bg-surface) !important;
    border: 1px solid var(--border-color) !important;
    border-radius: var(--radius-lg) !important;
    padding: 1.25rem 1.5rem !important;
    box-shadow: var(--shadow-sm) !important;
}

[data-baseweb="input"],
[data-baseweb="select"] > div {
    min-height: 44px !important;
    border-radius: 10px !important;
    border-color: #94A3B8 !important;
    background-color: var(--bg-surface) !important;
    color: var(--text-primary) !important;
}

.stButton > button,
.stDownloadButton > button {
    min-height: 44px !important;
    padding: 0.55rem 1.15rem !important;
    border-radius: 10px !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-size: 0.96rem !important;
    font-weight: 700 !important;
    transition: all 0.18s ease !important;
}

.stButton > button[kind="primary"],
.stDownloadButton > button {
    background-color: var(--accent-primary) !important;
    color: #FFFFFF !important;
    border: 1px solid var(--accent-primary) !important;
}

.stButton > button[kind="primary"] p,
.stDownloadButton > button p {
    color: #FFFFFF !important;
}

.stButton > button[kind="secondary"] {
    background-color: var(--bg-surface) !important;
    color: var(--text-primary) !important;
    border: 1.5px solid #94A3B8 !important;
}

[data-testid="stMetric"] {
    background-color: var(--bg-surface) !important;
    border: 1px solid var(--border-color) !important;
    border-radius: var(--radius-md) !important;
    padding: 0.95rem 1.15rem !important;
    box-shadow: var(--shadow-sm) !important;
}

[data-testid="stMetricLabel"] p {
    font-size: 0.9rem !important;
    font-weight: 600 !important;
    color: var(--text-muted) !important;
}

[data-testid="stMetricValue"] {
    font-size: clamp(1.25rem, 2vw, 1.65rem) !important;
    font-weight: 800 !important;
    color: var(--text-primary) !important;
}

@media (max-width: 768px) {
    .block-container {
        padding-left: 1rem !important;
        padding-right: 1rem !important;
    }
    .sms-hero {
        padding: 1.25rem;
    }
}
</style>
""",
        unsafe_allow_html=True,
    )


# ==============================================================================
# SIFAT TERMOFISIKA FLUIDA (OTOMATIS BERDASARKAN TEMPERATUR)
# ==============================================================================
def water_props(temp_c: float) -> dict:
    """Mengembalikan rho (kg/m3), mu (Pa.s), nu (m2/s), k (W/m.K), cp (J/kg.K), Pr untuk air cair."""
    t = float(np.clip(temp_c, 1.0, 99.0))
    tk = t + 273.15
    rho = 1000.0 - ((t - 4.0) ** 2) / 180.0
    mu = 2.414e-5 * (10.0 ** (247.8 / (tk - 140.0)))
    nu = mu / rho
    k = 0.569 + 0.00185 * t - 7.5e-6 * (t**2)
    cp = 4184.0
    pr = (cp * mu) / k
    return {"rho": rho, "mu": mu, "nu": nu, "k": k, "cp": cp, "Pr": pr}


def hot_fluid_props(fluid_name: str, temp_c: float) -> dict:
    """Sifat termofisika fluida panas pada Heat Exchanger (Air, Ethylene Glycol, Methanol 25%)."""
    fname = str(fluid_name).strip().lower()
    if "ethylene" in fname or "eg" in fname:
        t = float(np.clip(temp_c, 10.0, 95.0))
        rho = 1114.0 - 0.65 * t
        mu = 0.016 * np.exp(-0.032 * (t - 25.0))
        k = 0.252 + 0.00015 * t
        cp = 2410.0 + 4.2 * t
        pr = (cp * mu) / k
        return {"rho": rho, "mu": mu, "nu": mu / rho, "k": k, "cp": cp, "Pr": pr}
    if "methanol" in fname:
        t = float(np.clip(temp_c, 10.0, 80.0))
        rho = 960.0 - 0.45 * t
        mu = 0.0016 * np.exp(-0.024 * (t - 25.0))
        k = 0.465 + 0.0008 * t
        cp = 3780.0 + 2.1 * t
        pr = (cp * mu) / k
        return {"rho": rho, "mu": mu, "nu": mu / rho, "k": k, "cp": cp, "Pr": pr}
    return water_props(temp_c)


def air_props(temp_c: float, p_atm_kpa: float = 101.325) -> dict:
    """Sifat termofisika udara kering pada tekanan atmosfer dan suhu T (°C)."""
    t = float(np.clip(temp_c, -20.0, 200.0))
    tk = t + 273.15
    rho = (p_atm_kpa * 1000.0) / (287.05 * tk)
    mu = 1.716e-5 * ((tk / 273.15) ** 1.5) * (383.55 / (tk + 110.4))
    nu = mu / rho
    k = 0.0241 + 7.5e-5 * t
    cp = 1006.0
    pr = (cp * mu) / k
    return {"rho": rho, "mu": mu, "nu": nu, "k": k, "cp": cp, "Pr": pr}


# ==============================================================================
# UTILITAS GOOGLE SHEETS & PEMBERSIHAN DATA
# ==============================================================================
def extract_spreadsheet_id(url: str) -> str:
    match = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", url.strip())
    if not match:
        raise ValueError("Link Google Spreadsheet tidak valid.")
    return match.group(1)


@st.cache_data(ttl=15, show_spinner=False)
def load_google_sheet(sheet_url: str, sheet_name: str) -> pd.DataFrame:
    spreadsheet_id = extract_spreadsheet_id(sheet_url)
    encoded_sheet = urllib.parse.quote(sheet_name)
    csv_url = (
        f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}"
        f"/gviz/tq?tqx=out:csv&sheet={encoded_sheet}"
    )
    df = pd.read_csv(csv_url)
    df.columns = [str(col).strip() for col in df.columns]
    df = df.dropna(how="all").reset_index(drop=True)
    return df


def sanitize_numeric_columns(df: pd.DataFrame, text_cols: set) -> pd.DataFrame:
    out = df.copy()
    out.columns = [str(c).strip() for c in out.columns]
    for col in out.columns:
        if col not in text_cols:
            if out[col].dtype == object:
                cleaned = out[col].astype(str).str.replace(",", ".", regex=False).str.strip()
                out[col] = pd.to_numeric(cleaned, errors="coerce")
            else:
                out[col] = pd.to_numeric(out[col], errors="coerce")
    if "No" not in out.columns:
        out.insert(0, "No", range(1, len(out) + 1))
    else:
        out["No"] = out["No"].fillna(pd.Series(range(1, len(out) + 1), index=out.index)).astype(int)
    return out


def style_plotly(fig: go.Figure, title: str, x_title: str, y_title: str, y2_title: str | None = None) -> go.Figure:
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(family="Plus Jakarta Sans, sans-serif", size=16, color="#0F172A"),
        ),
        font=dict(family="Inter, sans-serif", size=13, color="#0F172A"),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#F8FAFC",
        height=450,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.03,
            xanchor="left",
            x=0,
            font=dict(size=12, color="#0F172A"),
        ),
        margin=dict(l=24, r=24, t=85, b=40),
        xaxis=dict(
            title=dict(text=x_title, font=dict(size=13, color="#334155")),
            gridcolor="#E2E8F0",
            linecolor="#CBD5E1",
            automargin=True,
        ),
        yaxis=dict(
            title=dict(text=y_title, font=dict(size=13, color="#334155")),
            gridcolor="#E2E8F0",
            linecolor="#CBD5E1",
            automargin=True,
        ),
    )
    if y2_title:
        fig.update_layout(
            yaxis2=dict(
                title=dict(text=y2_title, font=dict(size=13, color="#1D4ED8")),
                overlaying="y",
                side="right",
                showgrid=False,
                automargin=True,
            )
        )
    return fig


# ==============================================================================
# DEFINISI 11 MODUL PRAKTIKUM (GENERATOR RANDOM, PARAMETER, KALKULASI, GRAFIK)
# ==============================================================================

# --- 1. MF1: VENTURI METER ---
def gen_mf1_venturi(seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    d1, d2 = 0.050, 0.025
    a1, a2 = np.pi * d1**2 / 4, np.pi * d2**2 / 4
    rpms = [1200, 1400, 1600, 1800, 2000, 2200, 2400, 2600]
    h_vals = np.round(np.linspace(0.045, 0.340, len(rpms)) * rng.uniform(0.95, 1.05, len(rpms)), 3)
    q_teori = a1 * a2 * np.sqrt(2 * G_DEFAULT * h_vals / (a1**2 - a2**2))
    cd = np.linspace(0.955, 0.980, len(rpms)) + rng.normal(0, 0.003, len(rpms))
    return pd.DataFrame({
        "No": range(1, len(rpms) + 1),
        "Kecepatan_Pompa_rpm": rpms,
        "Q_Orifice_m3s": np.round(q_teori * cd, 6),
        "Venturi_h_m": h_vals,
        "Temp_Air_C": np.round(26.5 + np.linspace(0, 1.4, len(rpms)) + rng.normal(0, 0.15, len(rpms)), 1),
    })


def params_mf1_venturi(prefix: str) -> dict:
    c1, c2, c3 = st.columns(3)
    with c1:
        d1 = st.number_input("Diameter Pipa Utama d₁ (m)", value=0.050, min_value=0.005, step=0.001, format="%.4f", key=f"{prefix}_d1")
    with c2:
        d2 = st.number_input("Diameter Throat d₂ (m)", value=0.025, min_value=0.002, step=0.001, format="%.4f", key=f"{prefix}_d2")
    with c3:
        g = st.number_input("Percepatan Gravitasi g (m/s²)", value=9.81, min_value=9.0, max_value=10.5, step=0.01, key=f"{prefix}_g")
    return {"d1": d1, "d2": d2, "g": g}


def calc_mf1_venturi(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    res = sanitize_numeric_columns(df, set())
    d1, d2, g = p["d1"], p["d2"], p["g"]
    a1 = np.pi * (d1**2) / 4.0
    a2 = np.pi * (d2**2) / 4.0
    denom = max(a1**2 - a2**2, 1e-12)
    h_clean = res["Venturi_h_m"].clip(lower=0.0)
    q_teori = a1 * a2 * np.sqrt((2.0 * g * h_clean) / denom)
    cd = np.where(q_teori > 0, res["Q_Orifice_m3s"] / q_teori, np.nan)
    v1 = res["Q_Orifice_m3s"] / a1
    v2 = res["Q_Orifice_m3s"] / a2
    nus = res["Temp_Air_C"].fillna(26.0).apply(lambda t: water_props(t)["nu"])
    re1 = (v1 * d1) / nus
    re2 = (v2 * d2) / nus

    res["Q_Teori_m3s"] = q_teori.round(6)
    res["Koefisien_cd"] = np.round(cd, 4)
    res["V1_ms"] = v1.round(4)
    res["V2_ms"] = v2.round(4)
    res["Bil_Reynolds_Re1"] = re1.round(0)
    res["Bil_Reynolds_Re2"] = re2.round(0)
    return res


def metrics_mf1_venturi(res: pd.DataFrame, p: dict) -> None:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Debit Aktual Maks", f"{res['Q_Orifice_m3s'].max():.6f} m³/s")
    c2.metric("Debit Teori Maks", f"{res['Q_Teori_m3s'].max():.6f} m³/s")
    c3.metric("Rata-rata Koefisien cd", f"{res['Koefisien_cd'].mean():.4f}")
    c4.metric("Reynolds Maks (Re₁)", f"{res['Bil_Reynolds_Re1'].max():,.0f}")


def charts_mf1_venturi(res: pd.DataFrame, p: dict) -> None:
    df_s = res.sort_values("Venturi_h_m")
    fig1 = go.Figure()
    fig1.add_trace(go.Scatter(
        x=df_s["Venturi_h_m"], y=df_s["Q_Orifice_m3s"],
        name="Q Aktual (Orifice)", mode="lines+markers",
        line=dict(color="#1D4ED8", width=2.8), marker=dict(size=8)
    ))
    fig1.add_trace(go.Scatter(
        x=df_s["Venturi_h_m"], y=df_s["Q_Teori_m3s"],
        name="Q Perhitungan (Teori)", mode="lines+markers",
        line=dict(color="#DC2626", width=2.5, dash="dash"), marker=dict(size=7)
    ))
    style_plotly(fig1, "Perbandingan Debit Aktual vs Teoritis terhadap Beda Tinggi Manometer (h)", "Beda Tinggi Manometer h (m)", "Debit Aliran Q (m³/s)")
    st.plotly_chart(fig1, use_container_width=True)

    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(
        x=df_s["Bil_Reynolds_Re1"], y=df_s["Koefisien_cd"],
        name="Koefisien Debit (cd)", mode="lines+markers",
        line=dict(color="#047857", width=2.8), marker=dict(size=8)
    ))
    style_plotly(fig2, "Hubungan Koefisien Debit (cd) terhadap Bilangan Reynolds (Re₁)", "Bilangan Reynolds (Re₁)", "Koefisien Debit (cd)")
    st.plotly_chart(fig2, use_container_width=True)


# --- 2. MF2A: RUGI-RUGI PIPA (VARIASI MATERIAL) ---
def gen_mf2_material(seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    mats = [("PVC", 2.0, 0.0254, 1.5e-6), ("Akrilik", 2.0, 0.024, 1.5e-6), ("Tembaga", 2.0, 0.022, 1.5e-6), ("Galvanis", 2.0, 0.0254, 1.5e-4)]
    wp = water_props(25.0)
    rows, no = [], 1
    for mat, L, D, eps in mats:
        A = np.pi * D**2 / 4
        for Q in [0.00035, 0.00055, 0.00075]:
            V = Q / A
            Re = wp["rho"] * V * D / wp["mu"]
            f = 1.0 / ((-1.8 * np.log10(((eps / D) / 3.7) ** 1.11 + 6.9 / Re)) ** 2)
            Hf = f * (L / D) * (V**2 / (2 * G_DEFAULT))
            dp_bar = (wp["rho"] * G_DEFAULT * Hf) / 1e5 * rng.uniform(0.97, 1.04)
            P1 = round(1.85 + Q * 450, 3)
            rows.append({"No": no, "Jenis_Pipa": mat, "Panjang_Pipa_m": L, "Diameter_Dalam_m": D, "Debit_m3s": round(Q, 6), "P1_bar": P1, "P2_bar": round(P1 - dp_bar, 4)})
            no += 1
    return pd.DataFrame(rows)


def params_mf2_material(prefix: str) -> dict:
    c1, c2, c3 = st.columns(3)
    with c1:
        t_air = st.number_input("Temperatur Air (°C)", value=25.0, min_value=5.0, max_value=90.0, step=0.5, key=f"{prefix}_t")
    with c2:
        eps_halus = st.number_input("Kekasaran ε Pipa Halus (mm)", value=0.0015, min_value=0.0, step=0.0005, format="%.4f", key=f"{prefix}_eh")
    with c3:
        eps_galv = st.number_input("Kekasaran ε Pipa Galvanis (mm)", value=0.1500, min_value=0.0, step=0.01, format="%.4f", key=f"{prefix}_eg")
    return {"temp": t_air, "eps_halus_m": eps_halus / 1000.0, "eps_galv_m": eps_galv / 1000.0}


def calc_mf2_material(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    res = sanitize_numeric_columns(df, {"Jenis_Pipa"})
    wp = water_props(p["temp"])
    rho, mu = wp["rho"], wp["mu"]

    A = np.pi * (res["Diameter_Dalam_m"] ** 2) / 4.0
    V = res["Debit_m3s"] / A
    Re = (rho * V * res["Diameter_Dalam_m"]) / mu

    def get_eps(mat_name: str) -> float:
        m = str(mat_name).lower()
        return p["eps_galv_m"] if ("galv" in m or "besi" in m or "baja" in m) else p["eps_halus_m"]

    eps_series = res["Jenis_Pipa"].apply(get_eps)
    rel_rough = eps_series / res["Diameter_Dalam_m"]
    f_turb = 1.0 / ((-1.8 * np.log10((rel_rough / 3.7) ** 1.11 + 6.9 / Re.clip(lower=1.0))) ** 2)
    f_lam = 64.0 / Re.clip(lower=1.0)
    f = np.where(Re < 2300.0, f_lam, f_turb)

    hf_teori = f * (res["Panjang_Pipa_m"] / res["Diameter_Dalam_m"]) * (V**2 / (2.0 * G_DEFAULT))
    dp_pa = (res["P1_bar"] - res["P2_bar"]) * 1e5
    hf_aktual = dp_pa / (rho * G_DEFAULT)

    res["Luas_Penampang_m2"] = A.round(6)
    res["Kecepatan_V_ms"] = V.round(4)
    res["Bil_Reynolds"] = Re.round(0)
    res["Faktor_Gesek_f"] = np.round(f, 5)
    res["Head_Loss_Mayor_Teori_m"] = hf_teori.round(4)
    res["Head_Loss_Mayor_Aktual_m"] = hf_aktual.round(4)
    return res


def metrics_mf2_material(res: pd.DataFrame, p: dict) -> None:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Kecepatan Maks", f"{res['Kecepatan_V_ms'].max():.3f} m/s")
    c2.metric("Reynolds Maks", f"{res['Bil_Reynolds'].max():,.0f}")
    c3.metric("Head Loss Aktual Maks", f"{res['Head_Loss_Mayor_Aktual_m'].max():.4f} m")
    c4.metric("Head Loss Teori Maks", f"{res['Head_Loss_Mayor_Teori_m'].max():.4f} m")


def charts_mf2_material(res: pd.DataFrame, p: dict) -> None:
    fig1 = go.Figure()
    palette = ["#1D4ED8", "#DC2626", "#047857", "#B45309", "#6D28D9"]
    for idx, (mat, grp) in enumerate(res.groupby("Jenis_Pipa", sort=False)):
        grp_s = grp.sort_values("Debit_m3s")
        clr = palette[idx % len(palette)]
        fig1.add_trace(go.Scatter(
            x=grp_s["Debit_m3s"], y=grp_s["Head_Loss_Mayor_Aktual_m"],
            name=f"{mat} (Aktual)", mode="lines+markers",
            line=dict(color=clr, width=2.6), marker=dict(size=7)
        ))
        fig1.add_trace(go.Scatter(
            x=grp_s["Debit_m3s"], y=grp_s["Head_Loss_Mayor_Teori_m"],
            name=f"{mat} (Teori)", mode="lines",
            line=dict(color=clr, width=1.8, dash="dot")
        ))
    style_plotly(fig1, "Head Loss Mayor (Hf) terhadap Debit Aliran Berdasarkan Material Pipa", "Debit Aliran Q (m³/s)", "Head Loss Mayor Hf (m)")
    st.plotly_chart(fig1, use_container_width=True)


# --- 3. MF2B: RUGI-RUGI PIPA (VARIASI BUKAAN KATUP) ---
def gen_mf2_katup(seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    wp = water_props(25.0)
    cases = [(15, 17.0, 0.00028), (30, 5.6, 0.00042), (45, 2.1, 0.00056), (60, 0.65, 0.00068), (75, 0.22, 0.00078)]
    rows, no = [], 1
    for mat, D, eps in [("PVC", 0.0254, 1.5e-6), ("Galvanis", 0.0254, 1.5e-4)]:
        A = np.pi * D**2 / 4
        for deg, Kl, Q in cases:
            V = Q / A
            Re = wp["rho"] * V * D / wp["mu"]
            f = 1.0 / ((-1.8 * np.log10(((eps / D) / 3.7) ** 1.11 + 6.9 / Re)) ** 2)
            H_tot = (f * (1.5 / D) + Kl) * (V**2 / (2 * G_DEFAULT))
            dp_bar = (wp["rho"] * G_DEFAULT * H_tot) / 1e5 * rng.uniform(0.97, 1.03)
            P1 = round(1.90 + (75 - deg) * 0.005, 3)
            rows.append({"No": no, "Jenis_Pipa": mat, "Bukaan_Katup_deg": deg, "Debit_m3s": Q, "P1_bar": P1, "P2_bar": round(P1 - dp_bar, 4)})
            no += 1
    return pd.DataFrame(rows)


def params_mf2_katup(prefix: str) -> dict:
    c1, c2, c3 = st.columns(3)
    with c1:
        L = st.number_input("Panjang Segmen Uji L (m)", value=1.50, min_value=0.1, step=0.1, key=f"{prefix}_L")
    with c2:
        D = st.number_input("Diameter Dalam Pipa D (m)", value=0.0254, min_value=0.005, step=0.001, format="%.4f", key=f"{prefix}_D")
    with c3:
        t_air = st.number_input("Temperatur Air (°C)", value=25.0, min_value=5.0, max_value=90.0, step=0.5, key=f"{prefix}_t")
    return {"L": L, "D": D, "temp": t_air}


def calc_mf2_katup(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    res = sanitize_numeric_columns(df, {"Jenis_Pipa"})
    wp = water_props(p["temp"])
    rho, mu = wp["rho"], wp["mu"]
    L, D = p["L"], p["D"]
    A = np.pi * (D**2) / 4.0

    V = res["Debit_m3s"] / A
    Re = (rho * V * D) / mu
    eps_s = res["Jenis_Pipa"].apply(lambda m: 1.5e-4 if "galv" in str(m).lower() else 1.5e-6)
    f = 1.0 / ((-1.8 * np.log10(((eps_s / D) / 3.7) ** 1.11 + 6.9 / Re.clip(lower=1.0))) ** 2)

    hv = (V**2) / (2.0 * G_DEFAULT)
    hf_mayor = f * (L / D) * hv
    hlt_aktual = ((res["P1_bar"] - res["P2_bar"]) * 1e5) / (rho * G_DEFAULT)
    hlm_aktual = (hlt_aktual - hf_mayor).clip(lower=0.0)
    kl_aktual = np.where(hv > 0, hlm_aktual / hv, np.nan)

    res["Kecepatan_V_ms"] = V.round(4)
    res["Bil_Reynolds"] = Re.round(0)
    res["Faktor_Gesek_f"] = np.round(f, 5)
    res["Head_Loss_Mayor_m"] = hf_mayor.round(4)
    res["Head_Loss_Minor_m"] = hlm_aktual.round(4)
    res["Head_Loss_Total_m"] = hlt_aktual.round(4)
    res["Koef_Losses_Kl"] = np.round(kl_aktual, 2)
    return res


def metrics_mf2_katup(res: pd.DataFrame, p: dict) -> None:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Head Loss Total Maks", f"{res['Head_Loss_Total_m'].max():.4f} m")
    c2.metric("Head Loss Minor Maks", f"{res['Head_Loss_Minor_m'].max():.4f} m")
    c3.metric("Koefisien Kl Maks", f"{res['Koef_Losses_Kl'].max():.2f}")
    c4.metric("Koefisien Kl Min", f"{res['Koef_Losses_Kl'].min():.2f}")


def charts_mf2_katup(res: pd.DataFrame, p: dict) -> None:
    fig1 = go.Figure()
    palette = ["#1D4ED8", "#DC2626", "#047857"]
    for idx, (mat, grp) in enumerate(res.groupby("Jenis_Pipa", sort=False)):
        grp_s = grp.sort_values("Bukaan_Katup_deg")
        clr = palette[idx % len(palette)]
        fig1.add_trace(go.Scatter(
            x=grp_s["Bukaan_Katup_deg"], y=grp_s["Head_Loss_Total_m"],
            name=f"{mat} — Total (hlt)", mode="lines+markers",
            line=dict(color=clr, width=2.8), marker=dict(size=8)
        ))
        fig1.add_trace(go.Scatter(
            x=grp_s["Bukaan_Katup_deg"], y=grp_s["Head_Loss_Minor_m"],
            name=f"{mat} — Minor (hlm)", mode="lines+markers",
            line=dict(color=clr, width=2, dash="dash"), marker=dict(size=6)
        ))
    style_plotly(fig1, "Pengaruh Sudut Bukaan Katup terhadap Head Loss Total & Minor", "Sudut Bukaan Katup (°)", "Head Loss (m)")
    st.plotly_chart(fig1, use_container_width=True)


# --- 4. MF3A: MESIN FAN (VENTURI NOZZLE) ---
def gen_mf3_venturi(seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows, no = [], 1
    for rpm in [500, 1000, 1500, 2000, 2500]:
        for celah in [2, 6, 10]:
            sc = (rpm / 1000.0) ** 2
            dp_v = round(0.032 * sc * ((celah / 6.0) ** 1.35) * rng.uniform(0.97, 1.03), 4)
            dp_s = round(0.085 * sc * (1.25 - 0.05 * celah) * rng.uniform(0.97, 1.03), 4)
            rows.append({
                "No": no,
                "Temp_C": round(27.0 + rpm * 0.0004, 1),
                "Delta_P_s43_kPa": dp_s,
                "Delta_P_venturi_kPa": dp_v,
                "Putaran_rpm": rpm,
                "Tegangan_V": round(45.0 + (rpm / 2500.0) * 175.0, 1),
                "Arus_A": round(0.45 + ((rpm / 2500.0) ** 1.6) * 2.4 + celah * 0.02, 2),
                "Celah_Keluaran_cm": celah,
            })
            no += 1
    return pd.DataFrame(rows)


def params_mf3_venturi(prefix: str) -> dict:
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        d4 = st.number_input("Diameter Pipa Utama d₄ (mm)", value=145.0, min_value=20.0, step=1.0, key=f"{prefix}_d4")
    with c2:
        ae = st.number_input("Koefisien Nozel (α·ε)", value=0.96, min_value=0.1, max_value=1.5, step=0.01, key=f"{prefix}_ae")
    with c3:
        d24 = st.number_input("Koefisien Gesek (δ₂₄)", value=0.15, min_value=0.0, max_value=2.0, step=0.01, key=f"{prefix}_d24")
    with c4:
        patm = st.number_input("Tekanan Atmosfer (kPa)", value=101.325, min_value=80.0, max_value=110.0, step=0.1, key=f"{prefix}_patm")
    return {"d4_m": d4 / 1000.0, "ae": ae, "d24": d24, "patm": patm}


def calc_mf3_venturi(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    res = sanitize_numeric_columns(df, set())
    a4 = np.pi * (p["d4_m"] ** 2) / 4.0
    props = res["Temp_C"].fillna(27.0).apply(lambda t: air_props(t, p["patm"]))
    rho = props.apply(lambda d: d["rho"])
    mu = props.apply(lambda d: d["mu"])

    dp_v_pa = res["Delta_P_venturi_kPa"].clip(lower=0.0) * 1000.0
    q_udara = 0.01 * p["ae"] * np.sqrt(dp_v_pa / rho)
    v4 = q_udara / a4
    re = (rho * p["d4_m"] * v4) / mu
    pd4_kpa = (0.5 * rho * (v4**2)) / 1000.0
    psf_kpa = res["Delta_P_s43_kPa"] + p["d24"] * pd4_kpa
    p_elec = res["Tegangan_V"] * res["Arus_A"]
    p_air = (psf_kpa * 1000.0) * q_udara
    eff = np.where(p_elec > 0, (p_air / p_elec) * 100.0, np.nan)

    res["Debit_Udara_Q_m3s"] = q_udara.round(5)
    res["Kecepatan_v4_ms"] = v4.round(3)
    res["Bil_Reynolds"] = re.round(0)
    res["Tekanan_Dinamik_pd4_kPa"] = pd4_kpa.round(4)
    res["Kenaikan_Statik_psf_kPa"] = psf_kpa.round(4)
    res["Daya_Listrik_W"] = p_elec.round(2)
    res["Efisiensi_Fan_pct"] = np.round(eff, 2)
    return res


def metrics_mf3_venturi(res: pd.DataFrame, p: dict) -> None:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Debit Udara Maks", f"{res['Debit_Udara_Q_m3s'].max():.4f} m³/s")
    c2.metric("Tekanan Statik Maks (psf)", f"{res['Kenaikan_Statik_psf_kPa'].max():.4f} kPa")
    c3.metric("Kecepatan Saluran Maks", f"{res['Kecepatan_v4_ms'].max():.2f} m/s")
    c4.metric("Efisiensi Maks", f"{res['Efisiensi_Fan_pct'].max():.2f} %")


def charts_mf3_venturi(res: pd.DataFrame, p: dict) -> None:
    fig1 = go.Figure()
    palette = ["#64748B", "#0284C7", "#047857", "#D97706", "#DC2626"]
    for idx, (rpm, grp) in enumerate(res.groupby("Putaran_rpm", sort=True)):
        grp_s = grp.sort_values("Debit_Udara_Q_m3s")
        fig1.add_trace(go.Scatter(
            x=grp_s["Debit_Udara_Q_m3s"], y=grp_s["Kenaikan_Statik_psf_kPa"],
            name=f"{int(rpm)} RPM", mode="lines+markers",
            line=dict(color=palette[idx % len(palette)], width=2.6), marker=dict(size=8)
        ))
    style_plotly(fig1, "Kurva Karakteristik Fan: Tekanan Statik (psf) vs Debit Udara (Q)", "Debit Udara Q (m³/s)", "Kenaikan Tekanan Statik psf (kPa)")
    st.plotly_chart(fig1, use_container_width=True)


# --- 5. MF3B: MESIN FAN (PITOT STATIC TUBE) ---
def gen_mf3_pitot(seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows, no = [], 1
    r_pipe = 4.75
    for rpm, katup in [(500, "Terbuka"), (1500, "Terbuka"), (2500, "Terbuka"), (2500, "No Valve")]:
        v_max = (rpm / 1000.0) * (7.2 if katup == "Terbuka" else 8.4)
        volt = round(46.0 + (rpm / 2500.0) * 174.0, 1)
        amp = round(0.48 + ((rpm / 2500.0) ** 1.6) * 2.5, 2)
        ps4 = round(0.065 * ((rpm / 1000.0) ** 2) * (1.0 if katup == "Terbuka" else 0.72), 4)
        for y_cm in [0, 1, 2, 3, 4, 5]:
            ratio = min(y_cm / r_pipe, 0.96)
            v_loc = v_max * ((1.0 - ratio) ** (1.0 / 7.0)) * rng.uniform(0.97, 1.03)
            dp_p = round(0.5 * 1.175 * (v_loc**2) / 1000.0, 4)
            rows.append({
                "No": no, "Temp_C": round(27.2 + rpm * 0.0003, 1), "P_s4_kPa": ps4,
                "Delta_P_pitot_kPa": dp_p, "Putaran_rpm": rpm, "Tegangan_V": volt,
                "Arus_A": amp, "Y_Pitot_cm": y_cm, "Kondisi_Katup": katup
            })
            no += 1
    return pd.DataFrame(rows)


def params_mf3_pitot(prefix: str) -> dict:
    c1, c2, c3 = st.columns(3)
    with c1:
        d_pitot = st.number_input("Diameter Pipa Pitot (mm)", value=95.0, min_value=20.0, step=1.0, key=f"{prefix}_dp")
    with c2:
        d24 = st.number_input("Koefisien Gesek (δ₂₄)", value=0.15, min_value=0.0, max_value=2.0, step=0.01, key=f"{prefix}_d24")
    with c3:
        patm = st.number_input("Tekanan Atmosfer (kPa)", value=101.325, min_value=80.0, max_value=110.0, step=0.1, key=f"{prefix}_patm")
    return {"d_m": d_pitot / 1000.0, "d24": d24, "patm": patm}


def calc_mf3_pitot(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    res = sanitize_numeric_columns(df, {"Kondisi_Katup"})
    props = res["Temp_C"].fillna(27.0).apply(lambda t: air_props(t, p["patm"]))
    rho = props.apply(lambda d: d["rho"])
    mu = props.apply(lambda d: d["mu"])

    dp_pa = res["Delta_P_pitot_kPa"].clip(lower=0.0) * 1000.0
    v_loc = np.sqrt((2.0 * dp_pa) / rho)
    pd4_kpa = (0.5 * rho * (v_loc**2)) / 1000.0
    psf_kpa = res["P_s4_kPa"] + p["d24"] * pd4_kpa
    re = (rho * p["d_m"] * v_loc) / mu

    res["Kecepatan_Udara_ms"] = v_loc.round(3)
    res["Tekanan_Dinamik_pd4_kPa"] = pd4_kpa.round(4)
    res["Kenaikan_Statik_psf_kPa"] = psf_kpa.round(4)
    res["Bil_Reynolds"] = re.round(0)
    return res


def metrics_mf3_pitot(res: pd.DataFrame, p: dict) -> None:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Kecepatan Puncak", f"{res['Kecepatan_Udara_ms'].max():.2f} m/s")
    c2.metric("Kecepatan Rata-rata", f"{res['Kecepatan_Udara_ms'].mean():.2f} m/s")
    c3.metric("Tekanan Statik Maks", f"{res['Kenaikan_Statik_psf_kPa'].max():.4f} kPa")
    c4.metric("Reynolds Puncak", f"{res['Bil_Reynolds'].max():,.0f}")


def charts_mf3_pitot(res: pd.DataFrame, p: dict) -> None:
    fig1 = go.Figure()
    palette = ["#64748B", "#0284C7", "#1D4ED8", "#DC2626", "#047857"]
    res_copy = res.copy()
    res_copy["Seri"] = res_copy["Putaran_rpm"].astype(int).astype(str) + " RPM (" + res_copy["Kondisi_Katup"].astype(str) + ")"
    for idx, (seri, grp) in enumerate(res_copy.groupby("Seri", sort=False)):
        grp_s = grp.sort_values("Y_Pitot_cm")
        fig1.add_trace(go.Scatter(
            x=grp_s["Y_Pitot_cm"], y=grp_s["Kecepatan_Udara_ms"],
            name=seri, mode="lines+markers",
            line=dict(color=palette[idx % len(palette)], width=2.6), marker=dict(size=8)
        ))
    style_plotly(fig1, "Profil Distribusi Kecepatan Aliran Udara dari Pusat ke Dinding Ducting", "Posisi Radial Pitot Y (cm)", "Kecepatan Udara v (m/s)")
    st.plotly_chart(fig1, use_container_width=True)


# --- 6. MF4: SALURAN TERBUKA (BENDUNG PERSEGI & SEGITIGA V) ---
def gen_mf4_saluran(seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows, no = [], 1
    B = 0.05
    for H in [0.015, 0.022, 0.030, 0.038, 0.046]:
        qt = (2.0 / 3.0) * np.sqrt(2 * G_DEFAULT) * B * (H**1.5)
        qn = qt * (0.62 + rng.uniform(-0.015, 0.015))
        vol = 15.0
        rows.append({"No": no, "Jenis_Bendung": "Persegi", "Lebar_B_m": B, "Setengah_Sudut_alfa_deg": 0.0, "Kenaikan_Air_H_m": H, "Volume_Tangki_L": vol, "Waktu_Isi_s": round((vol / 1000.0) / qn, 2)})
        no += 1
    alfa = 30.0
    for H in [0.025, 0.035, 0.045, 0.055, 0.065]:
        qt = (8.0 / 15.0) * np.sqrt(2 * G_DEFAULT) * (H**2.5) * np.tan(np.deg2rad(alfa))
        qn = qt * (0.59 + rng.uniform(-0.015, 0.015))
        vol = 10.0
        rows.append({"No": no, "Jenis_Bendung": "Segitiga_V", "Lebar_B_m": 0.0, "Setengah_Sudut_alfa_deg": alfa, "Kenaikan_Air_H_m": H, "Volume_Tangki_L": vol, "Waktu_Isi_s": round((vol / 1000.0) / qn, 2)})
        no += 1
    return pd.DataFrame(rows)


def params_mf4_saluran(prefix: str) -> dict:
    c1, c2 = st.columns(2)
    with c1:
        g = st.number_input("Percepatan Gravitasi g (m/s²)", value=9.81, min_value=9.0, max_value=10.5, step=0.01, key=f"{prefix}_g")
    with c2:
        jenis_filter = st.selectbox("Tampilkan Jenis Bendung", ["Semua", "Persegi", "Segitiga_V"], key=f"{prefix}_jf")
    return {"g": g, "jenis_filter": jenis_filter}


def calc_mf4_saluran(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    res = sanitize_numeric_columns(df, {"Jenis_Bendung"})
    if p["jenis_filter"] != "Semua":
        res = res[res["Jenis_Bendung"].str.lower() == p["jenis_filter"].lower()].copy()
    g = p["g"]
    q_nyata = np.where(res["Waktu_Isi_s"] > 0, (res["Volume_Tangki_L"] / 1000.0) / res["Waktu_Isi_s"], np.nan)

    def calc_qt(row) -> float:
        H = max(float(row["Kenaikan_Air_H_m"]), 0.0)
        jb = str(row["Jenis_Bendung"]).lower()
        if "segitiga" in jb or "v" in jb:
            alfa_rad = np.deg2rad(float(row["Setengah_Sudut_alfa_deg"]))
            return (8.0 / 15.0) * np.sqrt(2.0 * g) * (H**2.5) * np.tan(alfa_rad)
        B = float(row["Lebar_B_m"])
        return (2.0 / 3.0) * np.sqrt(2.0 * g) * B * (H**1.5)

    q_teori = res.apply(calc_qt, axis=1)
    cd = np.where(q_teori > 0, q_nyata / q_teori, np.nan)

    res["Q_Nyata_m3s"] = np.round(q_nyata, 6)
    res["Q_Teori_m3s"] = np.round(q_teori, 6)
    res["Koefisien_cd"] = np.round(cd, 4)
    return res


def metrics_mf4_saluran(res: pd.DataFrame, p: dict) -> None:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Debit Nyata Maks", f"{res['Q_Nyata_m3s'].max():.6f} m³/s")
    c2.metric("Debit Teori Maks", f"{res['Q_Teori_m3s'].max():.6f} m³/s")
    c3.metric("Rata-rata cd", f"{res['Koefisien_cd'].mean():.4f}")
    c4.metric("Tinggi Muka Air Maks", f"{res['Kenaikan_Air_H_m'].max():.3f} m")


def charts_mf4_saluran(res: pd.DataFrame, p: dict) -> None:
    fig1 = go.Figure()
    palette = ["#1D4ED8", "#047857"]
    for idx, (jb, grp) in enumerate(res.groupby("Jenis_Bendung", sort=False)):
        grp_s = grp.sort_values("Kenaikan_Air_H_m")
        clr = palette[idx % len(palette)]
        fig1.add_trace(go.Scatter(
            x=grp_s["Kenaikan_Air_H_m"], y=grp_s["Q_Nyata_m3s"],
            name=f"{jb} — Q Nyata", mode="lines+markers",
            line=dict(color=clr, width=2.8), marker=dict(size=8)
        ))
        fig1.add_trace(go.Scatter(
            x=grp_s["Kenaikan_Air_H_m"], y=grp_s["Q_Teori_m3s"],
            name=f"{jb} — Q Teori", mode="lines",
            line=dict(color=clr, width=2, dash="dash")
        ))
    style_plotly(fig1, "Kurva Kalibrasi Debit (Q) terhadap Kenaikan Muka Air (H)", "Kenaikan Muka Air H (m)", "Debit Aliran Q (m³/s)")
    st.plotly_chart(fig1, use_container_width=True)


# --- 7. PP1: KONDUKSI SATU DIMENSI PADA PELAT ---
def gen_pp1_konduksi(seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    w = np.arange(0, 16)
    t1 = np.round(28.0 + 42.0 * (1.0 - np.exp(-w / 4.2)) + rng.normal(0, 0.25, len(w)), 1)
    t2 = np.round(27.5 + 18.5 * (1.0 - np.exp(-w / 5.5)) + rng.normal(0, 0.20, len(w)), 1)
    return pd.DataFrame({
        "No": range(1, len(w) + 1),
        "Waktu_menit": w,
        "T1_C": t1,
        "T2_C": t2,
        "V_Volt": np.round(85.0 + rng.normal(0, 0.4, len(w)), 1),
        "I_Amp": np.round(0.42 + rng.normal(0, 0.006, len(w)), 3),
    })


def params_pp1_konduksi(prefix: str) -> dict:
    c1, c2, c3 = st.columns(3)
    with c1:
        panjang = st.number_input("Panjang Pelat P (m)", value=0.15, min_value=0.01, step=0.01, format="%.3f", key=f"{prefix}_P")
        lebar = st.number_input("Lebar Pelat L (m)", value=0.15, min_value=0.01, step=0.01, format="%.3f", key=f"{prefix}_L")
    with c2:
        dx = st.number_input("Tebal Pelat dx (m)", value=0.005, min_value=0.0005, step=0.0005, format="%.4f", key=f"{prefix}_dx")
        t_inf = st.number_input("Temperatur Sekitar T∞ (°C)", value=27.0, min_value=0.0, max_value=60.0, step=0.5, key=f"{prefix}_tinf")
    with c3:
        emis = st.number_input("Emisivitas Permukaan (ε)", value=0.92, min_value=0.05, max_value=1.0, step=0.01, key=f"{prefix}_eps")
        orientasi = st.selectbox("Orientasi Permukaan", ["Menghadap Atas", "Menghadap Bawah"], key=f"{prefix}_ori")
    return {"P": panjang, "L": lebar, "dx": dx, "t_inf": t_inf, "emis": emis, "orientasi": orientasi}


def calc_pp1_konduksi(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    res = sanitize_numeric_columns(df, set())
    As = p["P"] * p["L"]
    keliling = 2.0 * (p["P"] + p["L"])
    Lc = As / keliling
    t_inf = p["t_inf"]

    delta_t = (res["T1_C"] - res["T2_C"]).clip(lower=0.1)
    q_listrik = res["V_Volt"] * res["I_Amp"]

    h_list, q_conv_list, q_rad_list, q_kond_list, k_list = [], [], [], [], []
    for _, row in res.iterrows():
        ts = float(row["T2_C"])
        dt_surf = max(ts - t_inf, 0.01)
        tf = (ts + t_inf) / 2.0
        beta = 1.0 / (tf + 273.15)
        ap = air_props(tf)
        ra = (G_DEFAULT * beta * dt_surf * (Lc**3) / (ap["nu"] ** 2)) * ap["Pr"]
        if p["orientasi"] == "Menghadap Atas":
            nu_num = 0.54 * (ra**0.25) if ra <= 1e7 else 0.15 * (ra ** (1.0 / 3.0))
        else:
            nu_num = 0.27 * (ra**0.25)
        h = (nu_num * ap["k"]) / Lc
        q_conv = h * As * (ts - t_inf)
        q_rad = p["emis"] * As * SIGMA_SB * (((ts + 273.15) ** 4) - ((t_inf + 273.15) ** 4))
        q_kond = max(q_conv + q_rad, 0.0)
        dt_plate = max(float(row["T1_C"]) - ts, 0.1)
        k_val = (q_kond * p["dx"]) / (As * dt_plate)

        h_list.append(round(h, 3))
        q_conv_list.append(round(q_conv, 3))
        q_rad_list.append(round(q_rad, 3))
        q_kond_list.append(round(q_kond, 3))
        k_list.append(round(k_val, 4))

    res["Delta_T_C"] = (res["T1_C"] - res["T2_C"]).round(2)
    res["Daya_Heater_W"] = q_listrik.round(2)
    res["Koef_Konveksi_h_Wm2K"] = h_list
    res["Q_Konveksi_W"] = q_conv_list
    res["Q_Radiasi_W"] = q_rad_list
    res["Q_Konduksi_W"] = q_kond_list
    res["Konduktivitas_k_WmK"] = k_list
    return res


def metrics_pp1_konduksi(res: pd.DataFrame, p: dict) -> None:
    steady_tail = res.tail(max(1, min(3, len(res))))
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Suhu T₁ Akhir", f"{res['T1_C'].iloc[-1]:.1f} °C")
    c2.metric("Suhu T₂ Akhir", f"{res['T2_C'].iloc[-1]:.1f} °C")
    c3.metric("Q Konduksi Steady", f"{steady_tail['Q_Konduksi_W'].mean():.2f} W")
    c4.metric("Konduktivitas k (Steady)", f"{steady_tail['Konduktivitas_k_WmK'].mean():.4f} W/m·K")


def charts_pp1_konduksi(res: pd.DataFrame, p: dict) -> None:
    fig1 = go.Figure()
    fig1.add_trace(go.Scatter(x=res["Waktu_menit"], y=res["T1_C"], name="T₁ Sisi Panas (°C)", mode="lines+markers", line=dict(color="#DC2626", width=2.8)))
    fig1.add_trace(go.Scatter(x=res["Waktu_menit"], y=res["T2_C"], name="T₂ Sisi Dingin (°C)", mode="lines+markers", line=dict(color="#1D4ED8", width=2.8)))
    fig1.add_trace(go.Scatter(x=res["Waktu_menit"], y=res["Delta_T_C"], name="ΔT = T₁ - T₂ (°C)", mode="lines+markers", line=dict(color="#047857", width=2.2, dash="dash")))
    style_plotly(fig1, "Profil Perubahan Temperatur Pelat terhadap Waktu", "Waktu Pengamatan (menit)", "Temperatur (°C)")
    st.plotly_chart(fig1, use_container_width=True)

    fig2 = make_subplots(specs=[[{"secondary_y": True}]])
    fig2.add_trace(go.Scatter(x=res["Waktu_menit"], y=res["Q_Konduksi_W"], name="Q Konduksi (W)", mode="lines+markers", line=dict(color="#B45309", width=2.6)), secondary_y=False)
    fig2.add_trace(go.Scatter(x=res["Waktu_menit"], y=res["Konduktivitas_k_WmK"], name="Konduktivitas k (W/m·K)", mode="lines+markers", line=dict(color="#6D28D9", width=2.6)), secondary_y=True)
    style_plotly(fig2, "Laju Perpindahan Kalor (Q) & Konduktivitas Termal (k) terhadap Waktu", "Waktu Pengamatan (menit)", "Laju Kalor Q (W)", "Konduktivitas k (W/m·K)")
    st.plotly_chart(fig2, use_container_width=True)


# --- 8. PP2: KONVEKSI PADA HEAT EXCHANGER ---
def gen_pp2_he(seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n = 8
    idx = np.arange(n)
    th1 = np.round(78.5 - 7.5 * (1.0 - np.exp(-idx / 3.2)) + rng.normal(0, 0.15, n), 1)
    th2 = np.round(64.2 - 2.6 * (1.0 - np.exp(-idx / 3.2)) + rng.normal(0, 0.12, n), 1)
    tc1 = np.round(26.4 + 2.5 * (1.0 - np.exp(-idx / 3.5)) + rng.normal(0, 0.1, n), 1)
    tc2 = np.round(35.6 - 0.8 * (1.0 - np.exp(-idx / 3.5)) + rng.normal(0, 0.1, n), 1)
    return pd.DataFrame({
        "No": range(1, n + 1),
        "Fluida_Panas": ["Air"] * n,
        "T_Dinding_Inner_C": np.round((th1 + th2) / 2.0 - 4.5, 1),
        "T_Dinding_Annulus_C": np.round((tc1 + tc2) / 2.0 + 3.2, 1),
        "Th1_C": th1,
        "Th2_C": th2,
        "Flow_Hot_GPM": [1.20] * n,
        "Tc1_C": tc1,
        "Tc2_C": tc2,
        "Flow_Cold_GPM": [1.80] * n,
    })


def params_pp2_he(prefix: str) -> dict:
    c1, c2, c3 = st.columns(3)
    with c1:
        di = st.number_input("Diameter Dalam Pipa Dalam dᵢ (m)", value=0.0127, min_value=0.002, step=0.0005, format="%.4f", key=f"{prefix}_di")
        do = st.number_input("Diameter Luar Pipa Dalam dₒ (m)", value=0.0158, min_value=0.003, step=0.0005, format="%.4f", key=f"{prefix}_do")
    with c2:
        Di = st.number_input("Diameter Dalam Annulus Dᵢ (m)", value=0.0254, min_value=0.005, step=0.0005, format="%.4f", key=f"{prefix}_Di")
        L = st.number_input("Panjang Efektif HE L (m)", value=0.80, min_value=0.1, step=0.05, key=f"{prefix}_L")
    with c3:
        k_pipa = st.number_input("Konduktivitas Pipa k (W/m·K)", value=385.0, min_value=1.0, step=5.0, key=f"{prefix}_kp")
        arah = st.selectbox("Konfigurasi Aliran", ["Counter-Flow", "Parallel-Flow"], key=f"{prefix}_arah")
    return {"di": di, "do": do, "Di": Di, "L": L, "k_pipa": k_pipa, "arah": arah}


def calc_pp2_he(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    res = sanitize_numeric_columns(df, {"Fluida_Panas"})
    di, do, Di, L, kp = p["di"], p["do"], p["Di"], p["L"], p["k_pipa"]
    ri, ro = di / 2.0, do / 2.0
    Ai = np.pi * di * L
    Ao = np.pi * do * L
    Ac_i = np.pi * (di**2) / 4.0
    Ac_o = np.pi * max(Di**2 - do**2, 1e-8) / 4.0
    Dh_o = max(Di - do, 1e-4)

    hi_list, ho_list, ui_list, uo_list, lmtd_list, q_list = [], [], [], [], [], []
    for _, row in res.iterrows():
        th_avg = (float(row["Th1_C"]) + float(row["Th2_C"])) / 2.0
        tc_avg = (float(row["Tc1_C"]) + float(row["Tc2_C"])) / 2.0
        ph = hot_fluid_props(row["Fluida_Panas"], th_avg)
        pc = water_props(tc_avg)
        pw_i = hot_fluid_props(row["Fluida_Panas"], float(row["T_Dinding_Inner_C"]))

        qh_m3s = float(row["Flow_Hot_GPM"]) * 6.30902e-5
        qc_m3s = float(row["Flow_Cold_GPM"]) * 6.30902e-5

        vi = qh_m3s / Ac_i
        vo = qc_m3s / Ac_o
        rei = (ph["rho"] * di * vi) / ph["mu"]
        reo = (pc["rho"] * Dh_o * vo) / pc["mu"]

        # Nusselt inner pipe (hot fluid -> cooling, n = 0.3)
        if rei < 2300:
            nui = 1.86 * ((rei * ph["Pr"]) ** (1.0 / 3.0)) * ((di / L) ** (1.0 / 3.0)) * ((ph["mu"] / pw_i["mu"]) ** 0.14)
        elif rei <= 10000:
            nui = 0.036 * (rei**0.8) * (ph["Pr"] ** (1.0 / 3.0)) * ((di / L) ** 0.055)
        else:
            nui = 0.023 * (rei**0.8) * (ph["Pr"] ** 0.3)

        # Nusselt annulus (cold fluid -> heating, n = 0.4)
        if reo < 2300:
            nuo = 1.86 * ((reo * pc["Pr"]) ** (1.0 / 3.0)) * ((Dh_o / L) ** (1.0 / 3.0))
        elif reo <= 10000:
            nuo = 0.036 * (reo**0.8) * (pc["Pr"] ** (1.0 / 3.0)) * ((Dh_o / L) ** 0.055)
        else:
            nuo = 0.023 * (reo**0.8) * (pc["Pr"] ** 0.4)

        hi = max((nui * ph["k"]) / di, 1.0)
        ho = max((nuo * pc["k"]) / Dh_o, 1.0)

        r_wall = np.log(max(ro / ri, 1.0001)) / (2.0 * np.pi * kp * L)
        ui = 1.0 / ((1.0 / hi) + Ai * r_wall + (Ai / (Ao * ho)))
        uo = 1.0 / ((Ao / (hi * Ai)) + Ao * r_wall + (1.0 / ho))

        th1, th2, tc1, tc2 = float(row["Th1_C"]), float(row["Th2_C"]), float(row["Tc1_C"]), float(row["Tc2_C"])
        if p["arah"] == "Counter-Flow":
            dt1 = max(th1 - tc2, 0.1)
            dt2 = max(th2 - tc1, 0.1)
        else:
            dt1 = max(th1 - tc1, 0.1)
            dt2 = max(th2 - tc2, 0.1)

        if abs(dt2 - dt1) < 1e-4:
            lmtd = (dt1 + dt2) / 2.0
        else:
            lmtd = (dt2 - dt1) / np.log(dt2 / dt1)

        q_val = ui * Ai * lmtd
        hi_list.append(round(hi, 2))
        ho_list.append(round(ho, 2))
        ui_list.append(round(ui, 2))
        uo_list.append(round(uo, 2))
        lmtd_list.append(round(lmtd, 2))
        q_list.append(round(q_val, 2))

    res["hi_Wm2K"] = hi_list
    res["ho_Wm2K"] = ho_list
    res["Ui_Wm2K"] = ui_list
    res["Uo_Wm2K"] = uo_list
    res["Delta_T_LMTD_C"] = lmtd_list
    res["Laju_Kalor_q_W"] = q_list
    return res


def metrics_pp2_he(res: pd.DataFrame, p: dict) -> None:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rata-rata hi", f"{res['hi_Wm2K'].mean():.1f} W/m²·K")
    c2.metric("Rata-rata ho", f"{res['ho_Wm2K'].mean():.1f} W/m²·K")
    c3.metric("Rata-rata Ui", f"{res['Ui_Wm2K'].mean():.1f} W/m²·K")
    c4.metric("Rata-rata Laju Kalor q", f"{res['Laju_Kalor_q_W'].mean():.1f} W")


def charts_pp2_he(res: pd.DataFrame, p: dict) -> None:
    fig1 = go.Figure()
    fig1.add_trace(go.Scatter(x=res["No"], y=res["Th1_C"], name="Th₁ Masuk Panas (°C)", mode="lines+markers", line=dict(color="#DC2626", width=2.8)))
    fig1.add_trace(go.Scatter(x=res["No"], y=res["Th2_C"], name="Th₂ Keluar Panas (°C)", mode="lines+markers", line=dict(color="#F97316", width=2.5, dash="dash")))
    fig1.add_trace(go.Scatter(x=res["No"], y=res["Tc2_C"], name="Tc₂ Keluar Dingin (°C)", mode="lines+markers", line=dict(color="#0284C7", width=2.5, dash="dash")))
    fig1.add_trace(go.Scatter(x=res["No"], y=res["Tc1_C"], name="Tc₁ Masuk Dingin (°C)", mode="lines+markers", line=dict(color="#1D4ED8", width=2.8)))
    style_plotly(fig1, "Profil Temperatur Fluida Panas & Fluida Dingin pada Heat Exchanger", "Urutan Pengambilan Data (No)", "Temperatur (°C)")
    st.plotly_chart(fig1, use_container_width=True)

    fig2 = make_subplots(specs=[[{"secondary_y": True}]])
    fig2.add_trace(go.Scatter(x=res["No"], y=res["Laju_Kalor_q_W"], name="Laju Kalor q (W)", mode="lines+markers", line=dict(color="#047857", width=2.8)), secondary_y=False)
    fig2.add_trace(go.Scatter(x=res["No"], y=res["Ui_Wm2K"], name="Ui (W/m²·K)", mode="lines+markers", line=dict(color="#6D28D9", width=2.5)), secondary_y=True)
    style_plotly(fig2, "Laju Perpindahan Kalor (q) dan Koefisien Menyeluruh (Ui)", "Urutan Pengambilan Data (No)", "Laju Kalor q (W)", "Koefisien Ui (W/m²·K)")
    st.plotly_chart(fig2, use_container_width=True)


# --- 9. PP3A: RADIASI — INTENSITAS MATAHARI ---
def gen_pp3_intensitas(seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    lokasi_base = {
        "Titik 1 (Lapangan Terbuka)": 860,
        "Titik 2 (Atap Gedung)": 915,
        "Titik 3 (Halaman Parkir)": 820,
        "Titik 4 (Koridor Semi-Terbuka)": 410,
        "Titik 5 (Bawah Pohon)": 245,
        "Titik 6 (Teras Lab)": 530,
    }
    times = ["10:00", "10:05", "10:10", "10:15"]
    rows, no = [], 1
    for t_i, tm in enumerate(times):
        for lok, base_g in lokasi_base.items():
            g_val = round(base_g * (1 + 0.025 * t_i) + rng.normal(0, 12), 1)
            rows.append({
                "No": no,
                "Titik_Lokasi": lok,
                "Waktu_Pengamatan": tm,
                "Intensitas_Radiasi_Wm2": max(g_val, 50.0),
                "Temp_Sekitar_C": round(29.0 + 0.004 * g_val + 0.15 * t_i, 1),
            })
            no += 1
    return pd.DataFrame(rows)


def params_pp3_intensitas(prefix: str) -> dict:
    st.caption("Tidak memerlukan konstanta alat tambahan; sistem otomatis memetakan puncak intensitas tiap titik lokasi.")
    return {}


def calc_pp3_intensitas(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    res = sanitize_numeric_columns(df, {"Titik_Lokasi", "Waktu_Pengamatan"})
    res["Temp_Sekitar_K"] = (res["Temp_Sekitar_C"] + 273.15).round(2)
    return res


def metrics_pp3_intensitas(res: pd.DataFrame, p: dict) -> None:
    idx_max = res["Intensitas_Radiasi_Wm2"].idxmax()
    top_loc = str(res.loc[idx_max, "Titik_Lokasi"])
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Intensitas Puncak", f"{res['Intensitas_Radiasi_Wm2'].max():.1f} W/m²")
    c2.metric("Rata-rata Intensitas", f"{res['Intensitas_Radiasi_Wm2'].mean():.1f} W/m²")
    c3.metric("Suhu Sekitar Maks", f"{res['Temp_Sekitar_C'].max():.1f} °C")
    c4.metric("Lokasi Tertinggi", top_loc.split("(")[0].strip())


def charts_pp3_intensitas(res: pd.DataFrame, p: dict) -> None:
    fig1 = px.line(
        res, x="Waktu_Pengamatan", y="Intensitas_Radiasi_Wm2", color="Titik_Lokasi", markers=True,
        color_discrete_sequence=["#DC2626", "#1D4ED8", "#047857", "#D97706", "#6D28D9", "#0284C7"],
    )
    style_plotly(fig1, "Kurva Intensitas Radiasi Matahari di Setiap Titik Lokasi", "Waktu Pengamatan", "Intensitas Radiasi (W/m²)")
    st.plotly_chart(fig1, use_container_width=True)


# --- 10. PP3B: RADIASI — BENDA HITAM ---
def gen_pp3_bendahitam(seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    benda_specs = [
        ("Pelat Besi Hitam", 14.0),
        ("Pelat Aluminium Hitam", 16.5),
        ("Pelat Tembaga Hitam", 17.5),
        ("Pelat Akrilik Hitam", 11.5),
        ("Pelat Kayu Hitam", 9.5),
    ]
    times = ["0 menit", "10 menit", "20 menit", "30 menit", "40 menit"]
    irad = [840.0, 865.0, 890.0, 905.0, 895.0]
    rows, no = [], 1
    for t_i, (tm, rad) in enumerate(zip(times, irad)):
        t_amb = round(30.2 + 0.4 * t_i, 1)
        for nama, gain in benda_specs:
            tb = round(t_amb + gain * (1.0 - np.exp(-t_i * 0.65)) + rng.normal(0, 0.3), 1)
            rows.append({
                "No": no, "Nama_Benda": nama, "Waktu_Pengamatan": tm,
                "Intensitas_Radiasi_Wm2": rad, "Temp_Benda_C": tb, "Temp_Sekitar_C": t_amb
            })
            no += 1
    return pd.DataFrame(rows)


def params_pp3_bendahitam(prefix: str) -> dict:
    emis = st.number_input("Emisivitas Permukaan Benda Hitam (ε)", value=0.95, min_value=0.1, max_value=1.0, step=0.01, key=f"{prefix}_eps")
    return {"emis": emis}


def calc_pp3_bendahitam(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    res = sanitize_numeric_columns(df, {"Nama_Benda", "Waktu_Pengamatan"})
    tb_k = res["Temp_Benda_C"] + 273.15
    eb = p["emis"] * SIGMA_SB * (tb_k**4)
    lambda_max = 2897.8 / tb_k.clip(lower=1.0)
    res["Delta_T_C"] = (res["Temp_Benda_C"] - res["Temp_Sekitar_C"]).round(2)
    res["Daya_Pancar_Eb_Wm2"] = eb.round(2)
    res["Lambda_Max_Wien_um"] = lambda_max.round(3)
    return res


def metrics_pp3_bendahitam(res: pd.DataFrame, p: dict) -> None:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Suhu Benda Maks", f"{res['Temp_Benda_C'].max():.1f} °C")
    c2.metric("Kenaikan Suhu Maks (ΔT)", f"{res['Delta_T_C'].max():.1f} °C")
    c3.metric("Daya Pancar Eb Maks", f"{res['Daya_Pancar_Eb_Wm2'].max():.1f} W/m²")
    c4.metric("Panjang Gelombang λmax", f"{res['Lambda_Max_Wien_um'].mean():.2f} µm")


def charts_pp3_bendahitam(res: pd.DataFrame, p: dict) -> None:
    fig1 = px.line(
        res, x="Waktu_Pengamatan", y="Temp_Benda_C", color="Nama_Benda", markers=True,
        color_discrete_sequence=["#0F172A", "#1D4ED8", "#DC2626", "#047857", "#B45309"],
    )
    style_plotly(fig1, "Kurva Kenaikan Temperatur Setiap Benda Hitam terhadap Waktu", "Waktu Pengamatan", "Temperatur Benda (°C)")
    st.plotly_chart(fig1, use_container_width=True)


# --- 11. PP3C: RADIASI — SOLAR PV ---
def gen_pp3_solarpv(seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    times = ["09:30", "09:45", "10:00", "10:15", "10:30", "10:45", "11:00", "11:15"]
    irad = np.array([640.0, 710.0, 785.0, 845.0, 910.0, 955.0, 980.0, 940.0]) * rng.uniform(0.96, 1.04, len(times))
    t_amb = np.array([28.5, 29.1, 29.8, 30.4, 31.0, 31.6, 32.1, 32.0])
    t_panel = np.round(t_amb + irad * 0.024, 1)
    voc = np.round(21.4 - (t_panel - 25.0) * 0.068 + rng.normal(0, 0.06, len(times)), 2)
    isc = np.round((irad / 1000.0) * 3.15 * (1.0 + (t_panel - 25.0) * 0.0005) + rng.normal(0, 0.03, len(times)), 2)
    return pd.DataFrame({
        "No": range(1, len(times) + 1),
        "Waktu_Pengamatan": times,
        "Temp_Sekitar_C": t_amb,
        "Temp_Panel_C": t_panel,
        "Iradiasi_Wm2": np.round(irad, 1),
        "Tegangan_V": voc,
        "Arus_A": isc,
    })


def params_pp3_solarpv(prefix: str) -> dict:
    c1, c2 = st.columns(2)
    with c1:
        p_pv = st.number_input("Panjang Panel Surya (m)", value=0.65, min_value=0.05, step=0.05, key=f"{prefix}_p")
    with c2:
        l_pv = st.number_input("Lebar Panel Surya (m)", value=0.50, min_value=0.05, step=0.05, key=f"{prefix}_l")
    return {"luas_m2": p_pv * l_pv}


def calc_pp3_solarpv(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    res = sanitize_numeric_columns(df, {"Waktu_Pengamatan"})
    po = res["Tegangan_V"] * res["Arus_A"]
    pi = res["Iradiasi_Wm2"] * p["luas_m2"]
    eff = np.where(pi > 0, (po / pi) * 100.0, np.nan)
    res["Daya_Masuk_Pi_W"] = pi.round(2)
    res["Daya_Keluaran_Po_W"] = po.round(2)
    res["Efisiensi_PV_pct"] = np.round(eff, 2)
    return res


def metrics_pp3_solarpv(res: pd.DataFrame, p: dict) -> None:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Daya Keluaran Maks (Po)", f"{res['Daya_Keluaran_Po_W'].max():.2f} W")
    c2.metric("Rata-rata Efisiensi (η)", f"{res['Efisiensi_PV_pct'].mean():.2f} %")
    c3.metric("Iradiasi Puncak", f"{res['Iradiasi_Wm2'].max():.1f} W/m²")
    c4.metric("Suhu Panel Maks", f"{res['Temp_Panel_C'].max():.1f} °C")


def charts_pp3_solarpv(res: pd.DataFrame, p: dict) -> None:
    df_s = res.sort_values("Iradiasi_Wm2")
    fig1 = make_subplots(specs=[[{"secondary_y": True}]])
    fig1.add_trace(go.Scatter(x=df_s["Iradiasi_Wm2"], y=df_s["Arus_A"], name="Arus Solar PV (A)", mode="lines+markers", line=dict(color="#1D4ED8", width=2.8)), secondary_y=False)
    fig1.add_trace(go.Scatter(x=df_s["Iradiasi_Wm2"], y=df_s["Daya_Keluaran_Po_W"], name="Daya Keluaran Po (W)", mode="lines+markers", line=dict(color="#047857", width=2.8)), secondary_y=True)
    style_plotly(fig1, "Pengaruh Iradiasi Matahari terhadap Arus dan Daya Keluaran Solar PV", "Iradiasi Matahari R (W/m²)", "Arus Listrik I (A)", "Daya Keluaran Po (W)")
    st.plotly_chart(fig1, use_container_width=True)


# ==============================================================================
# REGISTRY SELURUH MODUL PRAKTIKUM
# ==============================================================================
MODULES = {
    "MF1_Venturi": {
        "category": "Mekanika Fluida",
        "label": "MF 1 — Pengukuran Laju Aliran dengan Venturi",
        "sheet": "MF1_Venturi",
        "desc": "Kalibrasi debit aliran venturi meter terhadap orifice serta penentuan koefisien debit (cd) dan Bilangan Reynolds.",
        "formulas": r"""
$$Q_{\text{teori}} = A_1 A_2 \sqrt{\frac{2g \Delta h}{A_1^2 - A_2^2}}, \qquad c_d = \frac{Q_{\text{orifice}}}{Q_{\text{teori}}}, \qquad Re = \frac{V D}{\nu}$$
""",
        "gen_fn": gen_mf1_venturi,
        "params_fn": params_mf1_venturi,
        "calc_fn": calc_mf1_venturi,
        "metrics_fn": metrics_mf1_venturi,
        "charts_fn": charts_mf1_venturi,
    },
    "MF2_Rugi_Pipa_Material": {
        "category": "Mekanika Fluida",
        "label": "MF 2A — Rugi-Rugi Tekan Pipa (Variasi Material)",
        "sheet": "MF2_Rugi_Pipa_Material",
        "desc": "Analisis faktor gesek (Darcy-Weisbach & Haaland) dan head loss mayor pada variasi jenis material pipa.",
        "formulas": r"""
$$Re = \frac{\rho V D}{\mu}, \qquad \frac{1}{\sqrt{f}} = -1{,}8 \log_{10}\left[\left(\frac{\epsilon/D}{3{,}7}\right)^{1{,}11} + \frac{6{,}9}{Re}\right], \qquad H_f = f \frac{L}{D} \frac{V^2}{2g}$$
""",
        "gen_fn": gen_mf2_material,
        "params_fn": params_mf2_material,
        "calc_fn": calc_mf2_material,
        "metrics_fn": metrics_mf2_material,
        "charts_fn": charts_mf2_material,
    },
    "MF2_Rugi_Pipa_Katup": {
        "category": "Mekanika Fluida",
        "label": "MF 2B — Rugi-Rugi Tekan Pipa (Variasi Bukaan Katup)",
        "sheet": "MF2_Rugi_Pipa_Katup",
        "desc": "Analisis head loss minor dan koefisien kerugian (Kl) pada variasi sudut bukaan katup.",
        "formulas": r"""
$$h_{lt} = \frac{P_1 - P_2}{\rho g}, \qquad h_{lm} = h_{lt} - H_f, \qquad K_l = \frac{h_{lm}}{V^2 / (2g)}$$
""",
        "gen_fn": gen_mf2_katup,
        "params_fn": params_mf2_katup,
        "calc_fn": calc_mf2_katup,
        "metrics_fn": metrics_mf2_katup,
        "charts_fn": charts_mf2_katup,
    },
    "MF3_Fan_Venturi": {
        "category": "Mekanika Fluida",
        "label": "MF 3A — Karakteristik Mesin Fan (Venturi Nozzle)",
        "sheet": "MF3_Fan_Venturi",
        "desc": "Penentuan debit udara, tekanan dinamik, kenaikan tekanan statik fan (psf), dan efisiensi pada variasi RPM.",
        "formulas": r"""
$$Q = 0{,}01\,\alpha\epsilon\sqrt{\frac{\Delta p_{\text{venturi}}}{\rho}}, \qquad p_{d4} = \frac{\rho v_4^2}{2}, \qquad p_{sf} = \Delta p_{s43} + \delta_{24} p_{d4}$$
""",
        "gen_fn": gen_mf3_venturi,
        "params_fn": params_mf3_venturi,
        "calc_fn": calc_mf3_venturi,
        "metrics_fn": metrics_mf3_venturi,
        "charts_fn": charts_mf3_venturi,
    },
    "MF3_Fan_Pitot": {
        "category": "Mekanika Fluida",
        "label": "MF 3B — Profil Kecepatan Mesin Fan (Pitot Tube)",
        "sheet": "MF3_Fan_Pitot",
        "desc": "Pemetaan profil distribusi kecepatan aliran udara dari pusat menuju dinding saluran ducting.",
        "formulas": r"""
$$v = \sqrt{\frac{2 \Delta p_{\text{pitot}}}{\rho}}, \qquad Re = \frac{\rho d v}{\mu}, \qquad p_{sf} = p_{s4} + \delta_{24} p_{d4}$$
""",
        "gen_fn": gen_mf3_pitot,
        "params_fn": params_mf3_pitot,
        "calc_fn": calc_mf3_pitot,
        "metrics_fn": metrics_mf3_pitot,
        "charts_fn": charts_mf3_pitot,
    },
    "MF4_Saluran_Terbuka": {
        "category": "Mekanika Fluida",
        "label": "MF 4 — Aliran Tunak Saluran Terbuka (Bendung)",
        "sheet": "MF4_Saluran_Terbuka",
        "desc": "Kalibrasi debit aktual tangki volumetrik terhadap debit teoritis bendung persegi dan bendung segitiga (V).",
        "formulas": r"""
$$Q_{\text{persegi}} = \frac{2}{3}\sqrt{2g}\,B\,H^{3/2}, \qquad Q_{\text{segitiga}} = \frac{8}{15}\sqrt{2g}\,H^{5/2}\tan\alpha, \qquad c_d = \frac{Q_{\text{nyata}}}{Q_{\text{teori}}}$$
""",
        "gen_fn": gen_mf4_saluran,
        "params_fn": params_mf4_saluran,
        "calc_fn": calc_mf4_saluran,
        "metrics_fn": metrics_mf4_saluran,
        "charts_fn": charts_mf4_saluran,
    },
    "PP1_Konduksi": {
        "category": "Perpindahan Panas",
        "label": "PP 1 — Konduksi Satu Dimensi pada Pelat",
        "sheet": "PP1_Konduksi",
        "desc": "Penentuan konduktivitas termal (k) material pelat dengan memperhitungkan rugi kalor konveksi alami dan radiasi.",
        "formulas": r"""
$$q_{\text{kond}} = q_{\text{conv}} + q_{\text{rad}} = h A_s (T_s - T_\infty) + \epsilon A_s \sigma (T_s^4 - T_\infty^4), \qquad k = \frac{q_{\text{kond}} \cdot dx}{A_s (T_1 - T_2)}$$
""",
        "gen_fn": gen_pp1_konduksi,
        "params_fn": params_pp1_konduksi,
        "calc_fn": calc_pp1_konduksi,
        "metrics_fn": metrics_pp1_konduksi,
        "charts_fn": charts_pp1_konduksi,
    },
    "PP2_Konveksi_HE": {
        "category": "Perpindahan Panas",
        "label": "PP 2 — Konveksi pada Alat Penukar Kalor (Heat Exchanger)",
        "sheet": "PP2_Konveksi_HE",
        "desc": "Perhitungan koefisien konveksi (hi, ho), koefisien menyeluruh (Ui, Uo), LMTD, dan laju perpindahan kalor (q).",
        "formulas": r"""
$$U_i = \frac{1}{\frac{1}{h_i} + \frac{A_i \ln(r_o/r_i)}{2\pi k L} + \frac{A_i}{A_o h_o}}, \qquad q = U_i A_i \Delta T_{\text{LMTD}}$$
""",
        "gen_fn": gen_pp2_he,
        "params_fn": params_pp2_he,
        "calc_fn": calc_pp2_he,
        "metrics_fn": metrics_pp2_he,
        "charts_fn": charts_pp2_he,
    },
    "PP3_Radiasi_Intensitas": {
        "category": "Perpindahan Panas",
        "label": "PP 3A — Radiasi: Pemetaan Intensitas Matahari",
        "sheet": "PP3_Radiasi_Intensitas",
        "desc": "Pemantauan intensitas radiasi matahari dan suhu sekitar pada 6 titik lokasi pengamatan.",
        "formulas": r"""
$$q''_{\text{rad,net}} = J - G = E - G_{\text{abs}} \quad (\text{W/m}^2)$$
""",
        "gen_fn": gen_pp3_intensitas,
        "params_fn": params_pp3_intensitas,
        "calc_fn": calc_pp3_intensitas,
        "metrics_fn": metrics_pp3_intensitas,
        "charts_fn": charts_pp3_intensitas,
    },
    "PP3_Radiasi_BendaHitam": {
        "category": "Perpindahan Panas",
        "label": "PP 3B — Radiasi: Penyerapan Panas Benda Hitam",
        "sheet": "PP3_Radiasi_BendaHitam",
        "desc": "Analisis kenaikan suhu, daya pancar radiasi Stefan-Boltzmann, dan panjang gelombang puncak Hukum Wien.",
        "formulas": r"""
$$E_b = \epsilon \sigma T^4, \qquad \lambda_{\max} T = 2897{,}8\ \mu\text{m}\cdot\text{K}$$
""",
        "gen_fn": gen_pp3_bendahitam,
        "params_fn": params_pp3_bendahitam,
        "calc_fn": calc_pp3_bendahitam,
        "metrics_fn": metrics_pp3_bendahitam,
        "charts_fn": charts_pp3_bendahitam,
    },
    "PP3_Radiasi_SolarPV": {
        "category": "Perpindahan Panas",
        "label": "PP 3C — Radiasi: Karakteristik & Efisiensi Solar PV",
        "sheet": "PP3_Radiasi_SolarPV",
        "desc": "Evaluasi daya masukan radiasi (Pi), daya keluaran listrik (Po), dan efisiensi konversi panel surya.",
        "formulas": r"""
$$P_o = I_{sc} V_{oc}, \qquad P_i = R \cdot A_{\text{spv}}, \qquad \eta = \frac{P_o}{P_i} \times 100\%$$
""",
        "gen_fn": gen_pp3_solarpv,
        "params_fn": params_pp3_solarpv,
        "calc_fn": calc_pp3_solarpv,
        "metrics_fn": metrics_pp3_solarpv,
        "charts_fn": charts_pp3_solarpv,
    },
}


# ==============================================================================
# RENDER HALAMAN UTAMA
# ==============================================================================
inject_custom_ui_styles()

brand_svg = get_svg_icon("brand", color="#1D4ED8", size=24)
st.markdown(
    f"""
<nav class="sms-navbar" aria-label="Navigasi Utama">
<div class="sms-nav-brand">
{brand_svg}
<span>Smart Measurement System</span>
</div>
<div class="sms-nav-links">
<a class="sms-nav-link" href="#pilih-modul">Modul</a>
<a class="sms-nav-link" href="#sumber-data">Data</a>
<a class="sms-nav-link" href="#parameter-alat">Parameter</a>
<a class="sms-nav-link" href="#hasil-grafik">Grafik</a>
<a class="sms-nav-link" href="#tabel-hasil">Tabel</a>
</div>
</nav>
""",
    unsafe_allow_html=True,
)

st.markdown(
    """
<header class="sms-hero">
<div class="sms-hero-badge">Praktikum Mekanika Fluida & Perpindahan Panas</div>
<h1>Smart Measurement System</h1>
<p class="sms-readable-text">
Platform komputasi praktikum untuk mengolah data pengamatan, menghitung parameter rekayasa secara otomatis,
serta memvisualisasikan grafik analisis pada modul Mekanika Fluida dan Perpindahan Panas.
</p>
<div class="sms-workflow-box">
<div class="sms-workflow-title">Alur kerja:</div>
<ol class="sms-workflow-list">
<li>Pilih kategori dan modul praktikum</li>
<li>Tentukan sumber data (Google Spreadsheet, input/edit manual, atau generator data acak terkalibrasi)</li>
<li>Sesuaikan dimensi alat dan konstanta praktikum</li>
<li>Tinjau ringkasan perhitungan, grafik interaktif, dan unduh tabel hasil</li>
</ol>
</div>
</header>
""",
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------------------
# TAHAP 1: PILIH KATEGORI & MODUL PRAKTIKUM
# ------------------------------------------------------------------------------
st.markdown('<div id="pilih-modul" class="sms-anchor"></div>', unsafe_allow_html=True)
with st.container(border=True):
    st.subheader("1. Pilih Kategori & Modul Praktikum")
    col_cat, col_mod = st.columns([1.1, 2.2])
    with col_cat:
        selected_category = st.radio(
            "Bidang Praktikum",
            options=["Mekanika Fluida", "Perpindahan Panas"],
            horizontal=True,
        )
    available_keys = [k for k, v in MODULES.items() if v["category"] == selected_category]
    with col_mod:
        selected_key = st.selectbox(
            "Modul & Sub-Percobaan",
            options=available_keys,
            format_func=lambda k: MODULES[k]["label"],
        )

    mod = MODULES[selected_key]
    st.caption(mod["desc"])
    with st.expander("Lihat Persamaan Acuan Modul"):
        st.markdown(mod["formulas"])

# ------------------------------------------------------------------------------
# TAHAP 2: SUMBER DATA (SPREADSHEET / MANUAL & UPLOAD / RANDOM TERKALIBRASI)
# ------------------------------------------------------------------------------
st.markdown('<div id="sumber-data" class="sms-anchor"></div>', unsafe_allow_html=True)
st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

if "rand_seed" not in st.session_state:
    st.session_state.rand_seed = 42

with st.container(border=True):
    db_svg = get_svg_icon("database", color="#1D4ED8", size=22)
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:0.55rem;margin-bottom:0.4rem;">'
        f'{db_svg}<h2 style="margin:0;">2. Sumber Data Pengamatan</h2></div>',
        unsafe_allow_html=True,
    )

    data_mode = st.radio(
        "Metode Input Data",
        options=[
            "Google Spreadsheet",
            "Input Manual / Upload CSV & Excel",
            "Data Acak Terkalibrasi (Simulasi)",
        ],
        horizontal=True,
        key=f"mode_{selected_key}",
    )

    base_df = None

    if data_mode == "Google Spreadsheet":
        c_url, c_sh, c_btn = st.columns([3, 1.3, 1.0], vertical_alignment="bottom")
        with c_url:
            sheet_url = st.text_input("Link Google Spreadsheet", value=DEFAULT_SHEET_URL, key=f"url_{selected_key}")
        with c_sh:
            sheet_tab = st.text_input("Nama Tab Sheet", value=mod["sheet"], key=f"tab_{selected_key}")
        with c_btn:
            if st.button("Segarkan Data", type="primary", use_container_width=True, key=f"ref_{selected_key}"):
                st.cache_data.clear()
                st.rerun()
        try:
            base_df = load_google_sheet(sheet_url, sheet_tab)
        except Exception as exc:
            st.error(f"Gagal memuat sheet '{sheet_tab}': {exc}. Pastikan akses berbagi diatur ke Siapa saja yang memiliki link (Pelihat).")
            st.stop()

    elif data_mode == "Input Manual / Upload CSV & Excel":
        template_df = mod["gen_fn"](42).head(5)
        c_up, c_tpl = st.columns([2.3, 1.2], vertical_alignment="bottom")
        with c_up:
            uploaded = st.file_uploader(
                "Unggah File Pengamatan (.csv / .xlsx) atau edit langsung tabel di bawah",
                type=["csv", "xlsx"],
                key=f"up_{selected_key}",
            )
        with c_tpl:
            tpl_csv = template_df.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                "Unduh Template CSV",
                data=tpl_csv,
                file_name=f"Template_{mod['sheet']}.csv",
                mime="text/csv",
                use_container_width=True,
            )
        if uploaded is not None:
            if uploaded.name.lower().endswith(".csv"):
                base_df = pd.read_csv(uploaded)
            else:
                base_df = pd.read_excel(uploaded)
        else:
            base_df = template_df

    else:
        c_info, c_gen = st.columns([2.6, 1.1], vertical_alignment="center")
        with c_info:
            st.caption("Menghasilkan data simulasi yang mengikuti hukum fisika modul disertai variasi derau alat ukur.")
        with c_gen:
            if st.button("Generate Data Acak Baru", type="primary", use_container_width=True, key=f"gen_{selected_key}"):
                st.session_state.rand_seed += 7
                st.rerun()
        base_df = mod["gen_fn"](st.session_state.rand_seed)

    if base_df is None or base_df.empty:
        st.warning("Data pengamatan masih kosong.")
        st.stop()

    st.caption("Tabel Data Input (dapat diedit langsung, ditambah baris, atau disalin-tempel dari Excel):")
    edited_df = st.data_editor(
        base_df,
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        key=f"editor_{selected_key}_{data_mode}_{st.session_state.rand_seed}",
    )

# ------------------------------------------------------------------------------
# TAHAP 3: PARAMETER ALAT & KONSTANTA
# ------------------------------------------------------------------------------
st.markdown('<div id="parameter-alat" class="sms-anchor"></div>', unsafe_allow_html=True)
st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

with st.container(border=True):
    st.subheader("3. Parameter Alat & Konstanta Praktikum")
    user_params = mod["params_fn"](selected_key)

try:
    result_df = mod["calc_fn"](edited_df, user_params)
except Exception as calc_err:
    st.error(f"Terjadi kesalahan saat menghitung data: {calc_err}. Periksa kembali kelengkapan dan format angka pada tabel input.")
    st.stop()

if result_df.empty:
    st.warning("Tidak ada baris data yang memenuhi kriteria filter saat ini.")
    st.stop()

# ------------------------------------------------------------------------------
# TAHAP 4: RINGKASAN HASIL & GRAFIK INTERAKTIF
# ------------------------------------------------------------------------------
st.markdown('<div id="hasil-grafik" class="sms-anchor"></div>', unsafe_allow_html=True)
st.markdown("---")
st.subheader("4. Ringkasan Hasil & Grafik Analisis")
mod["metrics_fn"](result_df, user_params)
st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
mod["charts_fn"](result_df, user_params)

# ------------------------------------------------------------------------------
# TAHAP 5: TABEL HASIL PERHITUNGAN LENGKAP & UNDUH LAPORAN
# ------------------------------------------------------------------------------
st.markdown('<div id="tabel-hasil" class="sms-anchor"></div>', unsafe_allow_html=True)
st.markdown("---")
st.subheader("5. Tabel Hasil Perhitungan Lengkap")
st.dataframe(result_df, use_container_width=True, hide_index=True)

col_dl1, col_dl2, _ = st.columns([1.2, 1.2, 2.6])
with col_dl1:
    csv_out = result_df.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "Unduh Hasil (CSV)",
        data=csv_out,
        file_name=f"Hasil_{mod['sheet']}.csv",
        mime="text/csv",
        use_container_width=True,
    )
with col_dl2:
    excel_buf = io.BytesIO()
    with pd.ExcelWriter(excel_buf, engine="openpyxl") as writer:
        result_df.to_excel(writer, index=False, sheet_name=mod["sheet"][:31])
    st.download_button(
        "Unduh Hasil (Excel)",
        data=excel_buf.getvalue(),
        file_name=f"Hasil_{mod['sheet']}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

# Footer
st.markdown(
    """
<footer style="margin-top:3rem;padding:1.5rem 1rem;border-top:1px solid #CBD5E1;text-align:center;">
<div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:1rem;font-weight:700;color:#0F172A;">
Smart Measurement System
</div>
<div style="font-size:0.95rem;color:#334155;margin-top:0.25rem;">
Dibuat oleh Althaaf Ar Rachman dan Muhammad Bima At-Taki
</div>
</footer>
""",
    unsafe_allow_html=True,
)
