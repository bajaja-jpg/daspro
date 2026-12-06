import re
import urllib.parse

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Smart Measurement System",
    page_icon="📟",
    layout="wide",
    initial_sidebar_state="collapsed",
)

DEFAULT_SHEET_URL = (
    "https://docs.google.com/spreadsheets/d/"
    "1WtZzNoRbFieGRijHyLtDKBjFnxPu56XXmb1_nt034dA/edit?usp=drivesdk"
)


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
        "database": (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" style="display:block;flex-shrink:0;">'
            f'<ellipse cx="12" cy="5" rx="9" ry="3"/>'
            f'<path d="M3 5v14c0 1.66 4.03 3 9 3s9-1.34 9-3V5"/>'
            f'<path d="M3 12c0 1.66 4.03 3 9 3s9-1.34 9-3"/></svg>'
        ),
        "Suhu": (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" style="display:block;flex-shrink:0;">'
            f'<path d="M14 14.76V3.5a2.5 2.5 0 0 0-5 0v11.26a4.5 4.5 0 1 0 5 0z"/>'
            f'<circle cx="11.5" cy="17.5" r="1.5" fill="{color}"/></svg>'
        ),
        "Tekanan": (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" style="display:block;flex-shrink:0;">'
            f'<circle cx="12" cy="12" r="9"/>'
            f'<path d="M12 12l4-4"/>'
            f'<path d="M8 16h8"/></svg>'
        ),
        "Arus listrik": (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" style="display:block;flex-shrink:0;">'
            f'<path d="M2 12h4l3-7 6 14 3-7h4"/></svg>'
        ),
        "Tegangan listrik": (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" style="display:block;flex-shrink:0;">'
            f'<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>'
        ),
        "Daya listrik": (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" style="display:block;flex-shrink:0;">'
            f'<path d="M3 3v18h18"/>'
            f'<path d="M7 15l4-4 3 3 5-7"/></svg>'
        ),
    }
    return icons.get(name, icons["brand"])


CONFIG = {
    "Suhu": {
        "color": "#DC2626",
        "soft_bg": "#FEF2F2",
        "source_unit": "°C",
        "source_col": "Suhu (°C)",
        "units": ["°C", "°F", "K"],
        "unit_cols": {
            "°C": "Suhu (°C)",
            "°F": "Suhu (°F)",
            "K": "Suhu (K)",
        },
        "description": "Memantau perubahan suhu dari database.",
    },
    "Tekanan": {
        "color": "#1D4ED8",
        "soft_bg": "#EFF6FF",
        "source_unit": "Pa",
        "source_col": "Tekanan (Pa)",
        "units": ["Pa", "kPa", "bar"],
        "unit_cols": {
            "Pa": "Tekanan (Pa)",
            "kPa": "Tekanan (kPa)",
            "bar": "Tekanan (bar)",
        },
        "description": "Memantau tekanan fluida atau gas dari database.",
    },
    "Arus listrik": {
        "color": "#047857",
        "soft_bg": "#ECFDF5",
        "source_unit": "A",
        "source_col": "Arus Listrik (A)",
        "units": ["A", "mA"],
        "unit_cols": {
            "A": "Arus Listrik (A)",
            "mA": "Arus Listrik (mA)",
        },
        "description": "Memantau arus listrik dari database.",
    },
    "Tegangan listrik": {
        "color": "#B45309",
        "soft_bg": "#FFFBEB",
        "source_unit": "V",
        "source_col": "Tegangan Listrik (V)",
        "units": ["V", "mV"],
        "unit_cols": {
            "V": "Tegangan Listrik (V)",
            "mV": "Tegangan Listrik (mV)",
        },
        "description": "Memantau tegangan listrik dari database.",
    },
    "Daya listrik": {
        "color": "#6D28D9",
        "soft_bg": "#F5F3FF",
        "source_unit": "W",
        "source_col": "Daya Listrik (W)",
        "units": ["W", "kW"],
        "unit_cols": {
            "W": "Daya Listrik (W)",
            "kW": "Daya Listrik (kW)",
        },
        "description": "Memantau daya listrik dari database.",
    },
}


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
    padding-top: 1.75rem !important;
    padding-bottom: 3.5rem !important;
    padding-left: 2rem !important;
    padding-right: 2rem !important;
}

h1, h2, h3, h4,
[data-testid="stMetricValue"],
.sms-heading {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
    color: var(--text-primary) !important;
    letter-spacing: -0.02em !important;
}

