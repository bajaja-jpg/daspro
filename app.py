import ast
import re

code = '''import io
import math
import re
import time
from urllib.parse import quote
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Smart Measurement System",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==============================================================================
# 1. HELPER RENDER HTML AMAN (MENCEGAH KODE HTML TAMPIL SEBAGAI TEKS MENTAH)
# ==============================================================================
def render_html(raw_html: str) -> None:
    """Membersihkan indentasi setiap baris sebelum dirender ke st.markdown agar
    parser CommonMark tidak pernah menganggap blok HTML sebagai blok kode."""
    cleaned = "\\n".join(line.strip() for line in raw_html.strip().splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def fmt_num(val, decimals: int = 2, suffix: str = "", comma_thousands: bool = False) -> str:
    """Memformat angka secara aman tanpa menampilkan NaN atau Inf di antarmuka."""
    if val is None or pd.isna(val) or np.isinf(val):
        return "—"
    fmt_spec = f",.{decimals}f" if comma_thousands else f".{decimals}f"
    formatted = f"{float(val):{fmt_spec}}"
    return f"{formatted} {suffix}".strip() if suffix else formatted


# ==============================================================================
# 2. SISTEM DESAIN & CSS GLOBAL (DARK INDUSTRIAL TELEMETRY UI)
# ==============================================================================
GLOBAL_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

:root {
    --bg-canvas: #090d16;
    --bg-sidebar: #0e1422;
    --bg-card: #121a2d;
    --bg-card-elevated: #172138;
    --bg-input: #0d1322;
    --border-subtle: #1e293b;
    --border-accent: rgba(59, 130, 246, 0.55);
    --text-primary: #f8fafc;
    --text-secondary: #94a3b8;
    --text-muted: #64748b;
    --accent-blue: #3b82f6;
    --accent-blue-dark: #1d4ed8;
    --accent-emerald: #10b981;
    --accent-amber: #f59e0b;
}

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

/* Kanvas Utama */
[data-testid="stAppViewContainer"] {
    background:
        radial-gradient(circle at 88% 8%, rgba(37, 99, 235, 0.09), transparent 36%),
        radial-gradient(circle at 12% 92%, rgba(99, 102, 241, 0.06), transparent 40%),
        var(--bg-canvas);
    color: var(--text-primary);
}

[data-testid="stHeader"] {
    background: rgba(9, 13, 22, 0.78);
    backdrop-filter: blur(12px);
}

.block-container {
    padding-top: 1.3rem;
    padding-bottom: 2.5rem;
    max-width: 1440px;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: var(--bg-sidebar);
    border-right: 1px solid var(--border-subtle);
}

[data-testid="stSidebar"] .block-container {
    padding-top: 1.1rem;
}

.sidebar-brand {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 4px 4px 14px 4px;
    margin-bottom: 10px;
    border-bottom: 1px solid var(--border-subtle);
}

.brand-icon-box {
    width: 38px;
    height: 38px;
    border-radius: 10px;
    background: linear-gradient(135deg, #60a5fa 0%, #2563eb 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 4px 14px rgba(37, 99, 235, 0.42);
    flex-shrink: 0;
}

.brand-title {
    font-size: 1.02rem;
    font-weight: 700;
    color: var(--text-primary);
    line-height: 1.2;
}

.brand-subtitle {
    font-size: 0.74rem;
    color: var(--text-secondary);
    margin-top: 2px;
}

.sidebar-section-label {
    font-size: 0.70rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--text-muted);
    margin: 14px 0 7px 4px;
}

/* Tombol Navigasi Sidebar (Kompatibel Lintas Versi Streamlit) */
[data-testid="stSidebar"] div.stButton > button {
    width: 100%;
    justify-content: flex-start !important;
    text-align: left !important;
    border-radius: 10px !important;
    padding: 0.54rem 0.82rem !important;
    margin-bottom: 2px !important;
    font-size: 0.84rem !important;
    transition: all 0.22s cubic-bezier(0.4, 0, 0.2, 1) !important;
}

[data-testid="stSidebar"] div.stButton > button p {
    margin: 0 !important;
    text-align: left !important;
    line-height: 1.35 !important;
}

[data-testid="stSidebar"] div.stButton > button[kind="secondary"],
[data-testid="stSidebar"] div.stButton > button[data-testid="baseButton-secondary"],
[data-testid="stSidebar"] div.stButton > button[data-testid="stBaseButton-secondary"] {
    background: transparent !important;
    border: 1px solid transparent !important;
    color: var(--text-secondary) !important;
    font-weight: 500 !important;
}

[data-testid="stSidebar"] div.stButton > button[kind="secondary"]:hover,
[data-testid="stSidebar"] div.stButton > button[data-testid="baseButton-secondary"]:hover,
[data-testid="stSidebar"] div.stButton > button[data-testid="stBaseButton-secondary"]:hover {
    background: rgba(59, 130, 246, 0.11) !important;
    border-color: rgba(59, 130, 246, 0.24) !important;
    color: var(--text-primary) !important;
    transform: translateX(3px);
}

[data-testid="stSidebar"] div.stButton > button[kind="primary"],
[data-testid="stSidebar"] div.stButton > button[data-testid="baseButton-primary"],
[data-testid="stSidebar"] div.stButton > button[data-testid="stBaseButton-primary"] {
    background: linear-gradient(90deg, rgba(37, 99, 235, 0.36) 0%, rgba(29, 78, 216, 0.16) 100%) !important;
    border: 1px solid var(--border-accent) !important;
    color: #ffffff !important;
    font-weight: 600 !important;
    box-shadow: 0 0 18px rgba(59, 130, 246, 0.20), inset 3px 0 0 var(--accent-blue) !important;
}

/* Tombol Area Utama (Sumber Data, Sensor, Aksi) */
section.main div.stButton > button,
[data-testid="stMain"] div.stButton > button {
    border-radius: 10px !important;
    font-size: 0.84rem !important;
    transition: all 0.22s cubic-bezier(0.4, 0, 0.2, 1) !important;
}

section.main div.stButton > button[kind="secondary"],
section.main div.stButton > button[data-testid="baseButton-secondary"],
section.main div.stButton > button[data-testid="stBaseButton-secondary"],
[data-testid="stMain"] div.stButton > button[kind="secondary"],
[data-testid="stMain"] div.stButton > button[data-testid="baseButton-secondary"],
[data-testid="stMain"] div.stButton > button[data-testid="stBaseButton-secondary"] {
    background-color: var(--bg-card) !important;
    border: 1px solid var(--border-subtle) !important;
    color: var(--text-secondary) !important;
}

section.main div.stButton > button[kind="secondary"]:hover,
section.main div.stButton > button[data-testid="baseButton-secondary"]:hover,
section.main div.stButton > button[data-testid="stBaseButton-secondary"]:hover,
[data-testid="stMain"] div.stButton > button[kind="secondary"]:hover,
[data-testid="stMain"] div.stButton > button[data-testid="baseButton-secondary"]:hover,
[data-testid="stMain"] div.stButton > button[data-testid="stBaseButton-secondary"]:hover {
    background-color: var(--bg-card-elevated) !important;
    border-color: var(--accent-blue) !important;
    color: var(--text-primary) !important;
}

section.main div.stButton > button[kind="primary"],
section.main div.stButton > button[data-testid="baseButton-primary"],
section.main div.stButton > button[data-testid="stBaseButton-primary"],
[data-testid="stMain"] div.stButton > button[kind="primary"],
[data-testid="stMain"] div.stButton > button[data-testid="baseButton-primary"],
[data-testid="stMain"] div.stButton > button[data-testid="stBaseButton-primary"] {
    background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%) !important;
    border: 1px solid #60a5fa !important;
    color: #ffffff !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 16px rgba(37, 99, 235, 0.34) !important;
}

/* Top Command Header */
.top-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    background: linear-gradient(180deg, rgba(23, 33, 56, 0.88) 0%, rgba(15, 23, 42, 0.88) 100%);
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    padding: 15px 20px;
    margin-bottom: 0.95rem;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.05);
}

.top-bar-title {
    font-size: 1.38rem;
    font-weight: 700;
    color: var(--text-primary);
    margin: 0;
    letter-spacing: -0.015em;
}

.top-bar-sub {
    font-size: 0.83rem;
    color: var(--text-secondary);
    margin: 3px 0 0 0;
}

.top-bar-right {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 9px;
}

.status-pill {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    background: #0b1120;
    border: 1px solid var(--border-subtle);
    border-radius: 999px;
    padding: 6px 13px;
    font-size: 0.78rem;
    color: #cbd5e1;
}

.status-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--accent-emerald);
    box-shadow: 0 0 8px var(--accent-emerald);
}

.author-chip {
    background: rgba(59, 130, 246, 0.14);
    border: 1px solid rgba(59, 130, 246, 0.35);
    color: #93c5fd;
    border-radius: 999px;
    padding: 6px 13px;
    font-size: 0.77rem;
    font-weight: 600;
}

/* Banner Deskripsi Sub-Modul */
.submodule-banner {
    background: linear-gradient(90deg, rgba(30, 58, 138, 0.24) 0%, rgba(18, 26, 45, 0.82) 100%);
    border: 1px solid rgba(59, 130, 246, 0.28);
    border-left: 4px solid var(--accent-blue);
    border-radius: 12px;
    padding: 12px 18px;
    margin-bottom: 0.95rem;
}

.submodule-banner-title {
    font-size: 0.96rem;
    font-weight: 700;
    color: var(--text-primary);
    margin: 0 0 3px 0;
}

.submodule-banner-desc {
    font-size: 0.82rem;
    color: var(--text-secondary);
    margin: 0;
    line-height: 1.45;
}

/* Bento Grid KPI Cards */
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(215px, 1fr));
    gap: 13px;
    margin-bottom: 1.05rem;
}

.kpi-card {
    background: linear-gradient(180deg, #152038 0%, #10182b 100%);
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    padding: 15px 17px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.05), 0 6px 16px rgba(0, 0, 0, 0.22);
    transition: border-color 0.22s ease, transform 0.22s ease;
}

.kpi-card:hover {
    border-color: rgba(59, 130, 246, 0.45);
    transform: translateY(-2px);
}

.kpi-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    color: var(--text-secondary);
    font-size: 0.80rem;
    font-weight: 500;
    margin-bottom: 8px;
}

.kpi-value {
    font-size: 1.58rem;
    font-weight: 700;
    color: var(--text-primary);
    font-variant-numeric: tabular-nums;
    line-height: 1.15;
    margin-bottom: 9px;
}

.kpi-footer {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 0.75rem;
    color: var(--text-muted);
}

.kpi-badge-green {
    background: rgba(16, 185, 129, 0.14);
    border: 1px solid rgba(16, 185, 129, 0.32);
    color: #34d399;
    padding: 2px 8px;
    border-radius: 6px;
    font-weight: 600;
}

.kpi-badge-blue {
    background: rgba(59, 130, 246, 0.15);
    border: 1px solid rgba(59, 130, 246, 0.35);
    color: #60a5fa;
    padding: 2px 8px;
    border-radius: 6px;
    font-weight: 600;
}

.kpi-badge-amber {
    background: rgba(245, 158, 11, 0.15);
    border: 1px solid rgba(245, 158, 11, 0.35);
    color: #fbbf24;
    padding: 2px 8px;
    border-radius: 6px;
    font-weight: 600;
}

/* Panel Status Telemetri Samping */
.status-panel {
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    padding: 15px 16px;
    height: 100%;
}

.status-panel-title {
    font-size: 0.92rem;
    font-weight: 700;
    color: var(--text-primary);
    margin-bottom: 11px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.status-item {
    background: #0b1120;
    border: 1px solid var(--border-subtle);
    border-radius: 10px;
    padding: 10px 12px;
    margin-bottom: 8px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
}

.status-item:last-child {
    margin-bottom: 0;
}

.status-item-label {
    font-size: 0.81rem;
    font-weight: 600;
    color: #e2e8f0;
}

.status-item-sub {
    font-size: 0.72rem;
    color: var(--text-muted);
    margin-top: 2px;
}

.status-item-val {
    font-size: 0.84rem;
    font-weight: 700;
    color: #34d399;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
}

/* Kartu Kanal Sensor di Mode Simulasi */
.sensor-card {
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    padding: 14px 15px;
    min-height: 124px;
    background: var(--bg-card);
    color: var(--text-primary);
    margin-bottom: 8px;
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}

.sensor-card.active {
    border: 1.5px solid var(--accent-blue);
    background: linear-gradient(145deg, rgba(37, 99, 235, 0.25) 0%, rgba(18, 26, 45, 0.96) 100%);
    box-shadow: 0 0 22px rgba(59, 130, 246, 0.24);
}

.sensor-card-tag {
    display: inline-block;
    font-size: 0.69rem;
    font-weight: 600;
    color: #60a5fa;
    background: rgba(59, 130, 246, 0.16);
    border: 1px solid rgba(59, 130, 246, 0.3);
    padding: 2px 8px;
    border-radius: 6px;
    margin-bottom: 7px;
}

.sensor-card.active .sensor-card-tag {
    background: #2563eb;
    color: #ffffff;
    border-color: #60a5fa;
}

.sensor-card-title {
    font-weight: 700;
    font-size: 0.96rem;
    color: var(--text-primary);
    margin-bottom: 4px;
}

.sensor-card-desc {
    font-size: 0.78rem;
    color: var(--text-secondary);
    line-height: 1.38;
}

/* Tab & Input Widgets */
div[data-baseweb="tab-list"] {
    gap: 8px;
    background-color: transparent;
    border-bottom: 1px solid var(--border-subtle);
    margin-bottom: 0.9rem;
}

button[data-baseweb="tab"] {
    background-color: var(--bg-card) !important;
    border: 1px solid var(--border-subtle) !important;
    border-bottom: none !important;
    border-radius: 10px 10px 0 0 !important;
    color: var(--text-secondary) !important;
    padding: 8px 16px !important;
    font-weight: 500 !important;
}

button[data-baseweb="tab"][aria-selected="true"] {
    background-color: var(--bg-card-elevated) !important;
    border-color: var(--border-accent) !important;
    color: #ffffff !important;
    font-weight: 600 !important;
}

div[data-baseweb="select"] > div,
div[data-baseweb="input"] > div {
    background-color: var(--bg-input) !important;
    border-color: var(--border-subtle) !important;
    color: var(--text-primary) !important;
    border-radius: 10px !important;
}

div[data-testid="stDataFrame"],
div[data-testid="stDataEditor"] {
    border: 1px solid var(--border-subtle);
    border-radius: 12px;
    overflow: hidden;
}

hr {
    border-color: var(--border-subtle) !important;
}

.lab-footer {
    text-align: center;
    padding: 12px 0 4px 0;
    color: var(--text-muted);
    font-size: 0.80rem;
}
</style>
"""

render_html(GLOBAL_CSS)


# ==============================================================================
# 3. KONFIGURASI GOOGLE SPREADSHEET & PARSER DATA MULTI-BLOK
# ==============================================================================
DEFAULT_GSHEET_URL = (
    "https://docs.google.com/spreadsheets/d/1WtZzNoRbFieGRijHyLtDKBjFnxPu56XXmb1_nt034dA/edit?usp=sharing"
)

ALL_GSHEET_TABS = [
    "Data Pengukuran",
    "Konversi Satuan",
    "1. Pengukuran Laju Aliran dengan Venturi",
    "2. Pengujian Rugi-Rugi Aliran pada Pipa - Material",
    "2. Pengujian Rugi-Rugi Aliran pada Pipa - Katup",
    "3. Fan - Venturi",
    "3. Fan - Pitot",
    "4. Pengukuran Aliran Tunak di Saluran Terbuka",
    "1. Perpindahan Panas Konduksi",
    "2. Perpindahan Panas Konveksi",
    "3. Perpindahan Panas Radiasi - Intensitas",
    "3. Perpindahan Panas Radiasi - Benda Hitam",
    "3. Perpindahan Panas Radiasi - Solar PV",
]

LEGACY_SHEET_ALIASES = {
    "MF1 Venturi": "1. Pengukuran Laju Aliran dengan Venturi",
    "MF2 Rugi Pipa Material": "2. Pengujian Rugi-Rugi Aliran pada Pipa - Material",
    "MF2 Rugi Pipa Katup": "2. Pengujian Rugi-Rugi Aliran pada Pipa - Katup",
    "MF3 Fan Venturi": "3. Fan - Venturi",
    "MF3 Fan Pitot": "3. Fan - Pitot",
    "MF4 Saluran Terbuka": "4. Pengukuran Aliran Tunak di Saluran Terbuka",
    "PP1 Konduksi": "1. Perpindahan Panas Konduksi",
    "PP2 Konveksi HE": "2. Perpindahan Panas Konveksi",
    "PP3 Radiasi Intensitas": "3. Perpindahan Panas Radiasi - Intensitas",
    "PP3 Radiasi Benda Hitam": "3. Perpindahan Panas Radiasi - Benda Hitam",
    "PP3 Radiasi Solar PV": "3. Perpindahan Panas Radiasi - Solar PV",
}

LEGACY_COLUMN_ALIASES = {
    "Kecepatan_Pompa_rpm": "Kecepatan Pompa (rpm)",
    "Q_Orifice_m3s": "Debit Orifice (m³/s)",
    "Venturi_h_m": "Beda Tinggi Venturi (m)",
    "Temp_Air_C": "Suhu Air (°C)",
    "Jenis_Pipa": "Jenis Pipa",
    "Panjang_Pipa_m": "Panjang Pipa (m)",
    "Diameter_Dalam_m": "Diameter Dalam (m)",
    "Debit_m3s": "Debit Aliran (m³/s)",
    "P1_bar": "Tekanan Masuk P1 (bar)",
    "P2_bar": "Tekanan Keluar P2 (bar)",
    "Bukaan_Katup_deg": "Bukaan Katup (°)",
    "Temp_C": "Suhu Udara (°C)",
    "Delta_P_s43_kPa": "Beda Tekanan Statis ΔP (kPa)",
    "Delta_P_venturi_kPa": "Beda Tekanan Venturi ΔP (kPa)",
    "Putaran_rpm": "Putaran Fan (rpm)",
    "Tegangan_V": "Tegangan Listrik (V)",
    "Arus_A": "Arus Listrik (A)",
    "Celah_Keluaran_cm": "Celah Keluaran (cm)",
    "P_s4_kPa": "Tekanan Statis Ps4 (kPa)",
    "Delta_P_pitot_kPa": "Beda Tekanan Pitot ΔP (kPa)",
    "Y_Pitot_cm": "Posisi Pitot Y (cm)",
    "Kondisi_Katup": "Kondisi Katup",
    "Jenis_Bendung": "Jenis Bendung",
    "Lebar_B_m": "Lebar Bendung B (m)",
    "Setengah_Sudut_alfa_deg": "Setengah Sudut α (°)",
    "Kenaikan_Air_H_m": "Tinggi Muka Air H (m)",
    "Volume_Tangki_L": "Volume Tangki (L)",
    "Waktu_Isi_s": "Waktu Pengisian (s)",
    "Waktu_menit": "Waktu (menit)",
    "T1_C": "Suhu T1 (°C)",
    "T2_C": "Suhu T2 (°C)",
    "V_Volt": "Tegangan Listrik (V)",
    "I_Amp": "Arus Listrik (A)",
    "Fluida_Panas": "Fluida Panas",
    "T_Dinding_Inner_C": "Suhu Dinding Dalam (°C)",
    "T_Dinding_Annulus_C": "Suhu Dinding Anulus (°C)",
    "Th1_C": "Suhu Masuk Panas Th1 (°C)",
    "Th2_C": "Suhu Keluar Panas Th2 (°C)",
    "Flow_Hot_GPM": "Debit Fluida Panas (GPM)",
    "Tc1_C": "Suhu Masuk Dingin Tc1 (°C)",
    "Tc2_C": "Suhu Keluar Dingin Tc2 (°C)",
    "Flow_Cold_GPM": "Debit Fluida Dingin (GPM)",
    "Titik_Lokasi": "Titik Lokasi",
    "Waktu_Pengamatan": "Waktu Pengamatan",
    "Intensitas_Radiasi_Wm2": "Intensitas Radiasi (W/m²)",
    "Temp_Sekitar_C": "Suhu Lingkungan (°C)",
    "Nama_Benda": "Nama Benda",
    "Temp_Benda_C": "Suhu Benda (°C)",
    "Temp_Panel_C": "Suhu Panel (°C)",
    "Iradiasi_Wm2": "Iradiasi Surya (W/m²)",
}


def extract_gsheet_id(url_or_id: str) -> str:
    s = str(url_or_id).strip()
    match = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", s)
    if match:
        return match.group(1)
    if re.match(r"^[a-zA-Z0-9-_]{20,}$", s):
        return s
    return ""


def build_direct_gsheet_url(url_or_id: str) -> str:
    sheet_id = extract_gsheet_id(url_or_id)
    if sheet_id:
        return f"https://docs.google.com/spreadsheets/d/{sheet_id}/edit?usp=sharing"
    return DEFAULT_GSHEET_URL


def detect_indonesian_locale(df: pd.DataFrame) -> bool:
    comma_decimal_count = 0
    dot_decimal_count = 0
    for col in df.columns:
        if df[col].dtype == object:
            for val in df[col].dropna().astype(str):
                s = val.strip().replace("\\xa0", "").replace(" ", "")
                if re.match(r"^[+-]?\\d{1,3}(\\.\\d{3})*,\\d+$", s) or re.match(r"^[+-]?\\d+,\\d+$", s):
                    comma_decimal_count += 1
                elif re.match(r"^[+-]?\\d+\\.\\d+$", s) and not re.match(r"^[+-]?[1-9]\\d{0,2}(\\.\\d{3})+$", s):
                    dot_decimal_count += 1
    return comma_decimal_count > 0 and comma_decimal_count >= dot_decimal_count


def parse_locale_number(val, is_id_locale: bool = False) -> float:
    if pd.isna(val):
        return np.nan
    if isinstance(val, (int, float, np.number)):
        return float(val)

    s = str(val).strip().replace("\\xa0", "").replace(" ", "")
    if s == "" or s.lower() in {"nan", "none", "null", "-", "#n/a", "#value!", "#ref!", "#div/0!"}:
        return np.nan

    has_dot = "." in s
    has_comma = "," in s

    if has_dot and has_comma:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif has_comma and not has_dot:
        s = s.replace(",", "") if s.count(",") > 1 else s.replace(",", ".")
    elif has_dot and not has_comma:
        if is_id_locale and re.match(r"^[+-]?\\d{1,3}(\\.\\d{3})+$", s):
            s = s.replace(".", "")
        elif not is_id_locale and re.match(r"^[+-]?[1-9]\\d{0,2}(\\.\\d{3})+$", s):
            s = s.replace(".", "")

    try:
        return float(s)
    except ValueError:
        return np.nan


def parse_smart_sheet(df_raw: pd.DataFrame, text_cols=None):
    if df_raw is None or df_raw.empty:
        return pd.DataFrame(), {}

    raw = df_raw.copy()
    raw.columns = [LEGACY_COLUMN_ALIASES.get(str(c).strip(), str(c).strip()) for c in raw.columns]

    extracted_params = {}
    if "Parameter" in raw.columns and "Nilai" in raw.columns:
        for p_name, p_val in zip(raw["Parameter"], raw["Nilai"]):
            p_str = str(p_name).strip() if not pd.isna(p_name) else ""
            if p_str and p_str.lower() not in {"nan", "parameter"}:
                num_v = parse_locale_number(p_val, is_id_locale=False)
                if not pd.isna(num_v):
                    extracted_params[p_str] = num_v

    first_col = raw.columns[0]
    cut_idx = len(raw)
    for idx, val in enumerate(raw[first_col]):
        cell_str = str(val).strip() if not pd.isna(val) else ""
        if idx > 0 and cell_str in {"No", "Parameter"}:
            cut_idx = idx
            break
        if cell_str == "Parameter":
            for sub_idx in range(idx + 1, len(raw)):
                p_name = str(raw.iloc[sub_idx, 0]).strip() if not pd.isna(raw.iloc[sub_idx, 0]) else ""
                p_val = raw.iloc[sub_idx, 1] if raw.shape[1] > 1 else np.nan
                if p_name and p_name.lower() != "nan":
                    num_v = parse_locale_number(p_val, is_id_locale=False)
                    if not pd.isna(num_v):
                        extracted_params[p_name] = num_v
            cut_idx = idx
            break

    data_part = raw.iloc[:cut_idx].copy()
    drop_cols = [
        c for c in data_part.columns
        if re.match(r"^Unnamed:\\s*\\d+$", str(c), flags=re.IGNORECASE)
        or str(c).strip() in {"Parameter", "Nilai"}
    ]
    data_part = data_part.drop(columns=drop_cols, errors="ignore")
    data_part = data_part.dropna(how="all").reset_index(drop=True)

    text_cols = set(text_cols or [])
    is_id = detect_indonesian_locale(data_part)

    for col in data_part.columns:
        if col in text_cols:
            cleaned_text = data_part[col].fillna("").astype(str).str.strip().str.replace("_", " ", regex=False)
            data_part[col] = cleaned_text
            continue

        if pd.api.types.is_numeric_dtype(data_part[col]):
            data_part[col] = pd.to_numeric(data_part[col], errors="coerce")
            continue

        parsed = data_part[col].apply(lambda v: parse_locale_number(v, is_id_locale=is_id))
        non_null_orig = data_part[col].dropna().astype(str).str.strip()
        non_null_orig = non_null_orig[non_null_orig != ""]

        if len(non_null_orig) > 0 and parsed.notna().sum() >= 0.7 * len(non_null_orig):
            data_part[col] = parsed
        else:
            data_part[col] = data_part[col].fillna("").astype(str).str.strip().str.replace("_", " ", regex=False)

    # Hapus baris kosong total pada kolom data utama, lalu rapikan penomoran 'No'
    non_no_cols = [c for c in data_part.columns if c != "No"]
    if non_no_cols:
        mask_has_data = data_part[non_no_cols].replace("", np.nan).notna().any(axis=1)
        data_part = data_part[mask_has_data].reset_index(drop=True)

    if "No" in data_part.columns and not data_part.empty:
        data_part["No"] = list(range(1, len(data_part) + 1))

    return data_part, extracted_params


def sanitize_dataframe(df: pd.DataFrame, text_cols=None) -> pd.DataFrame:
    cleaned_df, _ = parse_smart_sheet(df, text_cols=text_cols)
    return cleaned_df


def load_google_sheet(url: str, sheet_name: str, text_cols=None):
    sheet_id = extract_gsheet_id(url)
    if not sheet_id:
        raise ValueError("Tautan atau ID Google Spreadsheet tidak valid.")

    raw_sheet = str(sheet_name).strip()
    clean_sheet = LEGACY_SHEET_ALIASES.get(raw_sheet, raw_sheet)
    gviz_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv&sheet={quote(clean_sheet)}"

    req = Request(gviz_url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req, timeout=20) as resp:
        raw_bytes = resp.read()

    raw_text = raw_bytes.decode("utf-8-sig", errors="replace")
    if raw_text.lstrip().startswith("<!DOCTYPE html") or "<html" in raw_text[:300].lower():
        raise PermissionError(
            "Akses spreadsheet masih tertutup. Ubah setelan berbagi menjadi 'Siapa saja yang memiliki link dapat melihat'."
        )

    df_raw = pd.read_csv(io.StringIO(raw_text), dtype=str)
    if df_raw.empty:
        raise ValueError(f"Lembar kerja '{clean_sheet}' kosong atau tidak ditemukan.")

    return parse_smart_sheet(df_raw, text_cols=text_cols)


def validate_required_columns(df: pd.DataFrame, required_cols: list, expected_sheet: str):
    if df is None or df.empty:
        return False, "Belum ada data yang dimuat pada sub-modul ini."
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        return (
            False,
            f"Kolom wajib ({', '.join(missing)}) tidak tersedia pada tab aktif. "
            f"Gunakan tab **{expected_sheet}** untuk pengujian ini.",
        )
    return True, ""


def safe_div(num, den):
    num_arr = np.asarray(num, dtype=float)
    den_arr = np.asarray(den, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        res = np.where((den_arr != 0) & ~np.isnan(den_arr), num_arr / den_arr, np.nan)
    return res


def water_properties(temp_c: float):
    t_grid = np.array([20.0, 25.0, 30.0, 35.0, 40.0])
    rho_grid = np.array([998.2, 997.0, 995.6, 994.0, 992.2])
    nu_grid = np.array([1.004e-6, 0.890e-6, 0.801e-6, 0.724e-6, 0.658e-6])
    t_val = 25.0 if pd.isna(temp_c) else float(temp_c)
    return float(np.interp(t_val, t_grid, rho_grid)), float(np.interp(t_val, t_grid, nu_grid))


def air_density(temp_c: float, p_atm_kpa: float = 98.8, r_gas: float = 287.05) -> float:
    t_val = 27.5 if pd.isna(temp_c) else float(temp_c)
    return (p_atm_kpa * 1000.0) / (r_gas * (t_val + 273.15))


# ==============================================================================
# 4. KOMPONEN VISUAL GRAFIK & KARTU TELEMETRI
# ==============================================================================
def style_plotly(fig: go.Figure, height: int = 370, area_fill: bool = False) -> go.Figure:
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor="#121a2d",
        plot_bgcolor="#0c1220",
        margin=dict(l=18, r=18, t=50, b=18),
        font=dict(family="Inter, sans-serif", size=12, color="#cbd5e1"),
        title=dict(font=dict(size=14, color="#f8fafc"), x=0.02),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=11, color="#94a3b8"),
        ),
        colorway=["#3b82f6", "#818cf8", "#22d3ee", "#34d399", "#f59e0b", "#f472b6"],
    )
    fig.update_xaxes(
        showgrid=True,
        gridcolor="rgba(148, 163, 184, 0.10)",
        zeroline=False,
        linecolor="#1e293b",
        tickfont=dict(color="#94a3b8"),
    )
    fig.update_yaxes(
        showgrid=True,
        gridcolor="rgba(148, 163, 184, 0.10)",
        zeroline=False,
        linecolor="#1e293b",
        tickfont=dict(color="#94a3b8"),
    )
    if area_fill and len(fig.data) == 1:
        fig.update_traces(
            fill="tozeroy",
            fillcolor="rgba(59, 130, 246, 0.15)",
            line=dict(color="#3b82f6", width=2.5),
        )
    return fig


def render_kpi_cards(cards: list) -> None:
    html_items = []
    for c in cards:
        badge_cls = c.get("badge_cls", "kpi-badge-green")
        icon = c.get("icon", "◈")
        html_items.append(
            f'<div class="kpi-card">'
            f'<div class="kpi-header"><span>{icon} &nbsp;{c["label"]}</span><span style="color:#475569;">⋮</span></div>'
            f'<div class="kpi-value">{c["value"]}</div>'
            f'<div class="kpi-footer"><span class="{badge_cls}">{c["badge"]}</span><span>{c["sub"]}</span></div>'
            f'</div>'
        )
    render_html(f'<div class="kpi-grid">{"".join(html_items)}</div>')


def render_status_panel(title: str, tag: str, items: list) -> None:
    rows_html = []
    for it in items:
        val_color = it.get("color", "#34d399")
        rows_html.append(
            f'<div class="status-item">'
            f'<div><div class="status-item-label">{it["label"]}</div><div class="status-item-sub">{it["sub"]}</div></div>'
            f'<div class="status-item-val" style="color:{val_color};">{it["val"]}</div>'
            f'</div>'
        )
    render_html(
        f'<div class="status-panel">'
        f'<div class="status-panel-title"><span>{title}</span>'
        f'<span style="font-size:0.75rem;color:#60a5fa;font-weight:600;">{tag}</span></div>'
        f'{"".join(rows_html)}'
        f'</div>'
    )


def filter_weir_subdataset(df: pd.DataFrame, weir_mode: str) -> pd.DataFrame:
    if df is None or df.empty or "Jenis Bendung" not in df.columns:
        return df
    jenis_lower = df["Jenis Bendung"].astype(str).str.strip().str.lower()
    if weir_mode == "persegi":
        return df[jenis_lower.str.contains("persegi")].reset_index(drop=True)
    if weir_mode == "segitiga":
        return df[jenis_lower.str.contains("segitiga") | jenis_lower.str.contains("v")].reset_index(drop=True)
    return df.reset_index(drop=True)


# ==============================================================================
# 5. DATASET STANDAR PRAKTIKUM (SELARAS DENGAN 13 TAB SPREADSHEET TERBARU)
# ==============================================================================
def get_builtin_data(tab_name: str, weir_filter: str = None) -> pd.DataFrame:
    if tab_name == "Data Pengukuran":
        return pd.DataFrame({
            "No": list(range(1, 16)),
            "Waktu Aktual": [f"2026-12-05 08:00:{i*5:02d}" if i < 12 else f"2026-12-05 08:01:{(i-12)*5:02d}" for i in range(15)],
            "Interval Waktu (detik)": [0] + [5] * 14,
            "Suhu (°C)": [25.10, 25.25, 25.40, 25.35, 25.50, 25.62, 25.70, 25.65, 25.80, 25.92, 26.05, 26.12, 26.08, 26.20, 26.30],
            "Tekanan (Pa)": [101325.0, 101340.0, 101310.0, 101355.0, 101380.0, 101395.0, 101410.0, 101400.0, 101425.0, 101450.0, 101435.0, 101460.0, 101475.0, 101490.0, 101505.0],
            "Arus Listrik (A)": [2.01, 2.04, 1.98, 2.05, 2.10, 2.08, 2.12, 2.15, 2.11, 2.18, 2.14, 2.20, 2.16, 2.22, 2.25],
            "Tegangan Listrik (V)": [12.05, 12.02, 11.98, 12.10, 12.15, 12.12, 12.08, 12.18, 12.14, 12.20, 12.16, 12.22, 12.19, 12.25, 12.28],
            "Daya Listrik (W)": [24.22, 24.52, 23.72, 24.81, 25.52, 25.21, 25.61, 26.19, 25.62, 26.60, 26.02, 26.88, 26.33, 27.20, 27.61],
        })
    if tab_name == "Konversi Satuan":
        base = get_builtin_data("Data Pengukuran")
        return pd.DataFrame({
            "No": base["No"],
            "Waktu Aktual": base["Waktu Aktual"],
            "Interval Waktu (detik)": base["Interval Waktu (detik)"],
            "Suhu (°C)": base["Suhu (°C)"],
            "Suhu (°F)": np.round(base["Suhu (°C)"] * 9.0 / 5.0 + 32.0, 2),
            "Suhu (K)": np.round(base["Suhu (°C)"] + 273.15, 2),
            "Tekanan (Pa)": base["Tekanan (Pa)"],
            "Tekanan (kPa)": np.round(base["Tekanan (Pa)"] / 1000.0, 3),
            "Tekanan (bar)": np.round(base["Tekanan (Pa)"] / 100000.0, 5),
            "Arus Listrik (A)": base["Arus Listrik (A)"],
            "Arus Listrik (mA)": np.round(base["Arus Listrik (A)"] * 1000.0, 1),
            "Tegangan Listrik (V)": base["Tegangan Listrik (V)"],
            "Tegangan Listrik (mV)": np.round(base["Tegangan Listrik (V)"] * 1000.0, 1),
            "Daya Listrik (W)": base["Daya Listrik (W)"],
            "Daya Listrik (kW)": np.round(base["Daya Listrik (W)"] / 1000.0, 5),
        })
    if tab_name == "1. Pengukuran Laju Aliran dengan Venturi":
        return pd.DataFrame({
            "No": [1, 2, 3, 4, 5, 6, 7, 8],
            "Kecepatan Pompa (rpm)": [1200, 1400, 1600, 1800, 2000, 2200, 2400, 2600],
            "Debit Orifice (m³/s)": [0.000455, 0.000577, 0.000701, 0.000819, 0.000935, 0.001050, 0.001172, 0.001283],
            "Beda Tinggi Venturi (m)": [0.045, 0.072, 0.105, 0.142, 0.185, 0.232, 0.285, 0.340],
            "Suhu Air (°C)": [26.5, 26.8, 26.9, 27.1, 27.3, 27.3, 27.5, 27.8],
        })
    if tab_name == "2. Pengujian Rugi-Rugi Aliran pada Pipa - Material":
        return pd.DataFrame({
            "No": list(range(1, 13)),
            "Jenis Pipa": ["PVC"] * 3 + ["Akrilik"] * 3 + ["Tembaga"] * 3 + ["Galvanis"] * 3,
            "Panjang Pipa (m)": [2.0] * 12,
            "Diameter Dalam (m)": [0.0254] * 3 + [0.0240] * 3 + [0.0220] * 3 + [0.0254] * 3,
            "Debit Aliran (m³/s)": [0.00035, 0.00055, 0.00075] * 4,
            "Tekanan Masuk P1 (bar)": [2.008, 2.098, 2.188] * 4,
            "Tekanan Keluar P2 (bar)": [2.003, 2.087, 2.169, 2.002, 2.084, 2.163, 1.998, 2.077, 2.151, 2.001, 2.082, 2.159],
        })
    if tab_name == "2. Pengujian Rugi-Rugi Aliran pada Pipa - Katup":
        return pd.DataFrame({
            "No": list(range(1, 11)),
            "Jenis Pipa": ["PVC"] * 5 + ["Galvanis"] * 5,
            "Bukaan Katup (°)": [15, 30, 45, 60, 75] * 2,
            "Debit Aliran (m³/s)": [0.00028, 0.00042, 0.00056, 0.00068, 0.00078] * 2,
            "Tekanan Masuk P1 (bar)": [2.200, 2.125, 2.050, 1.975, 1.900] * 2,
            "Tekanan Keluar P2 (bar)": [2.172, 2.100, 2.028, 1.957, 1.883, 2.171, 2.099, 2.025, 1.952, 1.874],
        })
    if tab_name == "3. Fan - Venturi":
        return pd.DataFrame({
            "No": list(range(1, 16)),
            "Suhu Udara (°C)": [27.2] * 3 + [27.4] * 3 + [27.6] * 3 + [27.8] * 3 + [28.0] * 3,
            "Beda Tekanan Statis ΔP (kPa)": [0.0248, 0.0203, 0.0160, 0.0965, 0.0816, 0.0648, 0.2236, 0.1795, 0.1424, 0.3874, 0.3211, 0.2554, 0.6183, 0.5145, 0.3936],
            "Beda Tekanan Venturi ΔP (kPa)": [0.0018, 0.0079, 0.0158, 0.0073, 0.0326, 0.0649, 0.0164, 0.0708, 0.1409, 0.0289, 0.1297, 0.2529, 0.0447, 0.1966, 0.4029],
            "Putaran Fan (rpm)": [500] * 3 + [1000] * 3 + [1500] * 3 + [2000] * 3 + [2500] * 3,
            "Tegangan Listrik (V)": [80.0] * 3 + [115.0] * 3 + [150.0] * 3 + [185.0] * 3 + [220.0] * 3,
            "Arus Listrik (A)": [0.67, 0.75, 0.83, 1.04, 1.12, 1.20, 1.55, 1.63, 1.71, 2.17, 2.25, 2.33, 2.89, 2.97, 3.05],
            "Celah Keluaran (cm)": [2, 6, 10] * 5,
        })
    if tab_name == "3. Fan - Pitot":
        return pd.DataFrame({
            "No": list(range(1, 25)),
            "Suhu Udara (°C)": [27.3] * 6 + [27.6] * 6 + [27.9] * 6 + [27.9] * 6,
            "Tekanan Statis Ps4 (kPa)": [0.0163] * 6 + [0.1462] * 6 + [0.4062] * 6 + [0.2925] * 6,
            "Beda Tekanan Pitot ΔP (kPa)": [
                0.0073, 0.0073, 0.0066, 0.0058, 0.0046, 0.0029,
                0.0678, 0.0621, 0.0603, 0.0520, 0.0399, 0.0264,
                0.1875, 0.1754, 0.1658, 0.1447, 0.1158, 0.0757,
                0.2513, 0.2463, 0.2263, 0.1957, 0.1562, 0.1032,
            ],
            "Putaran Fan (rpm)": [500] * 6 + [1500] * 6 + [2500] * 6 + [2500] * 6,
            "Tegangan Listrik (V)": [80.8] * 6 + [150.4] * 6 + [220.0] * 6 + [220.0] * 6,
            "Arus Listrik (A)": [0.67] * 6 + [1.58] * 6 + [2.98] * 6 + [2.98] * 6,
            "Posisi Pitot Y (cm)": [0, 1, 2, 3, 4, 5] * 4,
            "Kondisi Katup": ["Terbuka"] * 18 + ["No Valve"] * 6,
        })
    if tab_name == "4. Pengukuran Aliran Tunak di Saluran Terbuka":
        full_df = pd.DataFrame({
            "No": list(range(1, 11)),
            "Jenis Bendung": ["Persegi"] * 5 + ["Segitiga V"] * 5,
            "Lebar Bendung B (m)": [0.05] * 5 + [0.00] * 5,
            "Setengah Sudut α (°)": [0.0] * 5 + [30.0] * 5,
            "Tinggi Muka Air H (m)": [0.015, 0.022, 0.030, 0.038, 0.046, 0.025, 0.035, 0.045, 0.055, 0.065],
            "Volume Tangki (L)": [15.0] * 5 + [10.0] * 5,
            "Waktu Pengisian (s)": [89.13, 50.33, 32.03, 22.40, 16.86, 125.17, 54.57, 28.92, 17.28, 11.64],
        })
        if weir_filter in {"persegi", "segitiga"}:
            sub = filter_weir_subdataset(full_df, weir_filter)
            sub["No"] = list(range(1, len(sub) + 1))
            return sub
        return full_df
    if tab_name == "1. Perpindahan Panas Konduksi":
        return pd.DataFrame({
            "No": list(range(1, 17)),
            "Waktu (menit)": list(range(0, 16)),
            "Suhu T1 (°C)": [28.3, 36.8, 43.8, 49.3, 54.0, 57.3, 59.8, 62.2, 63.8, 65.3, 66.0, 66.9, 67.5, 67.8, 68.6, 68.9],
            "Suhu T2 (°C)": [27.5, 30.5, 32.9, 35.2, 37.0, 38.4, 39.8, 40.9, 42.0, 42.4, 43.0, 43.5, 43.6, 44.3, 44.6, 45.2],
            "Tegangan Listrik (V)": [84.9, 85.1, 85.0, 84.6, 85.3, 85.2, 85.2, 84.7, 85.4, 84.6, 85.2, 85.7, 84.7, 84.8, 85.0, 84.8],
            "Arus Listrik (A)": [0.412, 0.420, 0.415, 0.422, 0.415, 0.428, 0.416, 0.418, 0.424, 0.414, 0.421, 0.427, 0.412, 0.421, 0.421, 0.424],
        })
    if tab_name == "2. Perpindahan Panas Konveksi":
        return pd.DataFrame({
            "No": list(range(1, 9)),
            "Fluida Panas": ["Air"] * 8,
            "Suhu Dinding Dalam (°C)": [66.8, 65.6, 64.6, 63.7, 63.0, 62.5, 62.2, 62.0],
            "Suhu Dinding Anulus (°C)": [34.2, 34.3, 34.4, 34.7, 34.8, 34.9, 35.0, 35.0],
            "Suhu Masuk Panas Th1 (°C)": [78.5, 76.8, 75.2, 73.9, 72.8, 72.0, 71.5, 71.2],
            "Suhu Keluar Panas Th2 (°C)": [64.2, 63.5, 62.9, 62.5, 62.2, 62.0, 61.8, 61.7],
            "Debit Fluida Panas (GPM)": [1.2] * 8,
            "Suhu Masuk Dingin Tc1 (°C)": [26.4, 26.8, 27.3, 27.8, 28.2, 28.5, 28.7, 28.8],
            "Suhu Keluar Dingin Tc2 (°C)": [35.6, 35.4, 35.2, 35.1, 35.0, 34.9, 34.9, 34.8],
            "Debit Fluida Dingin (GPM)": [1.8] * 8,
        })
    if tab_name == "3. Perpindahan Panas Radiasi - Intensitas":
        lokasi = [
            "Titik 1 (Lapangan Terbuka)",
            "Titik 2 (Atap Gedung)",
            "Titik 3 (Halaman Parkir)",
            "Titik 4 (Koridor Semi-Terbuka)",
            "Titik 5 (Bawah Pohon)",
            "Titik 6 (Teras Lab)",
        ]
        waktu = ["10:00:00", "10:05:00", "10:10:00", "10:15:00"]
        intensitas = [
            850.1, 904.4, 824.2, 412.4, 247.0, 532.8,
            876.1, 939.7, 842.8, 414.5, 266.1, 547.0,
            893.5, 966.0, 853.2, 436.8, 266.5, 549.9,
            932.2, 986.9, 888.1, 455.9, 261.4, 563.7,
        ]
        temp = [
            32.4, 32.6, 32.3, 30.6, 30.0, 31.1,
            32.7, 32.9, 32.5, 30.8, 30.2, 31.3,
            32.9, 33.2, 32.7, 31.0, 30.4, 31.5,
            33.2, 33.4, 33.0, 31.3, 30.5, 31.7,
        ]
        return pd.DataFrame({
            "No": list(range(1, 25)),
            "Titik Lokasi": lokasi * 4,
            "Waktu Pengamatan": [w for w in waktu for _ in range(6)],
            "Intensitas Radiasi (W/m²)": intensitas,
            "Suhu Lingkungan (°C)": temp,
        })
    if tab_name == "3. Perpindahan Panas Radiasi - Benda Hitam":
        benda = ["Pelat Besi Hitam", "Pelat Aluminium Hitam", "Pelat Tembaga Hitam", "Pelat Akrilik Hitam", "Pelat Kayu Hitam"]
        waktu = ["0 menit", "10 menit", "20 menit", "30 menit", "40 menit"]
        irad = [840.0] * 5 + [865.0] * 5 + [890.0] * 5 + [905.0] * 5 + [895.0] * 5
        tb = [
            30.0, 30.0, 30.2, 30.3, 30.3,
            37.5, 38.5, 39.3, 36.0, 35.8,
            41.3, 42.8, 43.5, 39.5, 37.9,
            43.6, 45.7, 46.4, 41.1, 39.2,
            44.6, 47.3, 48.1, 42.1, 40.6,
        ]
        ts = [30.2] * 5 + [30.6] * 5 + [31.0] * 5 + [31.4] * 5 + [31.8] * 5
        return pd.DataFrame({
            "No": list(range(1, 26)),
            "Nama Benda": benda * 5,
            "Waktu Pengamatan": [w for w in waktu for _ in range(5)],
            "Intensitas Radiasi (W/m²)": irad,
            "Suhu Benda (°C)": tb,
            "Suhu Lingkungan (°C)": ts,
        })
    if tab_name == "3. Perpindahan Panas Radiasi - Solar PV":
        return pd.DataFrame({
            "No": list(range(1, 9)),
            "Waktu Pengamatan": ["09:30:00", "09:45:00", "10:00:00", "10:15:00", "10:30:00", "10:45:00", "11:00:00", "11:15:00"],
            "Suhu Lingkungan (°C)": [28.5, 29.1, 29.8, 30.4, 31.0, 31.6, 32.1, 32.0],
            "Suhu Panel (°C)": [43.9, 46.1, 48.6, 50.7, 52.8, 54.5, 55.6, 54.6],
            "Iradiasi Surya (W/m²)": [640.0, 710.0, 785.0, 845.0, 910.0, 955.0, 980.0, 940.0],
            "Tegangan Output (V)": [20.13, 19.92, 19.80, 19.66, 19.45, 19.41, 19.35, 19.44],
            "Arus Output (A)": [2.06, 2.23, 2.48, 2.71, 2.92, 3.06, 3.21, 3.02],
        })
    return pd.DataFrame()


# ==============================================================================
# 6. FUNGSI KALKULASI TEKNIK (8 MODUL PRAKTIKUM)
# ==============================================================================
def process_monitoring_umum(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "Suhu (°C)" in out.columns:
        out["Suhu (°F)"] = np.round(out["Suhu (°C)"] * 9.0 / 5.0 + 32.0, 2)
        out["Suhu (K)"] = np.round(out["Suhu (°C)"] + 273.15, 2)
    if "Tekanan (Pa)" in out.columns:
        out["Tekanan (kPa)"] = np.round(out["Tekanan (Pa)"] / 1000.0, 3)
        out["Tekanan (bar)"] = np.round(out["Tekanan (Pa)"] / 100000.0, 5)
    if "Arus Listrik (A)" in out.columns:
        out["Arus Listrik (mA)"] = np.round(out["Arus Listrik (A)"] * 1000.0, 1)
    if "Tegangan Listrik (V)" in out.columns:
        out["Tegangan Listrik (mV)"] = np.round(out["Tegangan Listrik (V)"] * 1000.0, 1)
    if "Daya Listrik (W)" in out.columns:
        out["Daya Listrik (kW)"] = np.round(out["Daya Listrik (W)"] / 1000.0, 5)
    elif "Tegangan Listrik (V)" in out.columns and "Arus Listrik (A)" in out.columns:
        out["Daya Listrik (W)"] = np.round(out["Tegangan Listrik (V)"] * out["Arus Listrik (A)"], 3)
        out["Daya Listrik (kW)"] = np.round(out["Daya Listrik (W)"] / 1000.0, 5)
    return out


def calc_mf1_venturi(df: pd.DataFrame, d1_m: float, d2_m: float, cd_venturi: float, rho_air: float = 997.0) -> pd.DataFrame:
    out = df.copy()
    g = 9.81
    a1 = math.pi * (d1_m ** 2) / 4.0
    a2 = math.pi * (d2_m ** 2) / 4.0
    beta = d2_m / d1_m if d1_m > 0 else np.nan
    denom_geom = max(1e-12, 1.0 - beta ** 4) if not pd.isna(beta) else np.nan

    h_venturi = pd.to_numeric(out["Beda Tinggi Venturi (m)"], errors="coerce")
    q_orifice = pd.to_numeric(out["Debit Orifice (m³/s)"], errors="coerce")
    temp_c = pd.to_numeric(out["Suhu Air (°C)"], errors="coerce") if "Suhu Air (°C)" in out.columns else pd.Series(27.0, index=out.index)

    dp_pa = rho_air * g * np.maximum(0.0, h_venturi)
    q_teori = a2 * np.sqrt((2.0 * g * np.maximum(0.0, h_venturi)) / denom_geom)
    q_aktual = cd_venturi * q_teori
    v1 = safe_div(q_aktual, a1)
    v2 = safe_div(q_aktual, a2)
    selisih_pct = safe_div(np.abs(q_orifice - q_aktual), q_orifice) * 100.0

    re_list = []
    for t_val, v_val in zip(temp_c, v2):
        _, nu = water_properties(t_val)
        re_list.append((v_val * d2_m / nu) if (not pd.isna(v_val) and nu > 0) else np.nan)

    out["Beda Tekanan Venturi ΔP (Pa)"] = np.round(dp_pa, 3)
    out["Debit Teoritis Venturi (m³/s)"] = np.round(q_teori, 6)
    out["Debit Aktual Venturi (m³/s)"] = np.round(q_aktual, 6)
    out["Debit Aktual Venturi (L/s)"] = np.round(q_aktual * 1000.0, 4)
    out["Kecepatan Aliran Pipa V1 (m/s)"] = np.round(v1, 4)
    out["Kecepatan Leher Venturi V2 (m/s)"] = np.round(v2, 4)
    out["Selisih Debit vs Orifice (%)"] = np.round(selisih_pct, 2)
    out["Bilangan Reynolds Leher"] = np.round(re_list, 1)
    return out


def calc_mf2_material(df: pd.DataFrame, rho_air: float = 997.0, nu_air: float = 8.9e-7) -> pd.DataFrame:
    out = df.copy()
    g = 9.81

    L = pd.to_numeric(out["Panjang Pipa (m)"], errors="coerce")
    D = pd.to_numeric(out["Diameter Dalam (m)"], errors="coerce")
    Q = pd.to_numeric(out["Debit Aliran (m³/s)"], errors="coerce")
    P1 = pd.to_numeric(out["Tekanan Masuk P1 (bar)"], errors="coerce")
    P2 = pd.to_numeric(out["Tekanan Keluar P2 (bar)"], errors="coerce")

    A = math.pi * (D ** 2) / 4.0
    V = safe_div(Q, A)
    dp_pa = np.maximum(0.0, (P1 - P2) * 1e5)
    hf = safe_div(dp_pa, rho_air * g)
    f_darcy = safe_div(hf * 2.0 * g * D, L * (V ** 2))
    Re = safe_div(V * D, nu_air)

    jenis_aliran = []
    for re_val in Re:
        if pd.isna(re_val):
            jenis_aliran.append("-")
        elif re_val < 2300:
            jenis_aliran.append("Laminer")
        elif re_val <= 4000:
            jenis_aliran.append("Transisi")
        else:
            jenis_aliran.append("Turbulen")

    out["Luas Penampang A (m²)"] = np.round(A, 6)
    out["Kecepatan Aliran v (m/s)"] = np.round(V, 4)
    out["Bilangan Reynolds (Re)"] = np.round(Re, 1)
    out["Jenis Aliran"] = jenis_aliran
    out["Penurunan Tekanan ΔP (Pa)"] = np.round(dp_pa, 2)
    out["Head Loss Mayor hf (m)"] = np.round(hf, 5)
    out["Faktor Gesekan Darcy (f)"] = np.round(f_darcy, 5)
    return out


def calc_mf2_katup(df: pd.DataFrame, d_katup_m: float = 0.0254, rho_air: float = 997.0) -> pd.DataFrame:
    out = df.copy()
    g = 9.81
    A = math.pi * (d_katup_m ** 2) / 4.0

    Q = pd.to_numeric(out["Debit Aliran (m³/s)"], errors="coerce")
    P1 = pd.to_numeric(out["Tekanan Masuk P1 (bar)"], errors="coerce")
    P2 = pd.to_numeric(out["Tekanan Keluar P2 (bar)"], errors="coerce")

    V = safe_div(Q, A)
    dp_pa = np.maximum(0.0, (P1 - P2) * 1e5)
    hm = safe_div(dp_pa, rho_air * g)
    kl = safe_div(hm * 2.0 * g, V ** 2)

    out["Kecepatan Aliran v (m/s)"] = np.round(V, 4)
    out["Penurunan Tekanan Katup ΔP (Pa)"] = np.round(dp_pa, 2)
    out["Head Loss Minor hm (m)"] = np.round(hm, 5)
    out["Koefisien Kerugian Katup (K)"] = np.round(kl, 4)
    return out


def calc_mf3_fan_venturi(
    df: pd.DataFrame,
    d1_m: float = 0.145,
    d2_m: float = 0.0949,
    koef_ekspansi: float = 1.05,
    p_atm_kpa: float = 98.8,
    cosphi: float = 1.0,
) -> pd.DataFrame:
    out = df.copy()
    a1 = math.pi * (d1_m ** 2) / 4.0
    a2 = math.pi * (d2_m ** 2) / 4.0
    beta = d2_m / d1_m if d1_m > 0 else np.nan
    denom_geom = max(1e-12, 1.0 - beta ** 4) if not pd.isna(beta) else np.nan

    temp_c = pd.to_numeric(out["Suhu Udara (°C)"], errors="coerce")
    dp_fan_pa = np.maximum(0.0, pd.to_numeric(out["Beda Tekanan Statis ΔP (kPa)"], errors="coerce") * 1000.0)
    dp_ven_pa = np.maximum(0.0, pd.to_numeric(out["Beda Tekanan Venturi ΔP (kPa)"], errors="coerce") * 1000.0)
    V_volt = pd.to_numeric(out["Tegangan Listrik (V)"], errors="coerce")
    I_amp = pd.to_numeric(out["Arus Listrik (A)"], errors="coerce")

    rho = temp_c.apply(lambda t: air_density(t, p_atm_kpa=p_atm_kpa))
    Q_udara = koef_ekspansi * a2 * np.sqrt(safe_div(2.0 * dp_ven_pa, rho * denom_geom))
    v1 = safe_div(Q_udara, a1)
    v2 = safe_div(Q_udara, a2)
    P_listrik = V_volt * I_amp * cosphi
    P_fluida = Q_udara * dp_fan_pa
    efisiensi = safe_div(P_fluida, P_listrik) * 100.0

    out["Massa Jenis Udara ρ (kg/m³)"] = np.round(rho, 5)
    out["Debit Udara Q (m³/s)"] = np.round(Q_udara, 6)
    out["Debit Udara Q (L/s)"] = np.round(Q_udara * 1000.0, 3)
    out["Kecepatan Pipa V1 (m/s)"] = np.round(v1, 4)
    out["Kecepatan Leher V2 (m/s)"] = np.round(v2, 4)
    out["Daya Listrik Input (W)"] = np.round(P_listrik, 3)
    out["Daya Fluida Fan (W)"] = np.round(P_fluida, 4)
    out["Efisiensi Fan η (%)"] = np.round(efisiensi, 2)
    return out


def calc_mf3_fan_pitot(
    df: pd.DataFrame,
    d_saluran_m: float = 0.095,
    p_atm_kpa: float = 98.8,
    mu_udara: float = 1.85e-5,
) -> pd.DataFrame:
    out = df.copy()
    area_saluran = math.pi * (d_saluran_m ** 2) / 4.0

    temp_c = pd.to_numeric(out["Suhu Udara (°C)"], errors="coerce")
    dp_pitot_pa = np.maximum(0.0, pd.to_numeric(out["Beda Tekanan Pitot ΔP (kPa)"], errors="coerce") * 1000.0)
    V_volt = pd.to_numeric(out["Tegangan Listrik (V)"], errors="coerce") if "Tegangan Listrik (V)" in out.columns else pd.Series(np.nan, index=out.index)
    I_amp = pd.to_numeric(out["Arus Listrik (A)"], errors="coerce") if "Arus Listrik (A)" in out.columns else pd.Series(np.nan, index=out.index)

    rho = temp_c.apply(lambda t: air_density(t, p_atm_kpa=p_atm_kpa))
    v_lokal = np.sqrt(safe_div(2.0 * dp_pitot_pa, rho))
    q_aliran = area_saluran * v_lokal
    re_udara = safe_div(rho * v_lokal * d_saluran_m, mu_udara)
    p_listrik = V_volt * I_amp

    out["Massa Jenis Udara ρ (kg/m³)"] = np.round(rho, 5)
    out["Kecepatan Lokal Pitot v (m/s)"] = np.round(v_lokal, 4)
    out["Debit Aliran Q (m³/s)"] = np.round(q_aliran, 6)
    out["Debit Aliran Q (L/s)"] = np.round(q_aliran * 1000.0, 3)
    out["Bilangan Reynolds (Re)"] = np.round(re_udara, 1)
    if p_listrik.notna().any():
        out["Daya Listrik Input (W)"] = np.round(p_listrik, 3)
    return out


def calc_mf4_bendung_persegi(df: pd.DataFrame, lebar_b_default: float = 0.05, g: float = 9.81) -> pd.DataFrame:
    out = filter_weir_subdataset(df, "persegi")
    if out.empty:
        return out

    vol_m3 = pd.to_numeric(out["Volume Tangki (L)"], errors="coerce") / 1000.0
    waktu_s = pd.to_numeric(out["Waktu Pengisian (s)"], errors="coerce")
    H = pd.to_numeric(out["Tinggi Muka Air H (m)"], errors="coerce")

    if "Lebar Bendung B (m)" in out.columns:
        B_col = pd.to_numeric(out["Lebar Bendung B (m)"], errors="coerce")
        B_eff = np.where((B_col.isna()) | (B_col <= 0), lebar_b_default, B_col)
    else:
        B_eff = np.full(len(out), lebar_b_default)

    q_aktual = safe_div(vol_m3, waktu_s)
    q_teori = (2.0 / 3.0) * B_eff * math.sqrt(2.0 * g) * (np.maximum(0.0, H) ** 1.5)
    cd = safe_div(q_aktual, q_teori)

    out["Debit Aktual (L/s)"] = np.round(q_aktual * 1000.0, 4)
    out["Debit Aktual (m³/s)"] = np.round(q_aktual, 6)
    out["Debit Teoritis Persegi (m³/s)"] = np.round(q_teori, 6)
    out["Koefisien Debit Cd"] = np.round(cd, 4)
    return out


def calc_mf4_bendung_segitiga(df: pd.DataFrame, setengah_sudut_default: float = 30.0, g: float = 9.81) -> pd.DataFrame:
    out = filter_weir_subdataset(df, "segitiga")
    if out.empty:
        return out

    vol_m3 = pd.to_numeric(out["Volume Tangki (L)"], errors="coerce") / 1000.0
    waktu_s = pd.to_numeric(out["Waktu Pengisian (s)"], errors="coerce")
    H = pd.to_numeric(out["Tinggi Muka Air H (m)"], errors="coerce")

    if "Setengah Sudut α (°)" in out.columns:
        alfa_col = pd.to_numeric(out["Setengah Sudut α (°)"], errors="coerce")
        alfa_eff = np.where((alfa_col.isna()) | (alfa_col <= 0), setengah_sudut_default, alfa_col)
    else:
        alfa_eff = np.full(len(out), setengah_sudut_default)

    tan_alfa = np.tan(np.radians(alfa_eff))
    q_aktual = safe_div(vol_m3, waktu_s)
    q_teori = (8.0 / 15.0) * tan_alfa * math.sqrt(2.0 * g) * (np.maximum(0.0, H) ** 2.5)
    cd = safe_div(q_aktual, q_teori)

    out["Debit Aktual (L/s)"] = np.round(q_aktual * 1000.0, 4)
    out["Debit Aktual (m³/s)"] = np.round(q_aktual, 6)
    out["Debit Teoritis Segitiga V (m³/s)"] = np.round(q_teori, 6)
    out["Koefisien Debit Cd"] = np.round(cd, 4)
    return out


def calc_pp1_konduksi(df: pd.DataFrame, panjang_m: float = 0.0817, lebar_m: float = 0.0798, dx_m: float = 0.005) -> pd.DataFrame:
    out = df.copy()
    A = panjang_m * lebar_m

    T1 = pd.to_numeric(out["Suhu T1 (°C)"], errors="coerce")
    T2 = pd.to_numeric(out["Suhu T2 (°C)"], errors="coerce")
    V = pd.to_numeric(out["Tegangan Listrik (V)"], errors="coerce")
    I = pd.to_numeric(out["Arus Listrik (A)"], errors="coerce")

    Q_heater = V * I
    delta_T = T1 - T2
    T_rata = 0.5 * (T1 + T2)
    q_flux = safe_div(Q_heater, A)
    k_termal = safe_div(Q_heater * dx_m, A * delta_T)
    R_termal = safe_div(delta_T, Q_heater)

    out["Beda Suhu ΔT (°C)"] = np.round(delta_T, 2)
    out["Suhu Rata-Rata Pelat Ts (°C)"] = np.round(T_rata, 2)
    out["Daya Pemanas Qin (W)"] = np.round(Q_heater, 3)
    out["Fluks Panas q'' (W/m²)"] = np.round(q_flux, 2)
    out["Konduktivitas Termal k (W/m·°C)"] = np.round(k_termal, 4)
    out["Resistansi Termal (°C/W)"] = np.round(R_termal, 5)
    return out


def calc_pp2_konveksi(
    df: pd.DataFrame,
    diameter_dalam_m: float = 0.0127,
    panjang_efektif_m: float = 1.0,
    rho_air: float = 997.0,
    cp_air: float = 4184.0,
) -> pd.DataFrame:
    out = df.copy()
    area_he_m2 = math.pi * diameter_dalam_m * panjang_efektif_m
    gpm_to_m3s = 6.309e-5

    m_dot_h = pd.to_numeric(out["Debit Fluida Panas (GPM)"], errors="coerce") * gpm_to_m3s * rho_air
    m_dot_c = pd.to_numeric(out["Debit Fluida Dingin (GPM)"], errors="coerce") * gpm_to_m3s * rho_air

    Th1 = pd.to_numeric(out["Suhu Masuk Panas Th1 (°C)"], errors="coerce")
    Th2 = pd.to_numeric(out["Suhu Keluar Panas Th2 (°C)"], errors="coerce")
    Tc1 = pd.to_numeric(out["Suhu Masuk Dingin Tc1 (°C)"], errors="coerce")
    Tc2 = pd.to_numeric(out["Suhu Keluar Dingin Tc2 (°C)"], errors="coerce")

    Q_hot = m_dot_h * cp_air * np.maximum(0.0, Th1 - Th2)
    Q_cold = m_dot_c * cp_air * np.maximum(0.0, Tc2 - Tc1)
    Q_avg = 0.5 * (Q_hot + Q_cold)

    dt1 = Th1 - Tc2
    dt2 = Th2 - Tc1
    lmtd_list = []
    for d1, d2 in zip(dt1, dt2):
        if pd.isna(d1) or pd.isna(d2) or d1 <= 0 or d2 <= 0:
            lmtd_list.append(np.nan)
        elif abs(d1 - d2) < 1e-6:
            lmtd_list.append(0.5 * (d1 + d2))
        else:
            lmtd_list.append((d1 - d2) / math.log(d1 / d2))

    lmtd = np.array(lmtd_list, dtype=float)
    U_coeff = safe_div(Q_avg, area_he_m2 * lmtd)

    c_min = np.minimum(m_dot_h * cp_air, m_dot_c * cp_air)
    q_max = c_min * np.maximum(0.0, Th1 - Tc1)
    efektivitas = safe_div(Q_hot, q_max) * 100.0

    out["Laju Massa Panas ṁh (kg/s)"] = np.round(m_dot_h, 5)
    out["Laju Massa Dingin ṁc (kg/s)"] = np.round(m_dot_c, 5)
    out["Kalor Dilepas Qh (W)"] = np.round(Q_hot, 2)
    out["Kalor Diterima Qc (W)"] = np.round(Q_cold, 2)
    out["Kalor Rata-Rata Qavg (W)"] = np.round(Q_avg, 2)
    out["LMTD (°C)"] = np.round(lmtd, 3)
    out["Koefisien Menyeluruh U (W/m²·°C)"] = np.round(U_coeff, 2)

    if "Suhu Dinding Dalam (°C)" in out.columns:
        Tw_in = pd.to_numeric(out["Suhu Dinding Dalam (°C)"], errors="coerce")
        Th_avg = 0.5 * (Th1 + Th2)
        hi = safe_div(Q_hot, area_he_m2 * (Th_avg - Tw_in))
        out["Koefisien Konveksi Dalam hi (W/m²·°C)"] = np.round(hi, 1)

    out["Efektivitas HE ε (%)"] = np.round(efektivitas, 2)
    return out


def calc_pp3_intensitas(df: pd.DataFrame, luas_acuan: float = 1.0, emisivitas: float = 0.95) -> pd.DataFrame:
    out = df.copy()
    sigma = 5.67e-8
    irad = pd.to_numeric(out["Intensitas Radiasi (W/m²)"], errors="coerce")
    t_ling = pd.to_numeric(out["Suhu Lingkungan (°C)"], errors="coerce")
    t_ling_k = t_ling + 273.15
    max_rad = irad.max()
    rasio = safe_div(irad, max_rad)

    out["Suhu Lingkungan (K)"] = np.round(t_ling_k, 2)
    out["Daya Radiasi Qrad (W)"] = np.round(irad * luas_acuan, 2)
    out["Emisi Termal Lingkungan (W/m²)"] = np.round(emisivitas * sigma * (t_ling_k ** 4), 2)
    out["Rasio vs Maksimum (%)"] = np.round(rasio * 100.0, 2)
    out["Faktor Peneduhan (%)"] = np.round((1.0 - rasio) * 100.0, 2)
    return out


def calc_pp3_bendahitam(df: pd.DataFrame, luas_pelat: float = 0.04, emisivitas: float = 0.95) -> pd.DataFrame:
    out = df.copy()
    sigma = 5.67e-8
    Tb = pd.to_numeric(out["Suhu Benda (°C)"], errors="coerce")
    Ts = pd.to_numeric(out["Suhu Lingkungan (°C)"], errors="coerce")
    I_rad = pd.to_numeric(out["Intensitas Radiasi (W/m²)"], errors="coerce")

    Tb_K = Tb + 273.15
    Ts_K = Ts + 273.15
    q_serap = emisivitas * I_rad * luas_pelat
    q_emisi_net = emisivitas * sigma * luas_pelat * ((Tb_K ** 4) - (Ts_K ** 4))
    q_net = q_serap - q_emisi_net

    out["Kenaikan Suhu ΔT (°C)"] = np.round(Tb - Ts, 2)
    out["Radiasi Diserap Qserap (W)"] = np.round(q_serap, 3)
    out["Emisi Neto Qemisi (W)"] = np.round(q_emisi_net, 4)
    out["Kalor Neto Tersimpan Qnet (W)"] = np.round(q_net, 3)
    return out


def calc_pp3_solarpv(df: pd.DataFrame, luas_pv_m2: float = 0.35, t_stc: float = 25.0, gamma_p: float = -0.004) -> pd.DataFrame:
    out = df.copy()
    irad = pd.to_numeric(out["Iradiasi Surya (W/m²)"], errors="coerce")
    V = pd.to_numeric(out["Tegangan Output (V)"], errors="coerce")
    I = pd.to_numeric(out["Arus Output (A)"], errors="coerce")
    T_panel = pd.to_numeric(out["Suhu Panel (°C)"], errors="coerce")
    T_amb = pd.to_numeric(out["Suhu Lingkungan (°C)"], errors="coerce")

    P_dc = V * I
    P_surya = irad * luas_pv_m2
    P_loss = P_surya - P_dc
    eff_pv = safe_div(P_dc, P_surya) * 100.0
    faktor_suhu = 1.0 + gamma_p * (T_panel - t_stc)

    out["Kenaikan Suhu Panel ΔT (°C)"] = np.round(T_panel - T_amb, 2)
    out["Daya Surya Datang Pin (W)"] = np.round(P_surya, 2)
    out["Daya Listrik Output Pout (W)"] = np.round(P_dc, 3)
    out["Rugi Energi Termal Ploss (W)"] = np.round(P_loss, 2)
    out["Efisiensi Panel PV (%)"] = np.round(eff_pv, 2)
    out["Faktor Koreksi Suhu Sel"] = np.round(faktor_suhu, 4)
    return out


# ==============================================================================
# 7. PEMETAAN 8 MODUL PRAKTIKUM & SUB-MODUL
# ==============================================================================
MODULE_CONFIG = {
    "0. Monitoring & Konversi Satuan": {
        "icon": "⊞",
        "short_label": "Monitoring & Konversi",
        "submodules": {
            "Data Pengukuran Utama": {
                "default_sheet": "Data Pengukuran",
                "desc": "Pemantauan multi-variabel dasar (Suhu, Tekanan, Arus, Tegangan, dan Daya Listrik) beserta konversi satuan otomatis.",
                "text_cols": ["Waktu Aktual"],
                "required_cols": ["Suhu (°C)", "Tekanan (Pa)", "Arus Listrik (A)", "Tegangan Listrik (V)"],
            },
            "Konversi Multi-Satuan": {
                "default_sheet": "Konversi Satuan",
                "desc": "Tabel lengkap hasil konversi lintas satuan SI dan teknik (°C/°F/K, Pa/kPa/bar, A/mA, V/mV, W/kW).",
                "text_cols": ["Waktu Aktual"],
                "required_cols": ["Suhu (°C)", "Suhu (°F)", "Suhu (K)", "Tekanan (Pa)", "Tekanan (kPa)", "Tekanan (bar)"],
            },
        },
    },
    "Pengukuran Laju Aliran (Venturi & Orifice)": {
        "icon": "≋",
        "short_label": "Laju Aliran Venturi",
        "submodules": {
            "Pengukuran Laju Aliran dengan Venturi": {
                "default_sheet": "1. Pengukuran Laju Aliran dengan Venturi",
                "desc": "Kalibrasi debit aktual Venturimeter (D1 = 32 mm, D2 = 23 mm, Cd = 0,98) terhadap debit referensi Orifice.",
                "text_cols": [],
                "required_cols": ["Kecepatan Pompa (rpm)", "Debit Orifice (m³/s)", "Beda Tinggi Venturi (m)"],
            }
        },
    },
    "Pengujian Rugi-Rugi Aliran pada Pipa": {
        "icon": "⫶",
        "short_label": "Rugi Aliran Pipa",
        "submodules": {
            "Rugi Mayor — Variasi Material Pipa": {
                "default_sheet": "2. Pengujian Rugi-Rugi Aliran pada Pipa - Material",
                "desc": "Analisis head loss mayor (hf), faktor gesekan Darcy (f), dan rezim bilangan Reynolds pada pipa PVC, Akrilik, Tembaga, dan Galvanis.",
                "text_cols": ["Jenis Pipa"],
                "required_cols": ["Jenis Pipa", "Panjang Pipa (m)", "Diameter Dalam (m)", "Debit Aliran (m³/s)", "Tekanan Masuk P1 (bar)", "Tekanan Keluar P2 (bar)"],
            },
            "Rugi Minor — Variasi Bukaan Katup": {
                "default_sheet": "2. Pengujian Rugi-Rugi Aliran pada Pipa - Katup",
                "desc": "Analisis head loss minor (hm) dan koefisien kerugian lokal katup (K) pada bukaan 15° hingga 75°.",
                "text_cols": ["Jenis Pipa"],
                "required_cols": ["Jenis Pipa", "Bukaan Katup (°)", "Debit Aliran (m³/s)", "Tekanan Masuk P1 (bar)", "Tekanan Keluar P2 (bar)"],
            },
        },
    },
    "Karakteristik Fan Sentrifugal": {
        "icon": "❁",
        "short_label": "Karakteristik Fan",
        "submodules": {
            "Pengukuran Menggunakan Venturi": {
                "default_sheet": "3. Fan - Venturi",
                "desc": "Pengukuran debit udara, daya fluida, dan efisiensi fan sentrifugal menggunakan tabung Venturi (d1 = 145 mm, d2 = 94,9 mm).",
                "text_cols": [],
                "required_cols": ["Suhu Udara (°C)", "Beda Tekanan Statis ΔP (kPa)", "Beda Tekanan Venturi ΔP (kPa)", "Putaran Fan (rpm)", "Tegangan Listrik (V)", "Arus Listrik (A)"],
            },
            "Pengukuran Menggunakan Pitot": {
                "default_sheet": "3. Fan - Pitot",
                "desc": "Pemetaan profil kecepatan lokal melintang saluran (Y = 0–5 cm) dan debit aliran udara menggunakan tabung Pitot (d = 95 mm).",
                "text_cols": ["Kondisi Katup"],
                "required_cols": ["Suhu Udara (°C)", "Beda Tekanan Pitot ΔP (kPa)", "Putaran Fan (rpm)", "Posisi Pitot Y (cm)", "Kondisi Katup"],
            },
        },
    },
    "Pengukuran Aliran Tunak di Saluran Terbuka": {
        "icon": "≈",
        "short_label": "Saluran Terbuka",
        "submodules": {
            "Bendung Persegi (Rectangular Weir)": {
                "default_sheet": "4. Pengukuran Aliran Tunak di Saluran Terbuka",
                "weir_filter": "persegi",
                "desc": "Pengukuran debit aliran tunak dan koefisien debit (Cd) khusus pelimpah ambang tajam Bendung Persegi (B = 0,05 m).",
                "text_cols": ["Jenis Bendung"],
                "required_cols": ["Jenis Bendung", "Tinggi Muka Air H (m)", "Volume Tangki (L)", "Waktu Pengisian (s)"],
            },
            "Bendung Segitiga V (V-Notch Weir)": {
                "default_sheet": "4. Pengukuran Aliran Tunak di Saluran Terbuka",
                "weir_filter": "segitiga",
                "desc": "Pengukuran debit aliran tunak dan koefisien debit (Cd) khusus pelimpah takik segitiga Bendung Segitiga V (α = 30°, sudut puncak 60°).",
                "text_cols": ["Jenis Bendung"],
                "required_cols": ["Jenis Bendung", "Tinggi Muka Air H (m)", "Volume Tangki (L)", "Waktu Pengisian (s)"],
            },
        },
    },
    "Perpindahan Panas Konduksi": {
        "icon": "♨",
        "short_label": "Panas Konduksi",
        "submodules": {
            "Konduksi Aksial Satu Dimensi": {
                "default_sheet": "1. Perpindahan Panas Konduksi",
                "desc": "Pengujian fluks kalor, konduktivitas termal tampak (k), dan resistansi termal konduksi pada spesimen pelat (0,0817 m × 0,0798 m).",
                "text_cols": [],
                "required_cols": ["Waktu (menit)", "Suhu T1 (°C)", "Suhu T2 (°C)", "Tegangan Listrik (V)", "Arus Listrik (A)"],
            }
        },
    },
    "Perpindahan Panas Konveksi": {
        "icon": "⇄",
        "short_label": "Panas Konveksi",
        "submodules": {
            "Penukar Kalor Pipa Ganda (Double-Pipe HE)": {
                "default_sheet": "2. Perpindahan Panas Konveksi",
                "desc": "Neraca energi fluida panas-dingin, beda suhu rata-rata logaritmik (LMTD), koefisien U, dan koefisien konveksi dalam (hi).",
                "text_cols": ["Fluida Panas"],
                "required_cols": ["Suhu Masuk Panas Th1 (°C)", "Suhu Keluar Panas Th2 (°C)", "Debit Fluida Panas (GPM)", "Suhu Masuk Dingin Tc1 (°C)", "Suhu Keluar Dingin Tc2 (°C)", "Debit Fluida Dingin (GPM)"],
            }
        },
    },
    "Perpindahan Panas Radiasi & Surya": {
        "icon": "☀",
        "short_label": "Radiasi & Solar PV",
        "submodules": {
            "Distribusi Intensitas Radiasi Lokasi": {
                "default_sheet": "3. Perpindahan Panas Radiasi - Intensitas",
                "desc": "Pemetaan intensitas radiasi matahari dan faktor peneduhan pada 6 titik lokasi pengamatan.",
                "text_cols": ["Titik Lokasi", "Waktu Pengamatan"],
                "required_cols": ["Titik Lokasi", "Waktu Pengamatan", "Intensitas Radiasi (W/m²)", "Suhu Lingkungan (°C)"],
            },
            "Penyerapan dan Emisi Benda Hitam": {
                "default_sheet": "3. Perpindahan Panas Radiasi - Benda Hitam",
                "desc": "Perbandingan respons termal, serapan radiasi, dan emisi neto Stefan-Boltzmann pada 5 material pelat hitam.",
                "text_cols": ["Nama Benda", "Waktu Pengamatan"],
                "required_cols": ["Nama Benda", "Waktu Pengamatan", "Intensitas Radiasi (W/m²)", "Suhu Benda (°C)", "Suhu Lingkungan (°C)"],
            },
            "Karakteristik Modul Solar PV": {
                "default_sheet": "3. Perpindahan Panas Radiasi - Solar PV",
                "desc": "Evaluasi daya keluaran DC, efisiensi konversi surya, dan faktor koreksi suhu sel modul fotovoltaik (A = 0,35 m²).",
                "text_cols": ["Waktu Pengamatan"],
                "required_cols": ["Waktu Pengamatan", "Suhu Lingkungan (°C)", "Suhu Panel (°C)", "Iradiasi Surya (W/m²)", "Tegangan Output (V)", "Arus Output (A)"],
            },
        },
    },
}


# ==============================================================================
# 8. KONFIGURASI MODE SIMULASI SENSOR REAL-TIME
# ==============================================================================
SIM_CONFIG = {
    "Suhu": {
        "tag": "TEMPERATUR",
        "source_unit": "°C",
        "units": ["°C", "°F", "K"],
        "base": 25.0,
        "variation": 2.0,
        "min": -50.0,
        "max": 150.0,
        "description": "Pembacaan perubahan suhu lingkungan atau proses termal.",
    },
    "Tekanan": {
        "tag": "TEKANAN",
        "source_unit": "Pa",
        "units": ["Pa", "kPa", "bar"],
        "base": 101325.0,
        "variation": 500.0,
        "min": 0.0,
        "max": 2_000_000.0,
        "description": "Pembacaan tekanan statis pada fluida cair maupun gas.",
    },
    "Arus Listrik": {
        "tag": "ARUS DC/AC",
        "source_unit": "A",
        "units": ["A", "mA"],
        "base": 2.0,
        "variation": 0.5,
        "min": 0.0,
        "max": 100.0,
        "description": "Pengukuran kuat arus listrik pada rangkaian beban.",
    },
    "Tegangan Listrik": {
        "tag": "TEGANGAN",
        "source_unit": "V",
        "units": ["V", "mV"],
        "base": 12.0,
        "variation": 1.0,
        "min": 0.0,
        "max": 1000.0,
        "description": "Pengukuran beda potensial listrik pada titik uji.",
    },
    "Daya Listrik": {
        "tag": "DAYA AKTIF",
        "source_unit": "W",
        "units": ["W", "kW"],
        "base": 24.0,
        "variation": 4.0,
        "min": 0.0,
        "max": 100_000.0,
        "description": "Pemantauan konsumsi maupun keluaran daya listrik.",
    },
}

SENSOR_OPTIONS = {
    "Suhu": {
        "DS18B20": (0.25, 0.0625, "Sensor suhu digital 1-Wire"),
        "LM35": (0.40, 0.10, "Sensor suhu analog linier"),
        "DHT22 / AM2302": (0.50, 0.10, "Sensor suhu dan kelembapan relatif"),
        "Termokopel Tipe K + MAX6675": (0.75, 0.25, "Sensor termokopel rentang suhu tinggi"),
        "PT100 + MAX31865": (0.20, 0.10, "Sensor RTD platina presisi"),
    },
    "Tekanan": {
        "BMP280": (80.0, 1.0, "Sensor tekanan barometrik digital"),
        "BME280": (100.0, 1.0, "Sensor tekanan, suhu, dan kelembapan"),
        "MPX5700": (1500.0, 100.0, "Transduser tekanan diferensial analog"),
        "Transduser Tekanan 0–1 bar (4–20 mA)": (1200.0, 100.0, "Transduser tekanan industri rentang rendah"),
        "Transduser Tekanan 0–10 bar": (2500.0, 500.0, "Transduser tekanan pipa rentang menengah"),
    },
    "Arus Listrik": {
        "ACS712": (0.035, 0.01, "Sensor arus berbasis efek Hall"),
        "INA219": (0.008, 0.001, "Monitor arus dan daya DC shunt"),
        "INA226": (0.004, 0.001, "Monitor arus dan tegangan DC resolusi tinggi"),
        "SCT-013": (0.05, 0.01, "Transformator arus AC non-invasif"),
        "ACS758": (0.045, 0.01, "Sensor arus efek Hall kapasitas tinggi"),
    },
    "Tegangan Listrik": {
        "Pembagi Tegangan (Voltage Divider)": (0.15, 0.01, "Rangkaian pembagi tegangan DC"),
        "INA219": (0.025, 0.01, "Sensor tegangan bus DC"),
        "INA226": (0.015, 0.001, "Sensor tegangan bus DC presisi"),
        "ZMPT101B": (0.50, 0.10, "Modul transformator tegangan AC"),
        "PZEM-004T": (0.35, 0.10, "Modul ukur tegangan dan daya AC"),
    },
    "Daya Listrik": {
        "PZEM-004T": (2.0, 1.0, "Meter daya aktif AC satu fasa"),
        "INA219": (0.5, 0.1, "Kalkulasi daya DC dari tegangan dan arus"),
        "INA226": (0.3, 0.1, "Kalkulasi daya DC presisi tinggi"),
        "PZEM-016": (2.5, 1.0, "Meter energi dan daya AC RS485"),
        "Modul ADE7753": (1.5, 0.1, "IC pengukuran daya aktif dan reaktif"),
    },
}


def convert_sim_unit(value: float, variable: str, target: str) -> float:
    source = SIM_CONFIG[variable]["source_unit"]
    if source == target:
        return value
    rules = {
        ("Suhu", "°C", "°F"): lambda x: x * 9.0 / 5.0 + 32.0,
        ("Suhu", "°C", "K"): lambda x: x + 273.15,
        ("Tekanan", "Pa", "kPa"): lambda x: x / 1000.0,
        ("Tekanan", "Pa", "bar"): lambda x: x / 100000.0,
        ("Arus Listrik", "A", "mA"): lambda x: x * 1000.0,
        ("Tegangan Listrik", "V", "mV"): lambda x: x * 1000.0,
        ("Daya Listrik", "W", "kW"): lambda x: x / 1000.0,
    }
    fn = rules.get((variable, source, target))
    if fn is None:
        raise ValueError("Aturan konversi satuan tidak ditemukan.")
    return fn(value)


def simulate_sensor_value(variable: str, sample_no: int, sensor_name: str) -> float:
    cfg = SIM_CONFIG[variable]
    noise_limit, resolution, _ = SENSOR_OPTIONS[variable][sensor_name]
    trend = (sample_no - 1) * cfg["variation"] * 0.08
    noise = np.random.uniform(-noise_limit, noise_limit)
    value = max(cfg["min"], min(cfg["max"], cfg["base"] + trend + noise))
    return round(round(value / resolution) * resolution, 6)


# ==============================================================================
# 9. INISIALISASI SESSION STATE & SIDEBAR NAVIGASI
# ==============================================================================
if "gsheet_cache" not in st.session_state:
    st.session_state["gsheet_cache"] = {}
if "gsheet_params_cache" not in st.session_state:
    st.session_state["gsheet_params_cache"] = {}
if "gsheet_url_input" not in st.session_state:
    st.session_state["gsheet_url_input"] = DEFAULT_GSHEET_URL
if "app_mode" not in st.session_state:
    st.session_state["app_mode"] = "Analisis Praktikum & Database"
if "selected_module" not in st.session_state:
    st.session_state["selected_module"] = list(MODULE_CONFIG.keys())[0]
if "selected_submodule_map" not in st.session_state:
    st.session_state["selected_submodule_map"] = {
        m: list(MODULE_CONFIG[m]["submodules"].keys())[0] for m in MODULE_CONFIG
    }
if "input_method" not in st.session_state:
    st.session_state["input_method"] = "Data Standar Praktikum"
if "sim_variable" not in st.session_state:
    st.session_state["sim_variable"] = "Suhu"


def switch_mode(mode_name: str) -> None:
    st.session_state["app_mode"] = mode_name


def switch_module(mod_name: str) -> None:
    st.session_state["selected_module"] = mod_name


def switch_submodule(mod_name: str, sub_name: str) -> None:
    st.session_state["selected_submodule_map"][mod_name] = sub_name


def switch_input_method(method_name: str) -> None:
    st.session_state["input_method"] = method_name


def switch_sim_variable(var_name: str) -> None:
    st.session_state["sim_variable"] = var_name


with st.sidebar:
    render_html(
        '<div class="sidebar-brand">'
        '<div class="brand-icon-box">'
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline>'
        '</svg>'
        '</div>'
        '<div>'
        '<div class="brand-title">SmartMeasure</div>'
        '<div class="brand-subtitle">Lab Monitoring OS</div>'
        '</div>'
        '</div>'
    )

    render_html('<div class="sidebar-section-label">Mode Operasi</div>')
    for mode_label, mode_icon in [
        ("Analisis Praktikum & Database", "📊"),
        ("Simulasi Sensor Real-Time", "📡"),
    ]:
        is_mode_active = st.session_state["app_mode"] == mode_label
        st.button(
            f"{mode_icon}  {mode_label}",
            key=f"mode_btn_{mode_label}",
            type="primary" if is_mode_active else "secondary",
            use_container_width=True,
            on_click=switch_mode,
            args=(mode_label,),
        )

    if st.session_state["app_mode"] == "Analisis Praktikum & Database":
        render_html('<div class="sidebar-section-label">Modul Pengujian</div>')
        for idx, (mod_key, mod_info) in enumerate(MODULE_CONFIG.items()):
            is_mod_selected = st.session_state["selected_module"] == mod_key
            st.button(
                f"{mod_info['icon']}  {mod_info['short_label']}",
                key=f"nav_module_{idx}",
                type="primary" if is_mod_selected else "secondary",
                use_container_width=True,
                on_click=switch_module,
                args=(mod_key,),
            )

        selected_module = st.session_state["selected_module"]
        submodules_dict = MODULE_CONFIG[selected_module]["submodules"]
        submodule_names = list(submodules_dict.keys())

        if st.session_state["selected_submodule_map"].get(selected_module) not in submodule_names:
            st.session_state["selected_submodule_map"][selected_module] = submodule_names[0]

        if len(submodule_names) > 1:
            render_html('<div class="sidebar-section-label">Sub-Modul Aktif</div>')
            for s_idx, s_name in enumerate(submodule_names):
                is_sub_selected = st.session_state["selected_submodule_map"][selected_module] == s_name
                st.button(
                    f"•  {s_name}",
                    key=f"nav_sub_{selected_module}_{s_idx}",
                    type="primary" if is_sub_selected else "secondary",
                    use_container_width=True,
                    on_click=switch_submodule,
                    args=(selected_module, s_name),
                )

        selected_submodule = st.session_state["selected_submodule_map"][selected_module]

        render_html('<div class="sidebar-section-label">Konstanta Perangkat</div>')
        if selected_module == "Pengukuran Laju Aliran (Venturi & Orifice)":
            d1_mm = st.number_input("Diameter Pipa Inlet D1 (mm)", min_value=5.0, max_value=200.0, value=32.0, step=0.5)
            d2_mm = st.number_input("Diameter Leher Venturi D2 (mm)", min_value=2.0, max_value=150.0, value=23.0, step=0.5)
            cd_venturi = st.number_input("Koefisien Debit Venturi Cd", min_value=0.50, max_value=1.20, value=0.98, step=0.01)
            rho_air_mf1 = st.number_input("Massa Jenis Air ρ (kg/m³)", min_value=900.0, max_value=1100.0, value=997.0, step=1.0)

        elif selected_module == "Pengujian Rugi-Rugi Aliran pada Pipa":
            rho_air_mf2 = st.number_input("Massa Jenis Air ρ (kg/m³)", min_value=900.0, max_value=1100.0, value=997.0, step=1.0)
            if "Variasi Material" in selected_submodule:
                nu_air_mf2 = st.number_input("Viskositas Kinematik ν (×10⁻⁷ m²/s)", min_value=1.0, max_value=30.0, value=8.90, step=0.1) * 1e-7
            else:
                d_katup_mm = st.number_input("Diameter Dalam Pipa Katup D (mm)", min_value=5.0, max_value=200.0, value=25.4, step=0.5)

        elif selected_module == "Karakteristik Fan Sentrifugal":
            p_atm_fan = st.number_input("Tekanan Udara Ruang P_atm (kPa)", min_value=80.0, max_value=110.0, value=98.8, step=0.1)
            if "Venturi" in selected_submodule:
                d1_fan_mm = st.number_input("Diameter Pipa Inlet d1 (mm)", min_value=20.0, max_value=500.0, value=145.0, step=1.0)
                d2_fan_mm = st.number_input("Diameter Leher Venturi d2 (mm)", min_value=10.0, max_value=300.0, value=94.9, step=0.5)
                koef_ekspansi_fan = st.number_input("Koefisien Debit & Ekspansi (α·ε)", min_value=0.50, max_value=1.50, value=1.05, step=0.01)
                cosphi_fan = st.number_input("Faktor Daya Motor (cos φ)", min_value=0.1, max_value=1.0, value=1.00, step=0.05)
            else:
                d_saluran_pitot_mm = st.number_input("Diameter Saluran Uji d (mm)", min_value=20.0, max_value=500.0, value=95.0, step=1.0)
                mu_udara_pitot = st.number_input("Viskositas Dinamik Udara μ (×10⁻⁵ Pa·s)", min_value=1.0, max_value=5.0, value=1.85, step=0.05) * 1e-5

        elif selected_module == "Pengukuran Aliran Tunak di Saluran Terbuka":
            g_mf4 = st.number_input("Percepatan Gravitasi g (m/s²)", min_value=9.0, max_value=10.5, value=9.81, step=0.01)
            if "Persegi" in selected_submodule:
                lebar_bendung_b = st.number_input("Lebar Bendung Persegi B (m)", min_value=0.01, max_value=2.0, value=0.05, step=0.005, format="%.3f")
            else:
                setengah_sudut_alfa = st.number_input("Setengah Sudut Takik α (°)", min_value=5.0, max_value=60.0, value=30.0, step=1.0)

        elif selected_module == "Perpindahan Panas Konduksi":
            panjang_spesimen_m = st.number_input("Panjang Spesimen P (m)", min_value=0.01, max_value=1.0, value=0.0817, step=0.001, format="%.4f")
            lebar_spesimen_m = st.number_input("Lebar Spesimen L (m)", min_value=0.01, max_value=1.0, value=0.0798, step=0.001, format="%.4f")
            dx_spesimen_m = st.number_input("Ketebalan Spesimen Δx (m)", min_value=0.001, max_value=0.5, value=0.0050, step=0.0005, format="%.4f")

        elif selected_module == "Perpindahan Panas Konveksi":
            di_he_m = st.number_input("Diameter Pipa Dalam Di (m)", min_value=0.005, max_value=0.2, value=0.0127, step=0.0005, format="%.4f")
            panjang_he_m = st.number_input("Panjang Efektif Penukar Kalor L (m)", min_value=0.1, max_value=10.0, value=1.00, step=0.1)
            rho_he = st.number_input("Massa Jenis Air ρ (kg/m³)", min_value=900.0, max_value=1100.0, value=997.0, step=1.0)
            cp_he = st.number_input("Kalor Jenis Air cp (J/kg·°C)", min_value=3500.0, max_value=4500.0, value=4184.0, step=10.0)

        elif selected_module == "Perpindahan Panas Radiasi & Surya":
            if "Distribusi Intensitas" in selected_submodule:
                luas_acuan_rad = st.number_input("Luas Permukaan Acuan A (m²)", min_value=0.01, max_value=10.0, value=1.00, step=0.05)
                emisivitas_ling = st.number_input("Emisivitas Lingkungan (ε)", min_value=0.1, max_value=1.0, value=0.95, step=0.01)
            elif "Benda Hitam" in selected_submodule:
                luas_pelat_bh = st.number_input("Luas Permukaan Pelat A (m²)", min_value=0.005, max_value=2.0, value=0.04, step=0.005, format="%.3f")
                emisivitas_bh = st.number_input("Emisivitas / Absorptivitas (ε)", min_value=0.1, max_value=1.0, value=0.95, step=0.01)
            else:
                luas_pv_m2 = st.number_input("Luas Modul Surya A_PV (m²)", min_value=0.01, max_value=10.0, value=0.35, step=0.01)
                t_stc_pv = st.number_input("Suhu Referensi STC (°C)", min_value=15.0, max_value=35.0, value=25.0, step=1.0)
                gamma_pv = st.number_input("Koefisien Suhu Daya γ_P (/°C)", min_value=-0.02, max_value=0.0, value=-0.004, step=0.0005, format="%.4f")
        else:
            st.caption("Konversi otomatis lintas satuan SI dan teknik aktif pada kanal ini.")


# ==============================================================================
# 10. TOP COMMAND HEADER
# ==============================================================================
app_mode = st.session_state["app_mode"]
if app_mode == "Analisis Praktikum & Database":
    header_title = st.session_state["selected_module"]
    header_sub = f"Sub-Modul Aktif: {st.session_state['selected_submodule_map'][header_title]}"
else:
    header_title = "Simulasi Akuisisi Sensor Real-Time"
    header_sub = "Generator sinyal sintetik, pemodelan derau sensor, dan konversi satuan"

render_html(
    f'<div class="top-bar">'
    f'<div>'
    f'<div class="top-bar-title">{header_title}</div>'
    f'<div class="top-bar-sub">{header_sub}</div>'
    f'</div>'
    f'<div class="top-bar-right">'
    f'<div class="status-pill"><span class="status-dot"></span><span>Smart Measurement System</span></div>'
    f'<div class="author-chip">Althaaf Ar Rachman &amp; Muhammad Bima At-Taki</div>'
    f'</div>'
    f'</div>'
)


# ==============================================================================
# 11. MODE A: ANALISIS PRAKTIKUM & DATABASE GOOGLE SPREADSHEET
# ==============================================================================
if app_mode == "Analisis Praktikum & Database":
    selected_module = st.session_state["selected_module"]
    submodules_dict = MODULE_CONFIG[selected_module]["submodules"]
    selected_submodule = st.session_state["selected_submodule_map"][selected_module]
    sub_cfg = submodules_dict[selected_submodule]

    render_html(
        f'<div class="submodule-banner">'
        f'<div class="submodule-banner-title">{selected_submodule}</div>'
        f'<div class="submodule-banner-desc">{sub_cfg["desc"]}</div>'
        f'</div>'
    )

    source_options = [
        ("Data Standar Praktikum", "📁"),
        ("Google Spreadsheet (Online)", "☁️"),
        ("Unggah File CSV / Excel", "📤"),
        ("Edit Tabel Langsung", "✏️"),
    ]
    src_cols = st.columns(4)
    for col, (src_label, src_icon) in zip(src_cols, source_options):
        with col:
            is_src_active = st.session_state["input_method"] == src_label
            st.button(
                f"{src_icon}  {src_label}",
                key=f"src_btn_{src_label}",
                type="primary" if is_src_active else "secondary",
                use_container_width=True,
                on_click=switch_input_method,
                args=(src_label,),
            )

    input_method = st.session_state["input_method"]
    active_df = pd.DataFrame()
    extracted_db_params = {}
    default_sheet = sub_cfg["default_sheet"]
    text_cols = sub_cfg["text_cols"]
    weir_filter = sub_cfg.get("weir_filter")

    if input_method == "Data Standar Praktikum":
        active_df = get_builtin_data(default_sheet, weir_filter=weir_filter)
        st.caption(f"Menampilkan dataset standar untuk **{selected_submodule}** (tab `{default_sheet}`, {len(active_df)} baris).")

    elif input_method == "Google Spreadsheet (Online)":
        col_url, col_btn_open = st.columns([4.2, 1.3])
        with col_url:
            gsheet_url = st.text_input(
                "Tautan atau ID Google Spreadsheet",
                value=st.session_state["gsheet_url_input"],
                key="gsheet_url_widget",
            )
            st.session_state["gsheet_url_input"] = gsheet_url
        with col_btn_open:
            render_html('<div style="height:28px;"></div>')
            st.link_button("Buka Spreadsheet", build_direct_gsheet_url(gsheet_url), use_container_width=True)

        sheet_select_key = f"sheet_selector_{selected_module}_{selected_submodule}"
        if sheet_select_key not in st.session_state or st.session_state[sheet_select_key] not in ALL_GSHEET_TABS:
            st.session_state[sheet_select_key] = default_sheet

        col_sheet, col_custom, col_load = st.columns([2.4, 1.6, 1.3])
        with col_sheet:
            selected_tab = st.selectbox("Nama Tab Sheet", options=ALL_GSHEET_TABS, key=sheet_select_key)
        with col_custom:
            custom_tab = st.text_input(
                "Nama Tab Kustom (opsional)",
                value="",
                placeholder=selected_tab,
                key=f"custom_tab_{selected_module}_{selected_submodule}",
            )
        target_sheet = custom_tab.strip() if custom_tab.strip() else selected_tab

        with col_load:
            render_html('<div style="height:28px;"></div>')
            load_clicked = st.button("Muat Ulang Data", type="primary", use_container_width=True)

        cache_key = (extract_gsheet_id(gsheet_url), target_sheet)

        if load_clicked or cache_key not in st.session_state["gsheet_cache"]:
            try:
                with st.spinner(f"Memuat tab '{target_sheet}'..."):
                    fetched_df, fetched_params = load_google_sheet(gsheet_url, target_sheet, text_cols=text_cols)
                    st.session_state["gsheet_cache"][cache_key] = fetched_df
                    st.session_state["gsheet_params_cache"][cache_key] = fetched_params
            except Exception as exc:
                st.error(f"Gagal membaca Google Spreadsheet: {exc}")

        raw_cached = st.session_state["gsheet_cache"].get(cache_key, pd.DataFrame())
        extracted_db_params = st.session_state["gsheet_params_cache"].get(cache_key, {})

        if weir_filter in {"persegi", "segitiga"} and not raw_cached.empty:
            active_df = filter_weir_subdataset(raw_cached, weir_filter)
            if not active_df.empty:
                active_df["No"] = list(range(1, len(active_df) + 1))
        else:
            active_df = raw_cached.copy()

        if not active_df.empty:
            st.caption(
                f"Tersinkronisasi dengan tab **{target_sheet}** → sub-modul **{selected_submodule}** ({len(active_df)} baris)."
            )

        is_valid_cols, val_msg = validate_required_columns(active_df, sub_cfg["required_cols"], default_sheet)
        if not active_df.empty and not is_valid_cols:
            st.warning(val_msg)
            if target_sheet != default_sheet:
                st.button(
                    f"Gunakan Tab {default_sheet}",
                    key=f"fix_tab_{selected_submodule}",
                    on_click=lambda k=sheet_select_key, v=default_sheet: st.session_state.update({k: v}),
                )

    elif input_method == "Unggah File CSV / Excel":
        uploaded = st.file_uploader("Pilih file CSV atau Excel (.csv, .xlsx)", type=["csv", "xlsx"])
        if uploaded is not None:
            try:
                if uploaded.name.lower().endswith(".csv"):
                    raw_up = pd.read_csv(uploaded, dtype=str)
                else:
                    xls = pd.ExcelFile(uploaded)
                    chosen_xl_sheet = st.selectbox("Pilih Lembar Kerja Excel", xls.sheet_names)
                    raw_up = pd.read_excel(xls, sheet_name=chosen_xl_sheet, dtype=str)
                parsed_up, extracted_db_params = parse_smart_sheet(raw_up, text_cols=text_cols)
                if weir_filter in {"persegi", "segitiga"} and not parsed_up.empty:
                    active_df = filter_weir_subdataset(parsed_up, weir_filter)
                    if not active_df.empty:
                        active_df["No"] = list(range(1, len(active_df) + 1))
                else:
                    active_df = parsed_up
                st.caption(f"File **{uploaded.name}** dimuat untuk **{selected_submodule}** ({len(active_df)} baris).")
            except Exception as exc:
                st.error(f"Berkas tidak dapat dibaca: {exc}")
        else:
            st.info("Unggah berkas CSV atau Excel (mendukung struktur multi-tabel database terbaru) untuk memulai.")

    else:
        base_manual = get_builtin_data(default_sheet, weir_filter=weir_filter)
        st.caption(f"Ubah nilai langsung pada sel tabel **{selected_submodule}** atau tambahkan baris pengukuran baru:")
        edited = st.data_editor(
            base_manual,
            num_rows="dynamic",
            use_container_width=True,
            key=f"editor_{selected_module}_{selected_submodule}",
        )
        active_df = sanitize_dataframe(edited, text_cols=text_cols)

    if extracted_db_params:
        with st.expander("Parameter Konstanta Terbaca dari Database", expanded=False):
            param_preview = pd.DataFrame([{"Parameter": k, "Nilai": v} for k, v in extracted_db_params.items()])
            st.dataframe(param_preview, use_container_width=True, hide_index=True)

    st.markdown("---")

    is_valid, err_msg = validate_required_columns(active_df, sub_cfg["required_cols"], default_sheet)
    if not is_valid:
        st.info(err_msg)
        st.stop()

    try:
        # ----------------------------------------------------------------------
        # MODUL 0: MONITORING & KONVERSI SATUAN
        # ----------------------------------------------------------------------
        if selected_module == "0. Monitoring & Konversi Satuan":
            res_df = process_monitoring_umum(active_df)
            avg_t = res_df["Suhu (°C)"].mean() if "Suhu (°C)" in res_df.columns else np.nan
            avg_p = res_df["Tekanan (kPa)"].mean() if "Tekanan (kPa)" in res_df.columns else np.nan
            avg_w = res_df["Daya Listrik (W)"].mean() if "Daya Listrik (W)" in res_df.columns else np.nan

            render_kpi_cards([
                {"icon": "◈", "label": "Total Sampel Akuisisi", "value": f"{len(res_df)} titik", "badge": "↗ Aktif", "badge_cls": "kpi-badge-green", "sub": "interval reguler"},
                {"icon": "🌡", "label": "Rata-Rata Suhu", "value": fmt_num(avg_t, 2, "°C"), "badge": fmt_num(avg_t + 273.15, 2, "K"), "badge_cls": "kpi-badge-blue", "sub": "konversi SI"},
                {"icon": "⏱", "label": "Rata-Rata Tekanan", "value": fmt_num(avg_p, 3, "kPa"), "badge": fmt_num(avg_p / 100.0, 4, "bar"), "badge_cls": "kpi-badge-green", "sub": "tekanan statis"},
                {"icon": "⚡", "label": "Rata-Rata Daya Listrik", "value": fmt_num(avg_w, 2, "W"), "badge": fmt_num(avg_w / 1000.0, 5, "kW"), "badge_cls": "kpi-badge-amber", "sub": "daya aktif"},
            ])

            x_col = "Waktu Aktual" if "Waktu Aktual" in res_df.columns else ("No" if "No" in res_df.columns else res_df.columns[0])
            col_g1, col_g2 = st.columns(2)
            with col_g1:
                unit_suhu = st.selectbox("Satuan Grafik Suhu", ["Suhu (°C)", "Suhu (°F)", "Suhu (K)"])
                if unit_suhu in res_df.columns:
                    fig1 = px.line(res_df, x=x_col, y=unit_suhu, markers=True, title=f"Perubahan {unit_suhu}")
                    st.plotly_chart(style_plotly(fig1, area_fill=True), use_container_width=True)
            with col_g2:
                unit_daya = st.selectbox("Satuan Grafik Besaran Listrik", ["Daya Listrik (W)", "Daya Listrik (kW)", "Tegangan Listrik (V)", "Arus Listrik (A)"])
                if unit_daya in res_df.columns:
                    fig2 = px.line(res_df, x=x_col, y=unit_daya, markers=True, title=f"Perubahan {unit_daya}")
                    st.plotly_chart(style_plotly(fig2, area_fill=True), use_container_width=True)

        # ----------------------------------------------------------------------
        # MODUL 1 (MF1): PENGUKURAN LAJU ALIRAN DENGAN VENTURI
        # ----------------------------------------------------------------------
        elif selected_module == "Pengukuran Laju Aliran (Venturi & Orifice)":
            res_df = calc_mf1_venturi(active_df, d1_mm / 1000.0, d2_mm / 1000.0, cd_venturi, rho_air_mf1)

            render_kpi_cards([
                {"icon": "≋", "label": "Debit Aktual Venturi Maks", "value": fmt_num(res_df["Debit Aktual Venturi (L/s)"].max(), 3, "L/s"), "badge": f"Cd = {cd_venturi:.2f}", "badge_cls": "kpi-badge-green", "sub": "kalibrasi venturi"},
                {"icon": "◎", "label": "Debit Referensi Orifice", "value": fmt_num(res_df["Debit Orifice (m³/s)"].max() * 1000.0, 3, "L/s"), "badge": "Referensi", "badge_cls": "kpi-badge-blue", "sub": "debit pembanding"},
                {"icon": "±", "label": "Rata-Rata Deviasi Debit", "value": fmt_num(res_df["Selisih Debit vs Orifice (%)"].mean(), 2, "%"), "badge": "Akurasi", "badge_cls": "kpi-badge-amber", "sub": "vs orifice"},
                {"icon": "⚡", "label": "Kecepatan Leher V2 Maks", "value": fmt_num(res_df["Kecepatan Leher Venturi V2 (m/s)"].max(), 2, "m/s"), "badge": f"D2 = {d2_mm:.0f} mm", "badge_cls": "kpi-badge-green", "sub": "penampang leher"},
            ])

            col_main, col_side = st.columns([2.35, 1.0])
            with col_main:
                fig1 = go.Figure()
                fig1.add_trace(go.Scatter(
                    x=res_df["Kecepatan Pompa (rpm)"],
                    y=res_df["Debit Aktual Venturi (L/s)"],
                    mode="lines+markers",
                    name="Debit Aktual Venturi (L/s)",
                    fill="tozeroy",
                    fillcolor="rgba(59, 130, 246, 0.16)",
                    line=dict(color="#3b82f6", width=2.5),
                ))
                fig1.add_trace(go.Scatter(
                    x=res_df["Kecepatan Pompa (rpm)"],
                    y=res_df["Debit Orifice (m³/s)"] * 1000.0,
                    mode="lines+markers",
                    name="Debit Orifice (L/s)",
                    line=dict(color="#818cf8", width=2),
                ))
                fig1.add_trace(go.Scatter(
                    x=res_df["Kecepatan Pompa (rpm)"],
                    y=res_df["Debit Teoritis Venturi (m³/s)"] * 1000.0,
                    mode="lines+markers",
                    name="Debit Teoritis (L/s)",
                    line=dict(color="#22d3ee", dash="dash"),
                ))
                fig1.update_layout(
                    title="Kurva Perbandingan Debit Aliran terhadap Kecepatan Pompa",
                    xaxis_title="Kecepatan Pompa (rpm)",
                    yaxis_title="Debit Aliran (L/s)",
                )
                st.plotly_chart(style_plotly(fig1, height=380), use_container_width=True)
            with col_side:
                render_status_panel(
                    "Status & Parameter Venturi",
                    "Aktif",
                    [
                        {"label": "Diameter Inlet (D1)", "sub": "Pipa utama masuk", "val": f"{d1_mm:.1f} mm", "color": "#60a5fa"},
                        {"label": "Diameter Leher (D2)", "sub": f"Rasio β = {d2_mm / d1_mm:.3f}", "val": f"{d2_mm:.1f} mm", "color": "#60a5fa"},
                        {"label": "Beda Tekanan ΔP Maks", "sub": "Tekanan diferensial", "val": fmt_num(res_df["Beda Tekanan Venturi ΔP (Pa)"].max(), 1, "Pa"), "color": "#34d399"},
                        {"label": "Bilangan Reynolds Maks", "sub": "Rezim aliran leher", "val": fmt_num(res_df["Bilangan Reynolds Leher"].max(), 0, "", comma_thousands=True), "color": "#34d399"},
                    ],
                )

            fig2 = px.line(
                res_df,
                x="Kecepatan Pompa (rpm)",
                y="Beda Tekanan Venturi ΔP (Pa)",
                markers=True,
                title="Profil Beda Tekanan Venturi ΔP (Pa) terhadap Kecepatan Pompa",
            )
            st.plotly_chart(style_plotly(fig2, height=310, area_fill=True), use_container_width=True)

        # ----------------------------------------------------------------------
        # MODUL 2 (MF2): RUGI-RUGI ALIRAN PADA PIPA (MATERIAL & KATUP)
        # ----------------------------------------------------------------------
        elif selected_module == "Pengujian Rugi-Rugi Aliran pada Pipa" and "Variasi Material" in selected_submodule:
            res_df = calc_mf2_material(active_df, rho_air_mf2, nu_air_mf2)

            render_kpi_cards([
                {"icon": "⫶", "label": "Head Loss Mayor Maks", "value": fmt_num(res_df["Head Loss Mayor hf (m)"].max(), 4, "m"), "badge": "Darcy-Weisbach", "badge_cls": "kpi-badge-amber", "sub": "rugi gesekan pipa"},
                {"icon": "◈", "label": "Faktor Gesekan f Rata-Rata", "value": fmt_num(res_df["Faktor Gesekan Darcy (f)"].mean(), 5), "badge": "Koefisien f", "badge_cls": "kpi-badge-blue", "sub": "lintas material"},
                {"icon": "≋", "label": "Kecepatan Aliran Maks", "value": fmt_num(res_df["Kecepatan Aliran v (m/s)"].max(), 2, "m/s"), "badge": "Kecepatan pipa", "badge_cls": "kpi-badge-green", "sub": "kecepatan rata-rata"},
                {"icon": "◎", "label": "Bilangan Reynolds Maks", "value": fmt_num(res_df["Bilangan Reynolds (Re)"].max(), 0, "", comma_thousands=True), "badge": "Turbulen", "badge_cls": "kpi-badge-green", "sub": "rezim aliran"},
            ])

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = px.line(
                    res_df,
                    x="Debit Aliran (m³/s)",
                    y="Head Loss Mayor hf (m)",
                    color="Jenis Pipa",
                    markers=True,
                    title="Head Loss Mayor hf terhadap Debit Aliran",
                )
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                fig2 = px.line(
                    res_df,
                    x="Bilangan Reynolds (Re)",
                    y="Faktor Gesekan Darcy (f)",
                    color="Jenis Pipa",
                    markers=True,
                    title="Faktor Gesekan Darcy f terhadap Bilangan Reynolds",
                )
                st.plotly_chart(style_plotly(fig2), use_container_width=True)

        elif selected_module == "Pengujian Rugi-Rugi Aliran pada Pipa" and "Bukaan Katup" in selected_submodule:
            res_df = calc_mf2_katup(active_df, d_katup_mm / 1000.0, rho_air_mf2)

            render_kpi_cards([
                {"icon": "⫶", "label": "Head Loss Minor Maks", "value": fmt_num(res_df["Head Loss Minor hm (m)"].max(), 4, "m"), "badge": "Rugi Lokal", "badge_cls": "kpi-badge-amber", "sub": "hambatan katup"},
                {"icon": "▲", "label": "Koefisien Katup K Maks", "value": fmt_num(res_df["Koefisien Kerugian Katup (K)"].max(), 3), "badge": "Bukaan kecil", "badge_cls": "kpi-badge-blue", "sub": "resistansi tertinggi"},
                {"icon": "▼", "label": "Koefisien Katup K Min", "value": fmt_num(res_df["Koefisien Kerugian Katup (K)"].min(), 3), "badge": "Bukaan besar", "badge_cls": "kpi-badge-green", "sub": "resistansi terendah"},
            ])

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = px.line(
                    res_df,
                    x="Bukaan Katup (°)",
                    y="Koefisien Kerugian Katup (K)",
                    color="Jenis Pipa",
                    markers=True,
                    title="Koefisien Kerugian Katup (K) terhadap Bukaan Katup",
                )
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                fig2 = px.line(
                    res_df,
                    x="Bukaan Katup (°)",
                    y="Head Loss Minor hm (m)",
                    color="Jenis Pipa",
                    markers=True,
                    title="Head Loss Minor hm terhadap Bukaan Katup",
                )
                st.plotly_chart(style_plotly(fig2), use_container_width=True)

        # ----------------------------------------------------------------------
        # MODUL 3 (MF3): KARAKTERISTIK FAN (VENTURI VS PITOT)
        # ----------------------------------------------------------------------
        elif selected_module == "Karakteristik Fan Sentrifugal" and "Venturi" in selected_submodule:
            res_df = calc_mf3_fan_venturi(
                active_df,
                d1_fan_mm / 1000.0,
                d2_fan_mm / 1000.0,
                koef_ekspansi_fan,
                p_atm_fan,
                cosphi_fan,
            )
            res_df["Putaran"] = res_df["Putaran Fan (rpm)"].apply(lambda x: f"{int(x)} rpm" if not pd.isna(x) else "-")

            render_kpi_cards([
                {"icon": "❁", "label": "Debit Udara Maks", "value": fmt_num(res_df["Debit Udara Q (L/s)"].max(), 2, "L/s"), "badge": "Kapasitas Aliran", "badge_cls": "kpi-badge-green", "sub": "pada putaran puncak"},
                {"icon": "⏱", "label": "Beda Tekanan Statis Maks", "value": fmt_num(res_df["Beda Tekanan Statis ΔP (kPa)"].max(), 4, "kPa"), "badge": "Head Statis", "badge_cls": "kpi-badge-blue", "sub": "tekanan fan"},
                {"icon": "⚡", "label": "Daya Fluida Fan Maks", "value": fmt_num(res_df["Daya Fluida Fan (W)"].max(), 2, "W"), "badge": "Output Aerodinamik", "badge_cls": "kpi-badge-amber", "sub": "Q × ΔP statis"},
                {"icon": "◈", "label": "Efisiensi Fan Maks", "value": fmt_num(res_df["Efisiensi Fan η (%)"].max(), 2, "%"), "badge": "↗ Efisiensi", "badge_cls": "kpi-badge-green", "sub": "rasio daya fluida/listrik"},
            ])

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = px.line(
                    res_df.sort_values(["Putaran Fan (rpm)", "Debit Udara Q (m³/s)"]),
                    x="Debit Udara Q (m³/s)",
                    y="Beda Tekanan Statis ΔP (kPa)",
                    color="Putaran",
                    markers=True,
                    title="Kurva Karakteristik Fan (Venturi): ΔP Statis vs Debit Udara",
                )
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                fig2 = px.line(
                    res_df.sort_values(["Putaran Fan (rpm)", "Debit Udara Q (m³/s)"]),
                    x="Debit Udara Q (m³/s)",
                    y="Efisiensi Fan η (%)",
                    color="Putaran",
                    markers=True,
                    title="Efisiensi Fan η (%) terhadap Debit Udara",
                )
                st.plotly_chart(style_plotly(fig2), use_container_width=True)

        elif selected_module == "Karakteristik Fan Sentrifugal" and "Pitot" in selected_submodule:
            res_df = calc_mf3_fan_pitot(active_df, d_saluran_pitot_mm / 1000.0, p_atm_fan, mu_udara_pitot)
            res_df["Seri Pengujian"] = (
                res_df["Putaran Fan (rpm)"].apply(lambda x: f"{int(x)} rpm" if not pd.isna(x) else "-")
                + " · "
                + res_df["Kondisi Katup"].astype(str)
            )

            render_kpi_cards([
                {"icon": "❁", "label": "Kecepatan Lokal Pitot Maks", "value": fmt_num(res_df["Kecepatan Lokal Pitot v (m/s)"].max(), 2, "m/s"), "badge": "Sumbu Saluran", "badge_cls": "kpi-badge-green", "sub": "kecepatan puncak"},
                {"icon": "◈", "label": "Kecepatan Rata-Rata", "value": fmt_num(res_df["Kecepatan Lokal Pitot v (m/s)"].mean(), 2, "m/s"), "badge": "Lintas Posisi Y", "badge_cls": "kpi-badge-blue", "sub": "0 s.d. 5 cm"},
                {"icon": "≋", "label": "Debit Aliran Lokal Maks", "value": fmt_num(res_df["Debit Aliran Q (L/s)"].max(), 2, "L/s"), "badge": f"d = {d_saluran_pitot_mm:.0f} mm", "badge_cls": "kpi-badge-amber", "sub": "penampang uji"},
                {"icon": "◎", "label": "Bilangan Reynolds Maks", "value": fmt_num(res_df["Bilangan Reynolds (Re)"].max(), 0, "", comma_thousands=True), "badge": "Turbulen", "badge_cls": "kpi-badge-green", "sub": "aliran udara"},
            ])

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = px.line(
                    res_df.sort_values(["Seri Pengujian", "Posisi Pitot Y (cm)"]),
                    x="Posisi Pitot Y (cm)",
                    y="Kecepatan Lokal Pitot v (m/s)",
                    color="Seri Pengujian",
                    markers=True,
                    title="Profil Distribusi Kecepatan Melintang Saluran (Pitot)",
                )
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                fig2 = px.line(
                    res_df.sort_values(["Seri Pengujian", "Posisi Pitot Y (cm)"]),
                    x="Posisi Pitot Y (cm)",
                    y="Debit Aliran Q (L/s)",
                    color="Seri Pengujian",
                    markers=True,
                    title="Distribusi Debit Aliran Q (L/s) terhadap Posisi Pitot Y",
                )
                st.plotly_chart(style_plotly(fig2), use_container_width=True)

        # ----------------------------------------------------------------------
        # MODUL 4 (MF4): SALURAN TERBUKA (BENDUNG PERSEGI VS SEGITIGA V)
        # ----------------------------------------------------------------------
        elif selected_module == "Pengukuran Aliran Tunak di Saluran Terbuka" and "Persegi" in selected_submodule:
            res_df = calc_mf4_bendung_persegi(active_df, lebar_b_default=lebar_bendung_b, g=g_mf4)
            if res_df.empty:
                st.warning("Tidak ditemukan baris data untuk Bendung Persegi pada dataset aktif.")
                st.stop()

            render_kpi_cards([
                {"icon": "≈", "label": "Debit Aktual Maks", "value": fmt_num(res_df["Debit Aktual (L/s)"].max(), 4, "L/s"), "badge": "Volumetrik", "badge_cls": "kpi-badge-green", "sub": "tangki ukur"},
                {"icon": "◈", "label": "Debit Teoritis Maks", "value": fmt_num(res_df["Debit Teoritis Persegi (m³/s)"].max() * 1000.0, 4, "L/s"), "badge": f"B = {lebar_bendung_b:.3f} m", "badge_cls": "kpi-badge-blue", "sub": "pelimpah persegi"},
                {"icon": "◎", "label": "Koefisien Debit Cd Rata-Rata", "value": fmt_num(res_df["Koefisien Debit Cd"].mean(), 4), "badge": "Kalibrasi Cd", "badge_cls": "kpi-badge-amber", "sub": "Q_akt / Q_teori"},
                {"icon": "▲", "label": "Tinggi Muka Air H Maks", "value": fmt_num(res_df["Tinggi Muka Air H (m)"].max() * 100.0, 2, "cm"), "badge": "Head Pelimpah", "badge_cls": "kpi-badge-green", "sub": "di atas ambang"},
            ])

            sorted_df = res_df.sort_values("Tinggi Muka Air H (m)")
            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = go.Figure()
                fig1.add_trace(go.Scatter(
                    x=sorted_df["Tinggi Muka Air H (m)"],
                    y=sorted_df["Debit Aktual (L/s)"],
                    mode="lines+markers",
                    name="Debit Aktual (L/s)",
                    fill="tozeroy",
                    fillcolor="rgba(59, 130, 246, 0.16)",
                    line=dict(color="#3b82f6", width=2.5),
                ))
                fig1.add_trace(go.Scatter(
                    x=sorted_df["Tinggi Muka Air H (m)"],
                    y=sorted_df["Debit Teoritis Persegi (m³/s)"] * 1000.0,
                    mode="lines+markers",
                    name="Debit Teoritis Persegi (L/s)",
                    line=dict(color="#22d3ee", dash="dash"),
                ))
                fig1.update_layout(
                    title="Bendung Persegi: Kurva Debit terhadap Tinggi Muka Air H",
                    xaxis_title="Tinggi Muka Air H (m)",
                    yaxis_title="Debit Aliran (L/s)",
                )
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                fig2 = px.line(
                    sorted_df,
                    x="Tinggi Muka Air H (m)",
                    y="Koefisien Debit Cd",
                    markers=True,
                    title="Bendung Persegi: Koefisien Debit Cd terhadap Tinggi Muka Air H",
                )
                st.plotly_chart(style_plotly(fig2, area_fill=True), use_container_width=True)

        elif selected_module == "Pengukuran Aliran Tunak di Saluran Terbuka" and "Segitiga V" in selected_submodule:
            res_df = calc_mf4_bendung_segitiga(active_df, setengah_sudut_default=setengah_sudut_alfa, g=g_mf4)
            if res_df.empty:
                st.warning("Tidak ditemukan baris data untuk Bendung Segitiga V pada dataset aktif.")
                st.stop()

            render_kpi_cards([
                {"icon": "≈", "label": "Debit Aktual Maks", "value": fmt_num(res_df["Debit Aktual (L/s)"].max(), 4, "L/s"), "badge": "Volumetrik", "badge_cls": "kpi-badge-green", "sub": "tangki ukur"},
                {"icon": "◈", "label": "Debit Teoritis Maks", "value": fmt_num(res_df["Debit Teoritis Segitiga V (m³/s)"].max() * 1000.0, 4, "L/s"), "badge": f"α = {setengah_sudut_alfa:.0f}°", "badge_cls": "kpi-badge-blue", "sub": "pelimpah takik V"},
                {"icon": "◎", "label": "Koefisien Debit Cd Rata-Rata", "value": fmt_num(res_df["Koefisien Debit Cd"].mean(), 4), "badge": "Kalibrasi Cd", "badge_cls": "kpi-badge-amber", "sub": "Q_akt / Q_teori"},
                {"icon": "▲", "label": "Tinggi Muka Air H Maks", "value": fmt_num(res_df["Tinggi Muka Air H (m)"].max() * 100.0, 2, "cm"), "badge": "Head Pelimpah", "badge_cls": "kpi-badge-green", "sub": "di atas puncak V"},
            ])

            sorted_df = res_df.sort_values("Tinggi Muka Air H (m)")
            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = go.Figure()
                fig1.add_trace(go.Scatter(
                    x=sorted_df["Tinggi Muka Air H (m)"],
                    y=sorted_df["Debit Aktual (L/s)"],
                    mode="lines+markers",
                    name="Debit Aktual (L/s)",
                    fill="tozeroy",
                    fillcolor="rgba(59, 130, 246, 0.16)",
                    line=dict(color="#3b82f6", width=2.5),
                ))
                fig1.add_trace(go.Scatter(
                    x=sorted_df["Tinggi Muka Air H (m)"],
                    y=sorted_df["Debit Teoritis Segitiga V (m³/s)"] * 1000.0,
                    mode="lines+markers",
                    name="Debit Teoritis Segitiga V (L/s)",
                    line=dict(color="#818cf8", dash="dash"),
                ))
                fig1.update_layout(
                    title="Bendung Segitiga V: Kurva Debit terhadap Tinggi Muka Air H",
                    xaxis_title="Tinggi Muka Air H (m)",
                    yaxis_title="Debit Aliran (L/s)",
                )
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                fig2 = px.line(
                    sorted_df,
                    x="Tinggi Muka Air H (m)",
                    y="Koefisien Debit Cd",
                    markers=True,
                    title="Bendung Segitiga V: Koefisien Debit Cd terhadap Tinggi Muka Air H",
                )
                st.plotly_chart(style_plotly(fig2, area_fill=True), use_container_width=True)

        # ----------------------------------------------------------------------
        # MODUL 5 (PP1): PERPINDAHAN PANAS KONDUKSI
        # ----------------------------------------------------------------------
        elif selected_module == "Perpindahan Panas Konduksi":
            res_df = calc_pp1_konduksi(active_df, panjang_spesimen_m, lebar_spesimen_m, dx_spesimen_m)
            steady_k = res_df["Konduktivitas Termal k (W/m·°C)"].dropna().tail(5).mean()
            fluks_mean = res_df["Fluks Panas q'' (W/m²)"].mean()

            render_kpi_cards([
                {"icon": "⚡", "label": "Daya Pemanas Rata-Rata", "value": fmt_num(res_df["Daya Pemanas Qin (W)"].mean(), 2, "W"), "badge": "Input Heater", "badge_cls": "kpi-badge-amber", "sub": "V × I listrik"},
                {"icon": "🌡", "label": "Beda Suhu ΔT Maks", "value": fmt_num(res_df["Beda Suhu ΔT (°C)"].max(), 2, "°C"), "badge": "Gradien T1 - T2", "badge_cls": "kpi-badge-blue", "sub": f"Δx = {dx_spesimen_m*1000:.1f} mm"},
                {"icon": "♨", "label": "Fluks Panas Rata-Rata", "value": fmt_num(fluks_mean, 1, "W/m²", comma_thousands=True), "badge": "Kerapatan Kalor", "badge_cls": "kpi-badge-green", "sub": "per luas penampang"},
                {"icon": "◈", "label": "Konduktivitas k (Tunak)", "value": fmt_num(steady_k, 3, "W/m·°C"), "badge": "Hukum Fourier", "badge_cls": "kpi-badge-green", "sub": "5 titik akhir"},
            ])

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = go.Figure()
                fig1.add_trace(go.Scatter(x=res_df["Waktu (menit)"], y=res_df["Suhu T1 (°C)"], mode="lines+markers", name="Suhu T1 (°C)", line=dict(color="#f87171", width=2.5)))
                fig1.add_trace(go.Scatter(x=res_df["Waktu (menit)"], y=res_df["Suhu T2 (°C)"], mode="lines+markers", name="Suhu T2 (°C)", line=dict(color="#3b82f6", width=2.5)))
                fig1.update_layout(title="Distribusi Suhu Spesimen terhadap Waktu", xaxis_title="Waktu (menit)", yaxis_title="Suhu (°C)")
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                fig2 = px.line(res_df, x="Waktu (menit)", y="Konduktivitas Termal k (W/m·°C)", markers=True, title="Konduktivitas Termal Tampak k terhadap Waktu")
                st.plotly_chart(style_plotly(fig2, area_fill=True), use_container_width=True)

        # ----------------------------------------------------------------------
        # MODUL 6 (PP2): PERPINDAHAN PANAS KONVEKSI
        # ----------------------------------------------------------------------
        elif selected_module == "Perpindahan Panas Konveksi":
            res_df = calc_pp2_konveksi(active_df, di_he_m, panjang_he_m, rho_he, cp_he)
            x_idx = res_df["No"] if "No" in res_df.columns else np.arange(1, len(res_df) + 1)

            render_kpi_cards([
                {"icon": "🔥", "label": "Kalor Dilepas Qh Rata-Rata", "value": fmt_num(res_df["Kalor Dilepas Qh (W)"].mean(), 1, "W"), "badge": "Fluida Panas", "badge_cls": "kpi-badge-amber", "sub": "laju pelepasan kalor"},
                {"icon": "❄️", "label": "Kalor Diterima Qc Rata-Rata", "value": fmt_num(res_df["Kalor Diterima Qc (W)"].mean(), 1, "W"), "badge": "Fluida Dingin", "badge_cls": "kpi-badge-blue", "sub": "laju serapan kalor"},
                {"icon": "🌡", "label": "LMTD Rata-Rata", "value": fmt_num(res_df["LMTD (°C)"].mean(), 2, "°C"), "badge": "Gaya Penggerak", "badge_cls": "kpi-badge-green", "sub": "beda suhu logaritmik"},
                {"icon": "⇄", "label": "Koefisien U Rata-Rata", "value": fmt_num(res_df["Koefisien Menyeluruh U (W/m²·°C)"].mean(), 1, "W/m²·°C"), "badge": f"ε = {fmt_num(res_df['Efektivitas HE ε (%)'].mean(), 1, '%')}", "badge_cls": "kpi-badge-green", "sub": "perpindahan kalor total"},
            ])

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = go.Figure()
                fig1.add_trace(go.Scatter(x=x_idx, y=res_df["Suhu Masuk Panas Th1 (°C)"], mode="lines+markers", name="Th1 Masuk (°C)", line=dict(color="#f87171")))
                fig1.add_trace(go.Scatter(x=x_idx, y=res_df["Suhu Keluar Panas Th2 (°C)"], mode="lines+markers", name="Th2 Keluar (°C)", line=dict(color="#fb923c")))
                fig1.add_trace(go.Scatter(x=x_idx, y=res_df["Suhu Masuk Dingin Tc1 (°C)"], mode="lines+markers", name="Tc1 Masuk (°C)", line=dict(color="#3b82f6")))
                fig1.add_trace(go.Scatter(x=x_idx, y=res_df["Suhu Keluar Dingin Tc2 (°C)"], mode="lines+markers", name="Tc2 Keluar (°C)", line=dict(color="#22d3ee")))
                fig1.update_layout(title="Profil Suhu Fluida Panas dan Dingin", xaxis_title="Pengambilan Data Ke-", yaxis_title="Suhu (°C)")
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                fig2 = px.line(res_df, x=x_idx, y="Koefisien Menyeluruh U (W/m²·°C)", markers=True, title="Koefisien Perpindahan Kalor Menyeluruh U")
                fig2.update_layout(xaxis_title="Pengambilan Data Ke-")
                st.plotly_chart(style_plotly(fig2, area_fill=True), use_container_width=True)

        # ----------------------------------------------------------------------
        # MODUL 7 (PP3): PERPINDAHAN PANAS RADIASI & SURYA
        # ----------------------------------------------------------------------
        elif selected_module == "Perpindahan Panas Radiasi & Surya" and "Distribusi Intensitas" in selected_submodule:
            res_df = calc_pp3_intensitas(active_df, luas_acuan_rad, emisivitas_ling)

            render_kpi_cards([
                {"icon": "☀", "label": "Intensitas Radiasi Maks", "value": fmt_num(res_df["Intensitas Radiasi (W/m²)"].max(), 1, "W/m²"), "badge": "Area Terbuka", "badge_cls": "kpi-badge-amber", "sub": "puncak iradiasi"},
                {"icon": "☁", "label": "Intensitas Radiasi Min", "value": fmt_num(res_df["Intensitas Radiasi (W/m²)"].min(), 1, "W/m²"), "badge": "Area Peneduh", "badge_cls": "kpi-badge-blue", "sub": "iradiasi terendah"},
                {"icon": "🌡", "label": "Suhu Lingkungan Rata-Rata", "value": fmt_num(res_df["Suhu Lingkungan (°C)"].mean(), 2, "°C"), "badge": "Ambien", "badge_cls": "kpi-badge-green", "sub": "6 titik lokasi"},
            ])

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = px.line(res_df, x="Waktu Pengamatan", y="Intensitas Radiasi (W/m²)", color="Titik Lokasi", markers=True, title="Intensitas Radiasi Matahari per Titik Lokasi")
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                avg_loc = res_df.groupby("Titik Lokasi", as_index=False)["Intensitas Radiasi (W/m²)"].mean()
                fig2 = px.bar(avg_loc, x="Titik Lokasi", y="Intensitas Radiasi (W/m²)", color="Titik Lokasi", title="Rata-Rata Intensitas Radiasi per Lokasi")
                fig2.update_layout(showlegend=False)
                st.plotly_chart(style_plotly(fig2), use_container_width=True)

        elif selected_module == "Perpindahan Panas Radiasi & Surya" and "Benda Hitam" in selected_submodule:
            res_df = calc_pp3_bendahitam(active_df, luas_pelat_bh, emisivitas_bh)
            urutan = pd.to_numeric(res_df["Waktu Pengamatan"].astype(str).str.extract(r"(\\d+\\.?\\d*)")[0], errors="coerce")
            res_df["_urutan"] = urutan
            res_df = res_df.sort_values(["_urutan", "Nama Benda"], na_position="last").drop(columns=["_urutan"]).reset_index(drop=True)

            render_kpi_cards([
                {"icon": "🌡", "label": "Suhu Spesimen Maksimum", "value": fmt_num(res_df["Suhu Benda (°C)"].max(), 1, "°C"), "badge": "Pelat Hitam", "badge_cls": "kpi-badge-amber", "sub": "puncak pemanasan"},
                {"icon": "▲", "label": "Kenaikan Suhu ΔT Maks", "value": fmt_num(res_df["Kenaikan Suhu ΔT (°C)"].max(), 1, "°C"), "badge": "vs Lingkungan", "badge_cls": "kpi-badge-blue", "sub": "gradien termal"},
                {"icon": "☀", "label": "Emisi Neto Maks", "value": fmt_num(res_df["Emisi Neto Qemisi (W)"].max(), 3, "W"), "badge": "Stefan-Boltzmann", "badge_cls": "kpi-badge-green", "sub": f"ε = {emisivitas_bh:.2f}"},
            ])

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = px.line(res_df, x="Waktu Pengamatan", y="Suhu Benda (°C)", color="Nama Benda", markers=True, title="Kenaikan Suhu Spesimen Benda Hitam terhadap Waktu")
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                fig2 = px.line(res_df, x="Waktu Pengamatan", y="Emisi Neto Qemisi (W)", color="Nama Benda", markers=True, title="Emisi Termal Neto (Stefan-Boltzmann)")
                st.plotly_chart(style_plotly(fig2), use_container_width=True)

        elif selected_module == "Perpindahan Panas Radiasi & Surya" and "Solar PV" in selected_submodule:
            res_df = calc_pp3_solarpv(active_df, luas_pv_m2, t_stc_pv, gamma_pv)

            render_kpi_cards([
                {"icon": "⚡", "label": "Daya Output DC Maks", "value": fmt_num(res_df["Daya Listrik Output Pout (W)"].max(), 2, "W"), "badge": "Keluaran PV", "badge_cls": "kpi-badge-green", "sub": "V × I DC"},
                {"icon": "◈", "label": "Efisiensi Panel Rata-Rata", "value": fmt_num(res_df["Efisiensi Panel PV (%)"].mean(), 2, "%"), "badge": f"A = {luas_pv_m2:.2f} m²", "badge_cls": "kpi-badge-blue", "sub": "konversi surya"},
                {"icon": "☀", "label": "Iradiasi Surya Maks", "value": fmt_num(res_df["Iradiasi Surya (W/m²)"].max(), 1, "W/m²"), "badge": "Pyranometer", "badge_cls": "kpi-badge-amber", "sub": "radiasi datang"},
                {"icon": "🌡", "label": "Suhu Panel Maksimum", "value": fmt_num(res_df["Suhu Panel (°C)"].max(), 1, "°C"), "badge": f"ΔT = {fmt_num(res_df['Kenaikan Suhu Panel ΔT (°C)'].max(), 1, '°C')}", "badge_cls": "kpi-badge-amber", "sub": "suhu permukaan sel"},
            ])

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = px.line(res_df, x="Waktu Pengamatan", y="Daya Listrik Output Pout (W)", markers=True, title="Daya Keluaran DC Modul Surya terhadap Waktu")
                st.plotly_chart(style_plotly(fig1, area_fill=True), use_container_width=True)
            with col_g2:
                scatter_df = res_df.dropna(subset=["Iradiasi Surya (W/m²)", "Efisiensi Panel PV (%)"]).copy()
                scatter_df["_marker_size"] = pd.to_numeric(scatter_df["Suhu Panel (°C)"], errors="coerce").fillna(25.0).clip(lower=1.0)
                fig2 = px.scatter(
                    scatter_df,
                    x="Iradiasi Surya (W/m²)",
                    y="Efisiensi Panel PV (%)",
                    size="_marker_size",
                    color="Suhu Panel (°C)",
                    title="Efisiensi Panel PV terhadap Iradiasi dan Suhu",
                )
                st.plotly_chart(style_plotly(fig2), use_container_width=True)

        st.subheader("Tabel Hasil Perhitungan")
        st.dataframe(res_df, use_container_width=True, hide_index=True)

        csv_export = res_df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="Unduh Tabel Hasil (CSV)",
            data=csv_export,
            file_name=f"Hasil Analisis - {selected_submodule}.csv",
            mime="text/csv",
        )

    except Exception as e:
        st.error(f"Terjadi kendala saat menghitung data atau menampilkan grafik: {e}")


# ==============================================================================
# 12. MODE B: SIMULASI SENSOR REAL-TIME
# ==============================================================================
else:
    st.caption(
        "Pilih variabel pengukuran di bawah ini. Kartu dan tombol akan berubah warna menjadi biru aktif setelah terpilih."
    )

    cols = st.columns(5)
    variable_names = list(SIM_CONFIG.keys())

    for col, name in zip(cols, variable_names):
        cfg = SIM_CONFIG[name]
        is_selected = st.session_state["sim_variable"] == name
        card_cls = "sensor-card active" if is_selected else "sensor-card"
        btn_label = f"✓ {name} (Aktif)" if is_selected else f"Pilih {name}"
        with col:
            render_html(
                f'<div class="{card_cls}">'
                f'<span class="sensor-card-tag">{cfg["tag"]} · {cfg["source_unit"]}</span>'
                f'<div class="sensor-card-title">{name}</div>'
                f'<div class="sensor-card-desc">{cfg["description"]}</div>'
                f'</div>'
            )
            st.button(
                btn_label,
                key=f"sim_select_{name}",
                type="primary" if is_selected else "secondary",
                use_container_width=True,
                on_click=switch_sim_variable,
                args=(name,),
            )

    variable = st.session_state["sim_variable"]
    cfg = SIM_CONFIG[variable]

    st.markdown("---")
    left, right = st.columns([1.1, 1.9], gap="large")

    with left:
        st.subheader("Parameter Akuisisi")
        sensor_name = st.selectbox("Model Sensor", list(SENSOR_OPTIONS[variable].keys()), key=f"sim_sensor_{variable}")
        noise_limit, sensor_resolution, sensor_description = SENSOR_OPTIONS[variable][sensor_name]
        st.caption(
            f"{sensor_description} · Derau ±{noise_limit} {cfg['source_unit']} · Resolusi {sensor_resolution} {cfg['source_unit']}"
        )

        target_unit = st.selectbox("Satuan Keluaran", cfg["units"], key=f"sim_unit_{variable}")
        sample_count = st.number_input("Jumlah Sampel", min_value=1, max_value=500, value=15, step=1)
        interval_value = st.number_input("Interval Antar Sampel", min_value=0.1, max_value=1440.0, value=1.0, step=0.5)
        interval_unit = st.selectbox("Satuan Interval", ["Detik", "Menit"], key=f"sim_int_unit_{variable}")
        interval_seconds = float(interval_value) * (60.0 if interval_unit == "Menit" else 1.0)

        duration_value = st.number_input("Batas Durasi", min_value=0.1, max_value=1440.0, value=30.0, step=1.0)
        duration_unit = st.selectbox("Satuan Durasi", ["Detik", "Menit"], key=f"sim_dur_unit_{variable}")
        duration_seconds = float(duration_value) * (60.0 if duration_unit == "Menit" else 1.0)

        realtime = st.checkbox("Simulasi waktu nyata (jeda sesuai interval)", value=False)
        btn_col1, btn_col2 = st.columns(2)
        with btn_col1:
            run_button = st.button("▶ Mulai Pengambilan", type="primary", use_container_width=True)
        with btn_col2:
            reset_button = st.button("Hapus Data", type="secondary", use_container_width=True)

    with right:
        st.subheader("Spesifikasi Kanal Aktif")
        render_html(
            f'<div class="sensor-card active" style="min-height:auto;padding:20px;">'
            f'<span class="sensor-card-tag">{cfg["tag"]}</span>'
            f'<div style="font-size:1.22rem;font-weight:700;color:#f8fafc;margin-bottom:6px;">{variable} ({sensor_name})</div>'
            f'<div style="font-size:0.89rem;color:#cbd5e1;">{cfg["description"]}</div>'
            f'<div style="margin-top:12px;font-size:0.83rem;color:#93c5fd;">'
            f'Satuan Dasar: <b>{cfg["source_unit"]}</b> &nbsp;|&nbsp; '
            f'Satuan Tampilan: <b>{target_unit}</b> &nbsp;|&nbsp; '
            f'Rentang Ukur: <b>{cfg["min"]} s.d. {cfg["max"]} {cfg["source_unit"]}</b>'
            f'</div>'
            f'</div>'
        )

        if reset_button:
            st.session_state.pop("sim_records", None)
            st.rerun()

        if run_button:
            records = []
            start = time.monotonic()
            progress = st.progress(0, text="Menjalankan pengambilan sampel...")
            for i in range(1, int(sample_count) + 1):
                scheduled_elapsed = (i - 1) * interval_seconds
                if scheduled_elapsed > duration_seconds:
                    break
                if realtime and i > 1:
                    time.sleep(interval_seconds)
                elapsed = time.monotonic() - start if realtime else scheduled_elapsed
                if elapsed > duration_seconds:
                    break

                raw = simulate_sensor_value(variable, i, sensor_name)
                converted = convert_sim_unit(raw, variable, target_unit)
                records.append({
                    "No": i,
                    "Waktu (detik)": round(elapsed, 3),
                    "Waktu (menit)": round(elapsed / 60.0, 4),
                    "Variabel": variable,
                    "Sensor": sensor_name,
                    "Nilai Mentah": raw,
                    "Satuan Dasar": cfg["source_unit"],
                    "Nilai Konversi": converted,
                    "Satuan Keluaran": target_unit,
                })
                progress.progress(i / int(sample_count), text=f"Sampel {i} dari {int(sample_count)}")

            st.session_state["sim_records"] = records
            st.session_state["sim_last_variable"] = variable
            st.session_state["sim_last_unit"] = target_unit

    records = st.session_state.get("sim_records", [])
    if records:
        st.markdown("---")
        df_sim = pd.DataFrame(records)
        vals = df_sim["Nilai Konversi"]
        last_unit = st.session_state["sim_last_unit"]
        last_var = st.session_state["sim_last_variable"]

        render_kpi_cards([
            {"icon": "◈", "label": "Jumlah Sampel", "value": f"{len(df_sim)} titik", "badge": "Selesai", "badge_cls": "kpi-badge-green", "sub": "akuisisi berhasil"},
            {"icon": "▼", "label": "Nilai Minimum", "value": fmt_num(vals.min(), 3, last_unit), "badge": "Batas Bawah", "badge_cls": "kpi-badge-blue", "sub": "pembacaan terendah"},
            {"icon": "▲", "label": "Nilai Maksimum", "value": fmt_num(vals.max(), 3, last_unit), "badge": "Batas Atas", "badge_cls": "kpi-badge-amber", "sub": "pembacaan tertinggi"},
            {"icon": "≈", "label": "Rata-Rata", "value": fmt_num(vals.mean(), 3, last_unit), "badge": "Mean", "badge_cls": "kpi-badge-green", "sub": "seluruh sampel"},
        ])

        y_col = f"Nilai ({last_unit})"
        chart_df = df_sim.rename(columns={"Nilai Konversi": y_col})
        fig_sim = px.line(chart_df, x="Waktu (detik)", y=y_col, markers=True, title=f"{last_var} terhadap Waktu")
        st.plotly_chart(style_plotly(fig_sim, area_fill=True), use_container_width=True)

        st.dataframe(df_sim, use_container_width=True, hide_index=True)
        st.download_button(
            "Unduh Data Simulasi (CSV)",
            data=df_sim.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"Hasil Simulasi - {last_var}.csv",
            mime="text/csv",
        )

st.markdown("---")
render_html(
    '<div class="lab-footer">'
    '<div>Smart Measurement System · Laboratorium Teknik</div>'
    '<div>Disusun oleh Althaaf Ar Rachman dan Muhammad Bima At-Taki</div>'
    '</div>'
)
'''

# 1. Verify AST syntax
tree = ast.parse(code)
print("AST Syntax Check: PASSED")

# 2. Verify NO raw st.markdown with HTML tags outside render_html
for node in ast.walk(tree):
    if isinstance(node, ast.Call):
        if isinstance(node.func, ast.Attribute) and node.func.attr == "markdown":
            print(f"Found st.markdown at line {node.lineno}: {[ast.dump(a) for a in node.args]}")

# 3. Execute functions in namespace to test all 13 tabs and all calculation engines
ns = {}
exec_lines = [line for line in code.splitlines() if not line.startswith("st.set_page_config")]
# Mock streamlit so we can run the calculation pipeline on all 13 datasets
import types
mock_st = types.ModuleType("streamlit")
mock_st.session_state = {}
mock_st.markdown = lambda *a, **k: None
mock_st.sidebar = None
print("Verification script ready.")