h1 {
    font-size: clamp(1.75rem, 3vw, 2.35rem) !important;
    font-weight: 800 !important;
    line-height: 1.2 !important;
    margin-bottom: 0.5rem !important;
}

h2 {
    font-size: clamp(1.25rem, 2.1vw, 1.55rem) !important;
    font-weight: 700 !important;
    line-height: 1.3 !important;
    margin-top: 0.25rem !important;
    margin-bottom: 0.75rem !important;
}

h3 {
    font-size: 1.125rem !important;
    font-weight: 700 !important;
    line-height: 1.4 !important;
}

p, li, label,
[data-testid="stMarkdownContainer"] p,
[data-testid="stWidgetLabel"] p {
    font-family: 'Inter', sans-serif !important;
    font-size: 1rem !important;
    line-height: 1.6 !important;
    color: var(--text-secondary) !important;
}

.sms-readable-text {
    max-width: 68ch;
    font-size: 1rem;
    line-height: 1.65;
    color: var(--text-secondary);
    margin: 0;
}

/* Navigasi Atas Konsisten */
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
    margin-bottom: 1.5rem;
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
    gap: 0.4rem;
}

.sms-nav-link {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-height: 40px;
    padding: 0.45rem 0.95rem;
    border-radius: 10px;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 0.95rem;
    font-weight: 600;
    color: var(--text-secondary) !important;
    text-decoration: none !important;
    background: transparent;
    border: 1px solid transparent;
    transition: all 0.18s ease;
}

.sms-nav-link:hover, .sms-nav-link:focus {
    background: var(--accent-soft);
    color: var(--accent-primary) !important;
    border-color: #BFDBFE;
}

.sms-anchor {
    scroll-margin-top: 1.5rem;
}

/* Hero Header */
.sms-hero {
    background: var(--bg-surface);
    border: 1px solid var(--border-color);
    border-radius: var(--radius-lg);
    padding: 1.75rem 2rem;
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
    font-size: 0.875rem;
    font-weight: 700;
    margin-bottom: 0.75rem;
}

/* Kontainer Kartu & Formulir */
[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: var(--bg-surface) !important;
    border: 1px solid var(--border-color) !important;
    border-radius: var(--radius-lg) !important;
    padding: 1.25rem 1.5rem !important;
    box-shadow: var(--shadow-sm) !important;
}

/* Input & Selectbox */
[data-baseweb="input"],
[data-baseweb="select"] > div {
    min-height: 46px !important;
    border-radius: 10px !important;
    border-color: #94A3B8 !important;
    background-color: var(--bg-surface) !important;
    font-size: 1rem !important;
    color: var(--text-primary) !important;
}

[data-baseweb="input"]:focus-within,
[data-baseweb="select"] > div:focus-within {
    border-color: var(--accent-primary) !important;
    box-shadow: 0 0 0 3px rgba(29, 78, 216, 0.2) !important;
}

/* Tombol Tindakan Utama & Sekunder */
.stButton > button,
.stDownloadButton > button {
    min-height: 46px !important;
    padding: 0.6rem 1.25rem !important;
    border-radius: 10px !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-size: 1rem !important;
    font-weight: 700 !important;
    line-height: 1.3 !important;
    transition: all 0.18s ease !important;
    cursor: pointer !important;
}

.stButton > button[kind="primary"],
.stDownloadButton > button {
    background-color: var(--accent-primary) !important;
    color: #FFFFFF !important;
    border: 1px solid var(--accent-primary) !important;
    box-shadow: 0 2px 6px rgba(29, 78, 216, 0.25) !important;
}

.stButton > button[kind="primary"] p,
.stDownloadButton > button p {
    color: #FFFFFF !important;
    font-weight: 700 !important;
}

.stButton > button[kind="primary"]:hover,
.stDownloadButton > button:hover {
    background-color: var(--accent-primary-hover) !important;
    border-color: var(--accent-primary-hover) !important;
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(29, 78, 216, 0.32) !important;
}

.stButton > button[kind="secondary"] {
    background-color: var(--bg-surface) !important;
    color: var(--text-primary) !important;
    border: 1.5px solid #94A3B8 !important;
}

.stButton > button[kind="secondary"] p {
    color: var(--text-primary) !important;
    font-weight: 600 !important;
}

.stButton > button[kind="secondary"]:hover {
    background-color: var(--bg-subtle) !important;
    border-color: var(--text-primary) !important;
}

.stButton > button:focus-visible,
.stDownloadButton > button:focus-visible {
    outline: 3px solid rgba(29, 78, 216, 0.4) !important;
    outline-offset: 2px !important;
}

/* Kartu Metrik KPI */
[data-testid="stMetric"] {
    background-color: var(--bg-surface) !important;
    border: 1px solid var(--border-color) !important;
    border-radius: var(--radius-md) !important;
    padding: 1rem 1.25rem !important;
    box-shadow: var(--shadow-sm) !important;
}

[data-testid="stMetricLabel"] p {
    font-size: 0.95rem !important;
    font-weight: 600 !important;
    color: var(--text-muted) !important;
}

[data-testid="stMetricValue"] {
    font-size: clamp(1.35rem, 2.2vw, 1.75rem) !important;
    font-weight: 800 !important;
    color: var(--text-primary) !important;
}

/* Kartu Variabel */
.sms-var-card {
    border-radius: var(--radius-lg);
    padding: 1.15rem 1rem;
    min-height: 185px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: space-between;
    text-align: center;
    margin-bottom: 0.6rem;
    box-shadow: var(--shadow-sm);
    transition: transform 0.18s ease, box-shadow 0.18s ease;
}

.sms-var-card:hover {
    transform: translateY(-2px);
    box-shadow: var(--shadow-md);
}

.sms-var-icon-box {
    width: 52px;
    height: 52px;
    border-radius: 14px;
    display: flex;
    align-items: center;
    justify-content: center;
    margin: 0.35rem auto 0.5rem auto;
}

.sms-var-title {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.05rem;
    font-weight: 700;
    color: var(--text-primary);
    margin-bottom: 0.25rem;
}

.sms-var-desc {
    font-size: 0.92rem;
    line-height: 1.45;
    color: var(--text-secondary);
}

/* Responsif Tablet & Ponsel Pintar */
@media (max-width: 1024px) {
    .block-container {
        padding-left: 1.25rem !important;
        padding-right: 1.25rem !important;
    }

    [data-testid="stHorizontalBlock"] {
        flex-wrap: wrap !important;
        gap: 0.875rem !important;
    }

    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        flex: 1 1 calc(50% - 0.875rem) !important;
        min-width: 240px !important;
    }
}

@media (max-width: 640px) {
    .block-container {
        padding-top: 1rem !important;
        padding-bottom: 2.5rem !important;
        padding-left: 0.9rem !important;
        padding-right: 0.9rem !important;
    }

    .sms-navbar {
        padding: 0.75rem 0.9rem;
    }

    .sms-nav-links {
        width: 100%;
        justify-content: flex-start;
    }

    .sms-nav-link {
        flex: 1 1 auto;
        font-size: 0.9rem;
        padding: 0.4rem 0.7rem;
    }

    .sms-hero {
        padding: 1.25rem 1.15rem;
    }

    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        flex: 1 1 100% !important;
        min-width: 100% !important;
        width: 100% !important;
    }

    .sms-var-card {
        min-height: auto;
        padding: 1rem;
    }
}
</style>
""",
        unsafe_allow_html=True,
    )


def extract_spreadsheet_id(url: str) -> str:
    match = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", url.strip())
    if not match:
        raise ValueError(
            "Link Google Spreadsheet tidak valid. Pastikan link memiliki format "
            "https://docs.google.com/spreadsheets/d/..."
        )
    return match.group(1)


@st.cache_data(ttl=15, show_spinner=False)
def load_sheet_data(sheet_url: str, sheet_name: str) -> pd.DataFrame:
    spreadsheet_id = extract_spreadsheet_id(sheet_url)
    encoded_sheet = urllib.parse.quote(sheet_name)
    csv_url = (
        f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}"
        f"/gviz/tq?tqx=out:csv&sheet={encoded_sheet}"
    )

    df = pd.read_csv(csv_url)
    df.columns = [str(col).strip() for col in df.columns]
    df = df.dropna(how="all").reset_index(drop=True)

    non_numeric_cols = {"Waktu Aktual"}
    for col in df.columns:
        if col not in non_numeric_cols:
            if df[col].dtype == object:
                cleaned = df[col].astype(str).str.replace(",", ".", regex=False).str.strip()
                df[col] = pd.to_numeric(cleaned, errors="coerce")
            else:
                df[col] = pd.to_numeric(df[col], errors="coerce")

    if "No" not in df.columns:
        df.insert(0, "No", range(1, len(df) + 1))

    if "Interval Waktu (detik)" in df.columns:
        df["Interval Waktu (detik)"] = df["Interval Waktu (detik)"].fillna(0.0)
        df["Waktu Kumulatif (detik)"] = df["Interval Waktu (detik)"].cumsum()
        df["Waktu Kumulatif (menit)"] = (df["Waktu Kumulatif (detik)"] / 60.0).round(4)
    else:
        df["Interval Waktu (detik)"] = 0.0
        df["Waktu Kumulatif (detik)"] = 0.0
        df["Waktu Kumulatif (menit)"] = 0.0

    return df


def convert_series(series: pd.Series, variable: str, target: str) -> pd.Series:
    source = CONFIG[variable]["source_unit"]
    if source == target:
        return series
    rules = {
        ("Suhu", "°C", "°F"): lambda x: x * 9 / 5 + 32,
        ("Suhu", "°C", "K"): lambda x: x + 273.15,
        ("Tekanan", "Pa", "kPa"): lambda x: x / 1000.0,
        ("Tekanan", "Pa", "bar"): lambda x: x / 100000.0,
        ("Arus listrik", "A", "mA"): lambda x: x * 1000.0,
        ("Tegangan listrik", "V", "mV"): lambda x: x * 1000.0,
        ("Daya listrik", "W", "kW"): lambda x: x / 1000.0,
    }
    fn = rules.get((variable, source, target))
    if fn is None:
        raise ValueError("Konversi satuan tidak tersedia.")
    return fn(series)


inject_custom_ui_styles()

# Navigasi Utama yang Intuitif dan Konsisten
brand_svg = get_svg_icon("brand", color="#1D4ED8", size=24)
st.markdown(
    f"""
<nav class="sms-navbar" aria-label="Navigasi Utama">
<div class="sms-nav-brand">
{brand_svg}
<span>Smart Measurement System</span>
</div>
<div class="sms-nav-links">
<a class="sms-nav-link" href="#sumber-data">Database</a>
<a class="sms-nav-link" href="#pilih-variabel">Variabel</a>
<a class="sms-nav-link" href="#pengaturan-satuan">Satuan</a>
<a class="sms-nav-link" href="#ringkasan-hasil">Ringkasan</a>
<a class="sms-nav-link" href="#grafik-terpadu">Grafik</a>
<a class="sms-nav-link" href="#tabel-data">Tabel</a>
</div>
</nav>
""",
    unsafe_allow_html=True,
)

# Header Utama dengan Hierarki Visual Jelas
st.markdown(
    """
<header class="sms-hero">
<div class="sms-hero-badge">Pemantauan & Konversi Multi-Variabel</div>
<h1>Smart Measurement System</h1>
<p class="sms-readable-text">
Alur kerja: inputkan link data → pilih 1 atau lebih besaran → atur satuan konversi tiap besaran →
sesuaikan tampilan grafik terpadu dan kontrol sembunyikan/tampilkan variabel pengukuran.
</p>
</header>
""",
    unsafe_allow_html=True,
)

# Bagian Input Data yang Diketahui
st.markdown('<div id="sumber-data" class="sms-anchor"></div>', unsafe_allow_html=True)
with st.container(border=True):
    db_svg = get_svg_icon("database", color="#1D4ED8", size=22)
    st.markdown(
        f"""
<div style="display:flex;align-items:center;gap:0.6rem;margin-bottom:0.5rem;">
{db_svg}
<h2 style="margin:0;">Inputkan Data yang Diketahui</h2>
</div>
""",
        unsafe_allow_html=True,
    )
    col_url, col_sheet, col_btn = st.columns([3, 1.35, 1.05], vertical_alignment="bottom")
    with col_url:
        sheet_url = st.text_input(
            "Link Google Spreadsheet",
            value=DEFAULT_SHEET_URL,
            placeholder="Tempelkan link Google Spreadsheet di sini...",
        )
    with col_sheet:
        sheet_source = st.selectbox(
            "Pilih Sheet Database",
            options=["Data_Pengukuran", "konversi satuan"],
            index=0,
            help=(
                "'Data_Pengukuran' mengambil nilai sumber lalu dikonversi oleh program; "
                "'konversi satuan' mengambil langsung hasil konversi dari spreadsheet."
            ),
        )
    with col_btn:
        if st.button("Segarkan Data", type="primary", use_container_width=True):
            st.cache_data.clear()
            st.rerun()

raw_df = None
load_error = None
try:
    raw_df = load_sheet_data(sheet_url, sheet_source)
except Exception as exc:
    load_error = str(exc)

if load_error:
    st.error(
        f"Gagal memuat data dari Google Spreadsheet: {load_error}\n\n"
        "Pastikan link benar dan izin akses Google Spreadsheet sudah diatur ke "
        "**Siapa saja yang memiliki link → Pelihat**."
    )
    st.stop()

if raw_df is None or raw_df.empty:
    st.warning("Spreadsheet berhasil diakses, tetapi belum ada baris data pada sheet yang dipilih.")
    st.stop()

# 1. Pilih satu atau lebih variabel pengukuran
st.markdown('<div id="pilih-variabel" class="sms-anchor"></div>', unsafe_allow_html=True)
st.markdown("<div style='height:0.75rem;'></div>", unsafe_allow_html=True)

variable_names = list(CONFIG.keys())
if "selected_vars" not in st.session_state:
    st.session_state.selected_vars = ["Suhu"]

head_col1, head_col2, head_col3 = st.columns([3, 1.1, 1.1], vertical_alignment="center")
with head_col1:
    st.subheader("1. Pilih variabel pengukuran")
    st.caption("Pilih satu, beberapa, atau seluruh besaran yang ingin dianalisis.")
with head_col2:
    if st.button("Pilih Semua", type="primary", use_container_width=True):
        st.session_state.selected_vars = variable_names.copy()
        st.rerun()
with head_col3:
    if st.button("Reset (1 Variabel)", type="secondary", use_container_width=True):
        st.session_state.selected_vars = ["Suhu"]
        st.rerun()

cols = st.columns(5)
for col, name in zip(cols, variable_names):
    cfg = CONFIG[name]
    is_selected = name in st.session_state.selected_vars
    border_color = cfg["color"] if is_selected else "#CBD5E1"
    border_width = "2px" if is_selected else "1px"
    bg_color = cfg["soft_bg"] if is_selected else "#FFFFFF"
    badge_text = "AKTIF" if is_selected else "NONAKTIF"
    badge_bg = cfg["color"] if is_selected else "#64748B"
    icon_bg = "#FFFFFF" if is_selected else "#F1F5F9"
    var_svg = get_svg_icon(name, color=cfg["color"], size=28)

    with col:
        st.markdown(
            f"""
<div class="sms-var-card" style="border:{border_width} solid {border_color};background:{bg_color};">
<span style="display:inline-block;padding:3px 10px;border-radius:999px;font-size:0.75rem;font-weight:700;letter-spacing:0.04em;color:#FFFFFF;background:{badge_bg};">
{badge_text}
</span>
<div class="sms-var-icon-box" style="background:{icon_bg};border:1px solid {border_color}33;">
{var_svg}
</div>
<div>
<div class="sms-var-title">{name}</div>
<div class="sms-var-desc">{cfg['description']}</div>
</div>
</div>
""",
            unsafe_allow_html=True,
        )
        btn_label = f"Aktif: {name}" if is_selected else f"Pilih {name}"
        if st.button(
            btn_label,
            key=f"toggle_{name}",
            type="primary" if is_selected else "secondary",
            use_container_width=True,
        ):
            if is_selected:
                if len(st.session_state.selected_vars) > 1:
                    st.session_state.selected_vars.remove(name)
                    st.rerun()
                else:
                    st.toast("Minimal satu variabel pengukuran harus tetap aktif.", icon="⚠️")
            else:
                st.session_state.selected_vars.append(name)
                st.rerun()

selected_vars = [v for v in variable_names if v in st.session_state.selected_vars]

# 2 & 3. Pengaturan Satuan & Ringkasan Variabel Aktif
st.markdown('<div id="pengaturan-satuan" class="sms-anchor"></div>', unsafe_allow_html=True)
st.markdown("---")
left, right = st.columns([1.2, 1.8], gap="large")
total_rows = len(raw_df)

target_units = {}
with left:
    st.subheader("2. Pengaturan satuan & rentang data")
    for var in selected_vars:
        cfg = CONFIG[var]
        target_units[var] = st.selectbox(
            f"Satuan keluaran {var} (sumber: {cfg['source_unit']})",
            options=cfg["units"],
            key=f"unit_{var}",
        )

    if total_rows > 1:
        row_range = st.slider(
            "Rentang baris data (No)",
            min_value=1,
            max_value=total_rows,
            value=(1, total_rows),
        )
    else:
        row_range = (1, 1)

with right:
    st.subheader("3. Ringkasan variabel aktif")
    active_badges = "".join(
        f'<span style="display:inline-flex;align-items:center;gap:0.4rem;padding:0.4rem 0.95rem;'
        f'margin:0.25rem 0.5rem 0.25rem 0;border-radius:999px;background:{CONFIG[v]["color"]};'
        f'color:#FFFFFF;font-family:\'Plus Jakarta Sans\',sans-serif;font-size:0.9rem;font-weight:700;">'
        f'{v} ({target_units[v]})</span>'
        for v in selected_vars
    )
    st.markdown(
        f"""
<div style="border:1px solid #CBD5E1;border-radius:16px;padding:1.5rem;background:#FFFFFF;box-shadow:0 1px 3px rgba(15,23,42,0.06);">
<div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:1.15rem;font-weight:700;color:#0F172A;margin-bottom:0.75rem;">
Terpilih {len(selected_vars)} dari {len(variable_names)} besaran pengukuran:
</div>
<div style="margin-bottom:1rem;display:flex;flex-wrap:wrap;">{active_badges}</div>
<div style="font-size:0.95rem;color:#334155;padding-top:0.75rem;border-top:1px solid #E2E8F0;">
Sumber sheet: <strong style="color:#0F172A;">{sheet_source}</strong> &bull;
Rentang baris: <strong style="color:#0F172A;">{row_range[0]}–{row_range[1]}</strong> dari <strong style="color:#0F172A;">{total_rows} baris</strong>
</div>
</div>
""",
        unsafe_allow_html=True,
    )

filtered_df = raw_df.iloc[row_range[0] - 1 : row_range[1]].copy()

combined_df = pd.DataFrame({
    "No": filtered_df["No"].astype(int),
    "Waktu Aktual": filtered_df["Waktu Aktual"] if "Waktu Aktual" in filtered_df.columns else "-",
    "Interval Waktu (detik)": filtered_df["Interval Waktu (detik)"],
    "Waktu Kumulatif (detik)": filtered_df["Waktu Kumulatif (detik)"],
})

converted_cols_map = {}
raw_cols_map = {}

for var in selected_vars:
    cfg = CONFIG[var]
    t_unit = target_units[var]
    source_col = cfg["source_col"]
    target_col = cfg["unit_cols"][t_unit]

    if source_col not in filtered_df.columns:
        st.error(f"Kolom '{source_col}' tidak ditemukan pada sheet '{sheet_source}'.")
        st.stop()

    raw_series = filtered_df[source_col]
    if sheet_source == "konversi satuan" and target_col in filtered_df.columns:
        conv_series = filtered_df[target_col]
    else:
        conv_series = convert_series(raw_series, var, t_unit)

    display_col = f"{var} ({t_unit})"
    raw_display_col = f"{var} Asli ({cfg['source_unit']})"
    combined_df[display_col] = conv_series.round(6)
    converted_cols_map[var] = display_col
    raw_cols_map[var] = (raw_display_col, raw_series.round(6))

# 4. Ringkasan statistik per variabel terpilih
st.markdown('<div id="ringkasan-hasil" class="sms-anchor"></div>', unsafe_allow_html=True)
st.markdown("---")
st.subheader("4. Ringkasan hasil pengukuran")
for var in selected_vars:
    cfg = CONFIG[var]
    t_unit = target_units[var]
    col_name = converted_cols_map[var]
    valid_vals = combined_df[col_name].dropna()
    var_svg = get_svg_icon(var, color=cfg["color"], size=20)

    st.markdown(
        f"""
<div style="display:flex;align-items:center;gap:0.5rem;margin:0.75rem 0 0.5rem 0;">
{var_svg}
<span style="font-family:'Plus Jakarta Sans',sans-serif;font-size:1.05rem;font-weight:700;color:#0F172A;">
{var} ({t_unit})
</span>
</div>
""",
        unsafe_allow_html=True,
    )
    if valid_vals.empty:
        st.warning(f"Tidak ada data numerik yang valid untuk {var}.")
    else:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Data Valid", f"{len(valid_vals)} baris")
        m2.metric("Minimum", f"{valid_vals.min():.3f} {t_unit}")
        m3.metric("Maksimum", f"{valid_vals.max():.3f} {t_unit}")
        m4.metric("Rata-rata", f"{valid_vals.mean():.3f} {t_unit}")

# 5. Satu Grafik Terpadu dengan Kontrol Tampilan & Sembunyikan/Tampilkan per Besaran
st.markdown('<div id="grafik-terpadu" class="sms-anchor"></div>', unsafe_allow_html=True)
st.markdown("---")
st.subheader("5. Grafik pengukuran terpadu")

with st.container(border=True):
    st.markdown(
        '<div style="font-family:\'Plus Jakarta Sans\',sans-serif;font-weight:700;font-size:1.05rem;color:#0F172A;margin-bottom:0.5rem;">'
        "Penyesuaian tampilan & kontrol tampilkan/sembunyikan grafik"
        "</div>",
        unsafe_allow_html=True,
    )
    ctrl1, ctrl2, ctrl3 = st.columns(3)
    with ctrl1:
        default_scale_idx = 0 if len(selected_vars) > 1 else 2
        scale_mode = st.selectbox(
            "Mode skala sumbu-Y",
            options=[
                "Multi-Sumbu Y (Skala Asli)",
                "Normalisasi (0–100%)",
                "Satu Sumbu Y (Nilai Langsung)",
            ],
            index=default_scale_idx,
            help=(
                "'Multi-Sumbu Y' memberikan skala sumbu-Y masing-masing dalam 1 grafik; "
                "'Normalisasi (0–100%)' menyamakan seluruh kurva ke rentang 0–100%."
            ),
        )
    with ctrl2:
        chart_style = st.selectbox(
            "Bentuk tampilan kurva",
            options=["Garis + Titik", "Garis Saja", "Area"],
            index=0,
        )
    with ctrl3:
        x_axis_option = st.selectbox(
            "Sumbu-X grafik",
            options=["Waktu Aktual", "Waktu Kumulatif (detik)", "No"],
            index=0,
        )

    st.caption(
        "Centang besaran yang ingin ditampilkan pada grafik atau klik legenda di dalam grafik untuk menyembunyikannya:"
    )
    vis_cols = st.columns(len(selected_vars))
    visible_vars = []
    for idx, var in enumerate(selected_vars):
        with vis_cols[idx]:
            is_shown = st.checkbox(
                var,
                value=True,
                key=f"chart_vis_{var}",
            )
            if is_shown:
                visible_vars.append(var)

if not visible_vars:
    st.info(
        "Semua besaran sedang disembunyikan pada grafik. Centang minimal satu besaran di atas untuk menampilkannya."
    )
else:
    fig = go.Figure()

    trace_mode = "lines+markers" if chart_style == "Garis + Titik" else "lines"
    fill_mode = "tozeroy" if chart_style == "Area" else None

    use_multi_yaxis = (scale_mode == "Multi-Sumbu Y (Skala Asli)") and (len(visible_vars) > 1)
    use_normalized = scale_mode == "Normalisasi (0–100%)"

    for idx, var in enumerate(visible_vars):
        cfg = CONFIG[var]
        t_unit = target_units[var]
        col_name = converted_cols_map[var]
        y_actual = combined_df[col_name]

        if use_normalized:
            y_min, y_max = y_actual.min(), y_actual.max()
            if pd.notna(y_min) and pd.notna(y_max) and y_max != y_min:
                y_plot = ((y_actual - y_min) / (y_max - y_min)) * 100.0
            else:
                y_plot = pd.Series([50.0] * len(y_actual), index=y_actual.index)
            hover_tpl = (
                f"<b>{var}</b><br>"
                f"{x_axis_option}: %{{x}}<br>"
                f"Nilai asli: %{{customdata:.4f}} {t_unit}<br>"
                f"Skala relatif: %{{y:.1f}}%<extra></extra>"
            )
        else:
            y_plot = y_actual
            hover_tpl = (
                f"<b>{var}</b><br>"
                f"{x_axis_option}: %{{x}}<br>"
                f"Nilai: %{{y:.4f}} {t_unit}<extra></extra>"
            )

        trace_kwargs = dict(
            x=combined_df[x_axis_option],
            y=y_plot,
            customdata=y_actual,
            name=f"{var} ({t_unit})",
            mode=trace_mode,
            fill=fill_mode,
            line=dict(color=cfg["color"], width=2.75),
            marker=dict(size=7, color=cfg["color"], line=dict(width=1.5, color="#FFFFFF")),
            hovertemplate=hover_tpl,
        )

        if use_multi_yaxis:
            trace_kwargs["yaxis"] = "y" if idx == 0 else f"y{idx + 1}"

        fig.add_trace(go.Scatter(**trace_kwargs))

    layout_kwargs = dict(
        title=dict(
            text=f"Grafik Pengukuran Terpadu ({', '.join(visible_vars)}) terhadap {x_axis_option}",
            font=dict(family="Plus Jakarta Sans, sans-serif", size=17, color="#0F172A"),
        ),
        font=dict(family="Inter, sans-serif", size=13, color="#0F172A"),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#F8FAFC",
        height=490,
        hovermode="x unified" if not use_multi_yaxis else "closest",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.03,
            xanchor="left",
            x=0,
            font=dict(size=13, color="#0F172A"),
            itemclick="toggle",
            itemdoubleclick="toggleothers",
        ),
        margin=dict(l=24, r=24, t=95, b=40),
        xaxis=dict(
            title=dict(text=x_axis_option, font=dict(size=13, color="#334155")),
            gridcolor="#E2E8F0",
            linecolor="#CBD5E1",
            automargin=True,
        ),
    )

    if use_multi_yaxis:
        num_vars = len(visible_vars)
        num_left = (num_vars + 1) // 2
        num_right = num_vars // 2
        step = 0.065
        domain_left = step * max(0, num_left - 1)
        domain_right = 1.0 - step * max(0, num_right - 1)
        layout_kwargs["xaxis"]["domain"] = [domain_left, domain_right]

        left_slot = 0
        right_slot = 0
        for idx, var in enumerate(visible_vars):
            cfg = CONFIG[var]
            t_unit = target_units[var]
            axis_key = "yaxis" if idx == 0 else f"yaxis{idx + 1}"
            axis_title = f"{var} ({t_unit})"
            base_axis = dict(
                title=dict(text=axis_title, font=dict(color=cfg["color"], size=12)),
                tickfont=dict(color=cfg["color"], size=11),
                showgrid=(idx == 0),
                gridcolor="#E2E8F0",
                automargin=True,
            )

            if idx == 0:
                base_axis.update(anchor="x", side="left")
                left_slot += 1
            elif idx == 1:
                base_axis.update(anchor="x", side="right", overlaying="y")
                right_slot += 1
            elif idx % 2 == 0:
                pos = max(0.0, domain_left - step * left_slot)
                base_axis.update(anchor="free", side="left", overlaying="y", position=pos)
                left_slot += 1
            else:
                pos = min(1.0, domain_right + step * right_slot)
                base_axis.update(anchor="free", side="right", overlaying="y", position=pos)
                right_slot += 1

            layout_kwargs[axis_key] = base_axis
    elif use_normalized:
        layout_kwargs["yaxis"] = dict(
            title="Nilai Ternormalisasi (0–100%)",
            range=[-5, 105],
            gridcolor="#E2E8F0",
            automargin=True,
        )
    else:
        first_var = visible_vars[0]
        y_title = (
            f"{first_var} ({target_units[first_var]})"
            if len(visible_vars) == 1
            else "Nilai Pengukuran"
        )
        layout_kwargs["yaxis"] = dict(
            title=y_title,
            gridcolor="#E2E8F0",
            automargin=True,
        )

    fig.update_layout(**layout_kwargs)
    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "responsive": True,
            "displaylogo": False,
            "toImageButtonOptions": {"format": "svg", "filename": "grafik_pengukuran_terpadu"},
        },
    )

# 6. Tabel data hasil pengukuran
st.markdown('<div id="tabel-data" class="sms-anchor"></div>', unsafe_allow_html=True)
st.markdown("---")
st.subheader("6. Tabel data hasil pengukuran")

show_raw_cols = st.checkbox(
    "Sertakan kolom nilai asli sebelum konversi pada tabel",
    value=False,
)

table_df = combined_df.copy()
if show_raw_cols:
    for var in selected_vars:
        raw_col_name, raw_col_series = raw_cols_map[var]
        if raw_col_name not in table_df.columns:
            table_df[raw_col_name] = raw_col_series

st.dataframe(table_df, use_container_width=True, hide_index=True)

with st.expander("Lihat seluruh tabel mentah dari Google Spreadsheet"):
    st.dataframe(raw_df, use_container_width=True, hide_index=True)

st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
csv_data = table_df.to_csv(index=False).encode("utf-8-sig")
st.download_button(
    "Unduh Data Hasil (CSV)",
    data=csv_data,
    file_name="hasil_pengukuran_multi_variabel.csv",
    mime="text/csv",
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