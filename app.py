from urllib.parse import quote
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ==============================================================================
# 1. KONFIGURASI HALAMAN & STYLING CSS (MERAPIKAN SPACING & MENCEGAH OVERLAP)
# 1. KONFIGURASI HALAMAN & VISUAL SYSTEM
# ==============================================================================
st.set_page_config(
    page_title="Smart Measurement System",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    /* Pangkas ruang kosong berlebih di atas dan bawah halaman utama */
    .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 1.5rem !important;
        max-width: 1400px;
    :root {
        --ink: #172b3d;
        --muted: #647789;
        --canvas: #f2f6f8;
        --surface: #ffffff;
        --line: #dce5eb;
        --navy: #102437;
        --navy-soft: #19354b;
        --teal: #18a7a1;
        --teal-dark: #087c79;
        --amber: #f3a640;
    }

    /* Rapatkan jarak antar-elemen vertikal di area utama */
    [data-testid="stMain"] [data-testid="stVerticalBlock"] {
        gap: 0.65rem;
    html, body, [class*="css"] {
        font-family: "Segoe UI", Inter, -apple-system, BlinkMacSystemFont, sans-serif;
    }
    [data-testid="stAppViewContainer"] { background: var(--canvas); color: var(--ink); }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stMain"] .block-container {
        max-width: 1480px;
        padding: 1.5rem 2.2rem 3rem !important;
    }
    [data-testid="stMain"] [data-testid="stVerticalBlock"] { gap: 0.85rem; }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #102437 0%, #142d41 100%);
        border-right: 1px solid rgba(255,255,255,.07);
    }
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 0.55rem; }
    [data-testid="stSidebar"] .block-container,
    [data-testid="stSidebarUserContent"] { padding: 1.35rem 1.15rem 1.5rem !important; }
    [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3, [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] p, [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: #e7eff4 !important;
    }
    [data-testid="stSidebar"] h3 {
        font-size: .78rem; font-weight: 700; letter-spacing: .11em;
        text-transform: uppercase; color: #83d6d1 !important; margin: .2rem 0;
    }
    [data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.13); }
    [data-testid="stSidebar"] [data-baseweb="select"] > div,
    [data-testid="stSidebar"] [data-testid="stNumberInput"] input {
        background: #1b374c; border-color: #355268; color: #f4f8fa;
    }
    [data-testid="stSidebar"] [data-testid="stNumberInput"] button { color: #dce8ee; }
    [data-testid="stSidebar"] [data-testid="stLinkButton"] a {
        background: var(--teal); border: 0; color: #082c33; font-weight: 700;
        border-radius: 9px; transition: background .18s ease, transform .18s ease;
    }
    [data-testid="stSidebar"] [data-testid="stLinkButton"] a:hover {
        background: #45c3bc; transform: translateY(-1px);
    }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color: #a9bdca !important; }

    /* Rapatkan jarak antar-elemen di sidebar kiri */
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
        gap: 0.45rem;
    .lab-hero {
        position: relative; overflow: hidden; display: flex; align-items: center;
        justify-content: space-between; gap: 2rem; min-height: 182px;
        padding: 2rem 2.2rem; border-radius: 18px; color: #f7fbfd;
        background: radial-gradient(ellipse at 82% 0%, rgba(24,167,161,.28), transparent 38%),
                    linear-gradient(120deg, #102437 0%, #19384d 68%, #174451 100%);
        box-shadow: 0 14px 34px rgba(19,43,61,.13);
    }
    .lab-hero::after {
        content: ""; position: absolute; inset: 0; pointer-events: none; opacity: .14;
        background-image: linear-gradient(rgba(255,255,255,.13) 1px, transparent 1px),
                          linear-gradient(90deg, rgba(255,255,255,.13) 1px, transparent 1px);
        background-size: 34px 34px; mask-image: linear-gradient(90deg, transparent 25%, #000 100%);
    }
    .hero-copy, .hero-status { position: relative; z-index: 1; }
    .hero-eyebrow { color: #75d9d2; font-size: .7rem; font-weight: 800; letter-spacing: .17em; text-transform: uppercase; }
    .hero-title { margin: .45rem 0 .4rem; color: #fff; font-size: clamp(1.7rem, 3vw, 2.45rem); font-weight: 750; letter-spacing: -.04em; line-height: 1.12; }
    .hero-description { margin: 0; color: #c1d1dc; font-size: .95rem; }
    .hero-status {
        flex: 0 0 auto; padding: 1rem 1.15rem; min-width: 185px;
        border: 1px solid rgba(255,255,255,.17); border-radius: 12px;
        background: rgba(6,23,36,.26); backdrop-filter: blur(6px);
    }
    .hero-status-label { color: #a9bfcc; font-size: .68rem; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; }
    .hero-status-value { display: block; margin-top: .35rem; color: #fff; font-size: .96rem; font-weight: 700; }
    .hero-status-value { overflow-wrap: anywhere; }
    .status-dot { display: inline-block; width: 7px; height: 7px; margin: 0 .4rem .05rem 0; border-radius: 50%; background: #49d4a0; box-shadow: 0 0 0 4px rgba(73,212,160,.13); }

    .section-heading { padding: .5rem 0 .15rem; }
    .section-kicker { color: var(--teal-dark); font-size: .68rem; font-weight: 800; letter-spacing: .14em; text-transform: uppercase; }
    .section-title { margin: .18rem 0 0; color: var(--ink); font-size: 1.35rem; font-weight: 750; letter-spacing: -.025em; }
    .chart-title { margin: .2rem 0 .5rem; color: var(--ink); font-size: .94rem; font-weight: 700; letter-spacing: -.01em; }

    [data-testid="stSidebar"] .block-container,
    [data-testid="stSidebarUserContent"] {
        padding-top: 1.25rem !important;
        padding-bottom: 1.25rem !important;
    [data-testid="stMetric"] {
        min-height: 112px; padding: 1rem 1.05rem; border: 1px solid var(--line);
        border-top: 3px solid var(--teal); border-radius: 12px;
        background: var(--surface); box-shadow: 0 4px 14px rgba(24,50,68,.035);
        transition: transform .18s ease, box-shadow .18s ease;
    }
    [data-testid="stMetric"]:hover { transform: translateY(-2px); box-shadow: 0 8px 20px rgba(24,50,68,.08); }
    [data-testid="stMetricLabel"] { color: var(--muted); font-size: .78rem; font-weight: 650; }
    [data-testid="stMetricValue"] { color: var(--ink); font-size: 1.55rem; font-weight: 750; }
    [data-testid="stPlotlyChart"] {
        padding: .45rem .45rem .15rem; border: 1px solid var(--line); border-radius: 12px;
        background: var(--surface); box-shadow: 0 4px 14px rgba(24,50,68,.035);
    }
    [data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: 10px; overflow: hidden; }
    [data-testid="stRadio"] [role="radiogroup"] { gap: .55rem; flex-wrap: wrap; }
    [data-testid="stRadio"] label:has(input:checked) {
        border-radius: 8px; background: #e5f5f3; color: var(--teal-dark);
        box-shadow: inset 0 0 0 1px rgba(8,124,121,.28);
    }

    /* Perkecil margin garis pemisah (st.divider) */
    hr {
        margin-top: 0.6rem !important;
        margin-bottom: 0.6rem !important;
    [data-testid="stBaseButton-secondary"] {
        border-color: #cbd9e1; color: var(--ink); border-radius: 8px; font-weight: 650;
    }
    [data-testid="stBaseButton-secondary"]:hover { border-color: var(--teal); color: var(--teal-dark); }
    [data-testid="stFileUploader"] section { border-color: #b8cbd5; border-radius: 10px; background: #f9fbfc; }
    [data-testid="stCaptionContainer"] { color: var(--muted); }
    hr { margin: .65rem 0 !important; border-color: var(--line); }
    :focus-visible { outline: 2px solid var(--teal) !important; outline-offset: 2px; }

    /* Rapikan jarak judul grafik di atas kanvas Plotly */
    .chart-title {
        font-weight: 600;
        font-size: 0.98rem;
        margin-bottom: 0.2rem;
        color: inherit;
    @media (max-width: 760px) {
        [data-testid="stMain"] .block-container { padding: 1rem 1rem 2rem !important; }
        .lab-hero { align-items: flex-start; flex-direction: column; padding: 1.5rem; gap: 1.1rem; }
        .hero-status { width: 100%; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==============================================================================
# 2. KONFIGURASI GOOGLE SPREADSHEET & DATASET STANDAR PRAKTIKUM
# ==============================================================================
SPREADSHEET_ID = st.secrets.get("SPREADSHEET_ID", "MASUKKAN_ID_GOOGLE_SPREADSHEET_ANDA")
SPREADSHEET_URL = f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit"

DEFAULT_DATASETS = {
    "MF1 Venturi": pd.DataFrame(
        {
            "No": range(1, 9),
            "Kecepatan Pompa (rpm)": [1200, 1400, 1600, 1800, 2000, 2200, 2400, 2600],
            "Debit Orifice (m³/s)": [
                0.000455, 0.000577, 0.000701, 0.000819,
                0.000935, 0.001050, 0.001172, 0.001283,
            ],
            "Beda Tinggi Venturi (m)": [0.045, 0.072, 0.105, 0.142, 0.185, 0.232, 0.285, 0.340],
            "Suhu Air (°C)": [26.5, 26.8, 26.9, 27.1, 27.3, 27.3, 27.5, 27.8],
        }
    ),
    "MF2 Rugi Pipa Material": pd.DataFrame(
        {
            "No": range(1, 13),
            "Jenis Pipa": ["PVC"] * 3 + ["Akrilik"] * 3 + ["Tembaga"] * 3 + ["Galvanis"] * 3,
            "Panjang Pipa (m)": [2.0] * 12,
            "Diameter Dalam (m)": [0.0254] * 3 + [0.0240] * 3 + [0.0220] * 3 + [0.0254] * 3,
            "Debit Aliran (m³/s)": [0.00035, 0.00055, 0.00075] * 4,
            "Tekanan Masuk P1 (bar)": [2.008, 2.098, 2.188] * 4,
            "Tekanan Keluar P2 (bar)": [
                2.003, 2.087, 2.169,
                2.002, 2.084, 2.163,
                1.998, 2.077, 2.151,
                2.001, 2.082, 2.159,
            ],
        }
    ),
    "MF2 Rugi Pipa Katup": pd.DataFrame(
        {
            "No": range(1, 11),
            "Jenis Pipa": ["PVC"] * 5 + ["Galvanis"] * 5,
            "Bukaan Katup (°)": [15, 30, 45, 60, 75] * 2,
            "Debit Aliran (m³/s)": [0.00028, 0.00042, 0.00056, 0.00068, 0.00078] * 2,
            "Tekanan Masuk P1 (bar)": [2.200, 2.125, 2.050, 1.975, 1.900] * 2,
            "Tekanan Keluar P2 (bar)": [
                2.172, 2.100, 2.028, 1.957, 1.883,
                2.171, 2.099, 2.025, 1.952, 1.874,
            ],
        }
    ),
    "MF3 Fan Venturi": pd.DataFrame(
        {
            "No": range(1, 16),
            "Suhu Udara (°C)": [27.2] * 3 + [27.4] * 3 + [27.6] * 3 + [27.8] * 3 + [28.0] * 3,
            "Beda Tekanan Statis ΔP (kPa)": [
                0.0248, 0.0203, 0.0160, 0.0965, 0.0816, 0.0648,
                0.2236, 0.1795, 0.1424, 0.3874, 0.3211, 0.2554,
                0.6183, 0.5145, 0.3936,
            ],
            "Beda Tekanan Venturi ΔP (kPa)": [
                0.0018, 0.0079, 0.0158, 0.0073, 0.0326, 0.0649,
                0.0164, 0.0708, 0.1409, 0.0289, 0.1297, 0.2529,
                0.0447, 0.1966, 0.4029,
            ],
            "Putaran Fan (rpm)": [500] * 3 + [1000] * 3 + [1500] * 3 + [2000] * 3 + [2500] * 3,
            "Tegangan Listrik (V)": [80.0] * 3 + [115.0] * 3 + [150.0] * 3 + [185.0] * 3 + [220.0] * 3,
            "Arus Listrik (A)": [
                0.67, 0.75, 0.83, 1.04, 1.12, 1.20,
                1.55, 1.63, 1.71, 2.17, 2.25, 2.33,
                2.89, 2.97, 3.05,
            ],
            "Celah Keluaran (cm)": [2, 6, 10] * 5,
        }
    ),
    "MF3 Fan Pitot": pd.DataFrame(
        {
            "No": range(1, 20),
            "Suhu Udara (°C)": [27.3] * 6 + [27.6] * 6 + [27.9] * 7,
            "Tekanan Statis Ps4 (kPa)": [0.0163] * 6 + [0.1462] * 6 + [0.4062] * 6 + [0.2925],
            "Beda Tekanan Pitot ΔP (kPa)": [
                0.0073, 0.0073, 0.0066, 0.0058, 0.0046, 0.0029,
                0.0678, 0.0621, 0.0603, 0.0520, 0.0399, 0.0264,
                0.1875, 0.1754, 0.1658, 0.1447, 0.1158, 0.0757,
                0.2513,
            ],
            "Putaran Fan (rpm)": [500] * 6 + [1500] * 6 + [2500] * 7,
            "Tegangan Listrik (V)": [80.8] * 6 + [150.4] * 6 + [220.0] * 7,
            "Arus Listrik (A)": [0.67] * 6 + [1.58] * 6 + [2.98] * 7,
            "Posisi Pitot Y (cm)": [0, 1, 2, 3, 4, 5] * 3 + [0],
            "Kondisi Katup": ["Terbuka"] * 18 + ["No Valve"],
        }
    ),
    "MF4 Saluran Terbuka": pd.DataFrame(
        {
            "No": range(1, 11),
            "Jenis Bendung": ["Persegi"] * 5 + ["Segitiga V"] * 5,
            "Lebar Bendung B (m)": [0.05] * 5 + [0.00] * 5,
            "Setengah Sudut α (°)": [0.0] * 5 + [30.0] * 5,
            "Tinggi Muka Air H (m)": [0.015, 0.022, 0.030, 0.038, 0.046, 0.025, 0.035, 0.045, 0.055, 0.065],
            "Volume Tangki (L)": [15.0] * 5 + [10.0] * 5,
            "Waktu Pengisian (s)": [89.13, 50.33, 32.03, 22.40, 16.86, 125.17, 54.57, 28.92, 17.28, 11.64],
        }
    ),
    "PP1 Konduksi": pd.DataFrame(
        {
            "No": range(1, 17),
            "Waktu (menit)": range(0, 16),
            "Suhu T1 (°C)": [28.3, 36.8, 43.8, 49.3, 54.0, 57.3, 59.8, 62.2, 63.8, 65.3, 66.0, 66.9, 67.5, 67.8, 68.6, 68.9],
            "Suhu T2 (°C)": [27.5, 30.5, 32.9, 35.2, 37.0, 38.4, 39.8, 40.9, 42.0, 42.4, 43.0, 43.5, 43.6, 44.3, 44.6, 45.2],
            "Tegangan Listrik (V)": [84.9, 85.1, 85.0, 84.6, 85.3, 85.2, 85.2, 84.7, 85.4, 84.6, 85.2, 85.7, 84.7, 84.8, 85.0, 84.8],
            "Arus Listrik (A)": [0.412, 0.420, 0.415, 0.422, 0.415, 0.428, 0.416, 0.418, 0.424, 0.414, 0.421, 0.427, 0.412, 0.421, 0.421, 0.424],
        }
    ),
    "PP2 Konveksi HE": pd.DataFrame(
        {
            "No": range(1, 9),
            "Fluida Panas": ["Air"] * 8,
            "Suhu Dinding Dalam (°C)": [66.8, 65.6, 64.6, 63.7, 63.0, 62.5, 62.2, 62.0],
            "Suhu Dinding Anulus (°C)": [34.2, 34.3, 34.4, 34.7, 34.8, 34.9, 35.0, 35.0],
            "Suhu Masuk Panas Th1 (°C)": [78.5, 76.8, 75.2, 73.9, 72.8, 72.0, 71.5, 71.2],
            "Suhu Keluar Panas Th2 (°C)": [64.2, 63.5, 62.9, 62.5, 62.2, 62.0, 61.8, 61.7],
            "Debit Fluida Panas (GPM)": [1.2] * 8,
            "Suhu Masuk Dingin Tc1 (°C)": [26.4, 26.8, 27.3, 27.8, 28.2, 28.5, 28.7, 28.8],
            "Suhu Keluar Dingin Tc2 (°C)": [35.6, 35.4, 35.2, 35.1, 35.0, 34.9, 34.9, 34.8],
            "Debit Fluida Dingin (GPM)": [1.8] * 8,
        }
    ),
    "PP3 Radiasi Intensitas": pd.DataFrame(
        {
            "No": range(1, 19),
            "Titik Lokasi": [
                "Titik 1 (Lapangan Terbuka)", "Titik 2 (Atap Gedung)",
                "Titik 3 (Halaman Parkir)", "Titik 4 (Koridor Semi-Terbuka)",
                "Titik 5 (Bawah Pohon)", "Titik 6 (Teras Lab)",
            ] * 3,
            "Waktu Pengamatan": ["10:00"] * 6 + ["10:05"] * 6 + ["10:10"] * 6,
            "Intensitas Radiasi (W/m²)": [
                850.1, 904.4, 824.2, 412.4, 247.0, 532.8,
                876.1, 939.7, 842.8, 414.5, 266.1, 547.0,
                893.5, 966.0, 853.2, 436.8, 266.5, 549.9,
            ],
            "Suhu Lingkungan (°C)": [
                32.4, 32.6, 32.3, 30.6, 30.0, 31.1,
                32.7, 32.9, 32.5, 30.8, 30.2, 31.3,
                32.9, 33.2, 32.7, 31.0, 30.4, 31.5,
            ],
        }
    ),
    "PP3 Radiasi Benda Hitam": pd.DataFrame(
        {
            "No": range(1, 16),
            "Nama Benda": [
                "Pelat Besi Hitam", "Pelat Aluminium Hitam",
                "Pelat Tembaga Hitam", "Pelat Akrilik Hitam", "Pelat Kayu Hitam",
            ] * 3,
            "Waktu Pengamatan": ["0 menit"] * 5 + ["10 menit"] * 5 + ["20 menit"] * 5,
            "Intensitas Radiasi (W/m²)": [840.0] * 5 + [865.0] * 5 + [890.0] * 5,
            "Suhu Benda (°C)": [
                30.0, 30.0, 30.2, 30.3, 30.3,
                37.5, 38.5, 39.3, 36.0, 35.8,
                41.3, 42.8, 43.5, 39.5, 37.9,
            ],
            "Suhu Lingkungan (°C)": [30.2] * 5 + [30.6] * 5 + [31.0] * 5,
        }
    ),
    "PP3 Radiasi Solar PV": pd.DataFrame(
        {
            "No": range(1, 9),
            "Waktu Pengamatan": ["09:30", "09:45", "10:00", "10:15", "10:30", "10:45", "11:00", "11:15"],
            "Suhu Lingkungan (°C)": [28.5, 29.1, 29.8, 30.4, 31.0, 31.6, 32.1, 32.0],
            "Suhu Panel (°C)": [43.9, 46.1, 48.6, 50.7, 52.8, 54.5, 55.6, 54.6],
            "Iradiasi Surya (W/m²)": [640.0, 710.0, 785.0, 845.0, 910.0, 955.0, 980.0, 940.0],
            "Tegangan Output (V)": [20.13, 19.92, 19.80, 19.66, 19.45, 19.41, 19.35, 19.44],
            "Arus Output (A)": [2.06, 2.23, 2.48, 2.71, 2.92, 3.06, 3.21, 3.02],
        }
    ),
    "Data Pengukuran": pd.DataFrame(
        {
            "No": range(1, 11),
            "Waktu Aktual": [f"2026-12-05 08:00:{i*5:02d}" for i in range(10)],
            "Interval Waktu (detik)": [0] + [5] * 9,
            "Suhu (°C)": [25.10, 25.25, 25.40, 25.35, 25.50, 25.62, 25.70, 25.65, 25.80, 25.92],
            "Tekanan (Pa)": [101325.0, 101340.0, 101310.0, 101355.0, 101380.0, 101395.0, 101410.0, 101400.0, 101425.0, 101450.0],
            "Arus Listrik (A)": [2.01, 2.04, 1.98, 2.05, 2.10, 2.08, 2.12, 2.15, 2.11, 2.18],
            "Tegangan Listrik (V)": [12.05, 12.02, 11.98, 12.10, 12.15, 12.12, 12.08, 12.18, 12.14, 12.20],
            "Daya Listrik (W)": [24.22, 24.52, 23.72, 24.81, 25.52, 25.21, 25.61, 26.19, 25.62, 26.60],
        }
    ),
}

MODULES = {
    "MF1 · Pengukuran Laju Aliran (Venturi & Orifice)": {
        "Kalibrasi Venturimeter dan Orifice": "MF1 Venturi",
    },
    "MF2 · Kerugian Gesekan Pipa": {
        "Rugi Head Gesekan Material Pipa": "MF2 Rugi Pipa Material",
        "Rugi Head Lokal Bukaan Katup": "MF2 Rugi Pipa Katup",
    },
    "MF3 · Karakteristik Fan & Profil Aliran": {
        "Karakteristik Fan (Venturi)": "MF3 Fan Venturi",
        "Profil Kecepatan Aliran (Tabung Pitot)": "MF3 Fan Pitot",
    },
    "MF4 · Aliran Saluran Terbuka": {
        "Kalibrasi Bendung Persegi & Segitiga V": "MF4 Saluran Terbuka",
    },
    "PP1 · Perpindahan Panas Konduksi": {
        "Konduksi Termal Batang Logam": "PP1 Konduksi",
    },
    "PP2 · Perpindahan Panas Konveksi": {
        "Heat Exchanger Pipa Konsentris": "PP2 Konveksi HE",
    },
    "PP3 · Perpindahan Panas Radiasi & Surya": {
        "Pemetaan Intensitas Radiasi Lokasi": "PP3 Radiasi Intensitas",
        "Penyerapan Radiasi Benda Hitam": "PP3 Radiasi Benda Hitam",
        "Karakteristik Daya Panel Surya (PV)": "PP3 Radiasi Solar PV",
    },
    "UMUM · Akuisisi Data Sensor": {
        "Monitoring Sensor Multi-Parameter": "Data Pengukuran",
    },
}

# ==============================================================================
# 3. FUNGSI HELPER (PARSER DESIMAL EXCEL INDONESIA, LOADER & CHART)
# ==============================================================================
def parse_flexible_number(val):
    """Mengonversi teks angka format Excel Indonesia (koma) maupun US (titik) menjadi float."""
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return np.nan
    if isinstance(val, (int, float, np.number)):
        return float(val)

    s = str(val).replace("\xa0", "").strip()
    if s == "" or s in {"-", "None", "nan", "NaN", "NULL", "null"}:
        return np.nan

    # Cek format notasi ilmiah (misal: 4,55E-04 atau 4.55e-4)
    if re.match(r"^[+-]?\d+([.,]\d+)?[eE][+-]?\d+$", s):
        try:
            return float(s.replace(",", "."))
        except ValueError:
            return np.nan

    # Bersihkan karakter selain angka, tanda minus/plus, koma, dan titik
    s_clean = re.sub(r"[^\d.,+-]", "", s)
    if not s_clean or s_clean in {"+", "-", ".", ","}:
        return np.nan

    has_comma = "," in s_clean
    has_dot = "." in s_clean

    if has_comma and has_dot:
        # Pemisah desimal adalah karakter terakhir yang muncul (misal 1.250,75 vs 1,250.75)
        if s_clean.rfind(",") > s_clean.rfind("."):
            s_clean = s_clean.replace(".", "").replace(",", ".")
        else:
            s_clean = s_clean.replace(",", "")
    elif has_comma:
        # Jika hanya ada 1 koma (misal 26,5 atau 0,000455), perlakukan sebagai desimal
        if s_clean.count(",") > 1:
            s_clean = s_clean.replace(",", "")
        else:
            s_clean = s_clean.replace(",", ".")
    elif has_dot:
        # Jika hanya ada >1 titik (misal 1.200.000), perlakukan sebagai pemisah ribuan
        if s_clean.count(".") > 1:
            s_clean = s_clean.replace(".", "")

    try:
        return float(s_clean)
    except ValueError:
        return np.nan


def format_for_editor(df: pd.DataFrame) -> pd.DataFrame:
    """Mengubah kolom angka menjadi teks presisi penuh agar paste koma dari Excel tidak terpotong."""
    editor_df = df.copy()
    for col in editor_df.columns:
        if pd.api.types.is_numeric_dtype(editor_df[col]):
            def _fmt(x):
                if pd.isna(x):
                    return ""
                if float(x).is_integer():
                    return str(int(x))
                return f"{float(x):.10f}".rstrip("0").rstrip(".")

            editor_df[col] = editor_df[col].apply(_fmt)
        else:
            editor_df[col] = editor_df[col].fillna("").astype(str)
    return editor_df


def clean_numeric_columns(df: pd.DataFrame, numeric_cols: list[str] | None = None) -> pd.DataFrame:
    """Membersihkan dan mengonversi kolom angka hasil input/paste/upload menjadi numerik valid."""
    df_clean = df.copy()

    # Hapus baris yang seluruh sel datanya kosong (kecuali kolom No)
    data_cols = [c for c in df_clean.columns if c != "No"]
    if data_cols:
        is_empty_row = df_clean[data_cols].apply(
            lambda col: col.fillna("").astype(str).str.strip().eq("")
        ).all(axis=1)
        df_clean = df_clean.loc[~is_empty_row].reset_index(drop=True)

    target_cols = numeric_cols if numeric_cols is not None else list(df_clean.columns)
    for col in target_cols:
        if col not in df_clean.columns:
            continue
        if numeric_cols is not None:
            parsed = df_clean[col].apply(parse_flexible_number)
            df_clean[col] = parsed.fillna(0.0)
        else:
            if df_clean[col].dtype == object:
                non_empty = df_clean[col].dropna().astype(str).str.strip()
                non_empty = non_empty[non_empty != ""]
                if not non_empty.empty and non_empty.str.match(r"^[+-]?\d[\d.,eE+-]*$").all():
                    df_clean[col] = df_clean[col].apply(parse_flexible_number).fillna(0.0)

    if "No" in df_clean.columns:
        df_clean["No"] = range(1, len(df_clean) + 1)

    return df_clean


@st.cache_data(ttl=60)
def load_gsheet_tab(sheet_id: str, tab_name: str, numeric_cols: list[str]) -> pd.DataFrame:
    url = (
        f"https://docs.google.com/spreadsheets/d/{sheet_id}"
        f"/gviz/tq?tqx=out:csv&sheet={quote(tab_name)}"
    )
    df = pd.read_csv(url, dtype=str)
    return clean_numeric_columns(df, numeric_cols=numeric_cols)


def render_chart(fig: go.Figure, title: str, show_legend: bool = True, height: int = 360):
    """Render judul di luar canvas Plotly agar tidak pernah bertabrakan dengan legenda."""
    st.markdown(f'<div class="chart-title">{title}</div>', unsafe_allow_html=True)
    fig.update_layout(
        title=None,
        height=height,
        template="plotly_white",
        colorway=["#0d9488", "#f0a43a", "#436b8a", "#d26b55", "#7384b5", "#78a46b"],
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#ffffff",
        font=dict(family="Segoe UI, Inter, sans-serif", color="#42586a", size=12),
        showlegend=show_legend,
        margin=dict(t=42 if show_legend else 20, b=40, l=50, r=18),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.03,
            xanchor="center",
            x=0.5,
            bgcolor="rgba(0,0,0,0)",
        ),
        xaxis=dict(showline=False, gridcolor="#e9eff3", zerolinecolor="#d8e2e8", ticks="outside", tickcolor="#c7d4dc"),
        yaxis=dict(showline=False, gridcolor="#e9eff3", zerolinecolor="#d8e2e8", ticks="outside", tickcolor="#c7d4dc"),
        hovermode="x unified",
    )
    st.plotly_chart(fig, use_container_width=True)


# ==============================================================================
# 4. SIDEBAR KIRI (MODUL, TAUTAN SPREADSHEET, KONSTANTA PERANGKAT)
# ==============================================================================
with st.sidebar:
    st.subheader("Modul Pengujian")
    selected_module = st.selectbox("Pilih Modul", list(MODULES.keys()))
    sub_modules = MODULES[selected_module]
    selected_sub = st.selectbox("Pilih Sub-Modul", list(sub_modules.keys()))
    active_tab = sub_modules[selected_sub]

    st.divider()

    st.subheader("Tautan Spreadsheet")
    st.link_button("Buka Google Spreadsheet", SPREADSHEET_URL, use_container_width=True)
    st.caption(f"Tab rujukan modul: **{active_tab}**")

    st.divider()

    st.subheader("Konstanta Perangkat")
    params = {}
    if active_tab == "MF1 Venturi":
        params["d1_mm"] = st.number_input("Diameter Pipa Masuk D1 (mm)", value=26.00, min_value=1.0, step=0.5, format="%.2f")
        params["d2_mm"] = st.number_input("Diameter Leher Venturi D2 (mm)", value=15.00, min_value=1.0, step=0.5, format="%.2f")
        params["g"] = st.number_input("Percepatan Gravitasi g (m/s²)", value=9.81, min_value=1.0, step=0.01, format="%.2f")
    elif active_tab in ("MF2 Rugi Pipa Material", "MF2 Rugi Pipa Katup"):
        params["rho"] = st.number_input("Massa Jenis Air ρ (kg/m³)", value=997.0, min_value=100.0, step=1.0, format="%.1f")
        params["g"] = st.number_input("Percepatan Gravitasi g (m/s²)", value=9.81, min_value=1.0, step=0.01, format="%.2f")
    elif active_tab in ("MF3 Fan Venturi", "MF3 Fan Pitot"):
        params["rho_air"] = st.number_input("Massa Jenis Udara ρ (kg/m³)", value=1.18, min_value=0.5, step=0.01, format="%.2f")
        params["d_duct_mm"] = st.number_input("Diameter Saluran Udara (mm)", value=100.0, min_value=10.0, step=5.0, format="%.1f")
    elif active_tab == "MF4 Saluran Terbuka":
        params["g"] = st.number_input("Percepatan Gravitasi g (m/s²)", value=9.81, min_value=1.0, step=0.01, format="%.2f")
    elif active_tab == "PP1 Konduksi":
        params["dx_mm"] = st.number_input("Jarak Termokopel Δx (mm)", value=30.0, min_value=1.0, step=1.0, format="%.1f")
        params["d_rod_mm"] = st.number_input("Diameter Batang Uji (mm)", value=25.0, min_value=1.0, step=1.0, format="%.1f")
    elif active_tab == "PP2 Konveksi HE":
        params["cp_water"] = st.number_input("Kalor Jenis Air Cp (J/kg·K)", value=4180.0, min_value=1000.0, step=10.0, format="%.1f")
    elif active_tab == "PP3 Radiasi Solar PV":
        params["area_pv"] = st.number_input("Luas Panel Surya (m²)", value=0.35, min_value=0.01, step=0.05, format="%.2f")
    else:
        st.caption("Tidak ada konstanta tambahan untuk modul ini.")

# ============================================================================== 
# 5. AREA UTAMA: BAGIAN 1 - SUMBER DATA PENGUKURAN
# ============================================================================== 
st.header("1. Sumber Data Pengukuran")
st.markdown(
    f"""
    <section class="lab-hero">
      <div class="hero-copy">
        <div class="hero-eyebrow">Engineering · Measurement Studio</div>
        <div class="hero-title">Laboratorium Pengukuran Teknik</div>
        <p class="hero-description">Ruang kerja analisis data praktikum, parameter alat, dan visualisasi hasil.</p>
      </div>
      <div class="hero-status">
        <div class="hero-status-label">Modul aktif</div>
        <span class="hero-status-value"><span class="status-dot"></span>{active_tab}</span>
      </div>
    </section>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="section-heading"><div class="section-kicker">01 · Data acquisition</div>'
    '<div class="section-title">Sumber Data Pengukuran</div></div>',
    unsafe_allow_html=True,
)

source_mode = st.radio(
    "Pilih Sumber Data",
    [
        "Data Standar Praktikum",
        "Google Spreadsheet (Online)",
        "Unggah File CSV / Excel",
        "Edit Tabel Langsung",
    ],
    horizontal=True,
    label_visibility="collapsed",
)

base_df = DEFAULT_DATASETS[active_tab].copy()
numeric_columns = [c for c in base_df.columns if pd.api.types.is_numeric_dtype(base_df[c])]

if source_mode == "Data Standar Praktikum":
    df = base_df
    st.caption(f"Menampilkan dataset standar untuk lembar kerja **{active_tab}** ({len(df)} baris).")

elif source_mode == "Google Spreadsheet (Online)":
    if SPREADSHEET_ID == "MASUKKAN_ID_GOOGLE_SPREADSHEET_ANDA":
        st.warning("ID Google Spreadsheet belum diatur. Menampilkan data standar sebagai cadangan.")
        df = base_df
    else:
        try:
            df = load_gsheet_tab(SPREADSHEET_ID, active_tab, numeric_columns)
            st.caption(f"Berhasil memuat **{len(df)} baris** secara langsung dari tab **{active_tab}**.")
        except Exception as exc:
            st.error(f"Gagal membaca Google Spreadsheet ({exc}). Menggunakan dataset standar.")
            df = base_df

elif source_mode == "Unggah File CSV / Excel":
    uploaded = st.file_uploader("Unggah file pengukuran (.csv atau .xlsx)", type=["csv", "xlsx"])
    if uploaded is not None:
        if uploaded.name.endswith(".csv"):
            raw_up = pd.read_csv(uploaded, dtype=str)
        else:
            raw_up = pd.read_excel(uploaded, dtype=str)
        df = clean_numeric_columns(raw_up, numeric_cols=numeric_columns)
        st.caption(f"Menampilkan data dari file **{uploaded.name}** ({len(df)} baris).")
    else:
        df = base_df
        st.caption(f"Belum ada file diunggah — menampilkan dataset standar **{active_tab}** ({len(df)} baris).")

else:  # Edit Tabel Langsung (Mendukung Paste Langsung dari Excel dengan Koma)
    seed_key = f"editor_seed_{active_tab}"
    ver_key = f"editor_ver_{active_tab}"

    if seed_key not in st.session_state:
        st.session_state[seed_key] = format_for_editor(base_df)
    if ver_key not in st.session_state:
        st.session_state[ver_key] = 0

    btn_col1, btn_col2, info_col = st.columns([1.3, 1.3, 4.4])
    with btn_col1:
        if st.button("Kosongkan Tabel", use_container_width=True, help="Hapus data contoh agar siap paste baru dari Excel"):
            empty_row = {col: ("1" if col == "No" else "") for col in base_df.columns}
            st.session_state[seed_key] = pd.DataFrame([empty_row])
            st.session_state[ver_key] += 1
            st.rerun()
    with btn_col2:
        if st.button("Reset Data Standar", use_container_width=True, help="Kembalikan dataset standar praktikum"):
            st.session_state[seed_key] = format_for_editor(base_df)
            st.session_state[ver_key] += 1
            st.rerun()
    with info_col:
        st.caption("Tip: Klik sel pertama di tabel lalu tekan **Ctrl+V** untuk menempelkan data dari Excel (desimal koma `,` dan titik `.` otomatis terbaca).")

    edited_raw = st.data_editor(
        st.session_state[seed_key],
        key=f"data_editor_{active_tab}_{st.session_state[ver_key]}",
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
    )

    df = clean_numeric_columns(edited_raw, numeric_cols=numeric_columns)
    if df.empty:
        df = base_df.iloc[:1].copy()
        st.warning("Tabel masih kosong. Silakan isi atau tempel data dari Excel.")
    else:
        st.caption(f"Data aktif: **{len(df)} baris** siap dihitung (format desimal koma `,` otomatis dikonversi).")

if source_mode != "Edit Tabel Langsung":
    with st.expander("Lihat Tabel Data Mentah", expanded=False):
        st.dataframe(df, use_container_width=True, hide_index=True)

st.divider()

# ==============================================================================
# 6. AREA UTAMA: BAGIAN 2 - HASIL PERHITUNGAN & GRAFIK
# ==============================================================================
st.header("2. Hasil Perhitungan & Grafik")
st.markdown(
    '<div class="section-heading"><div class="section-kicker">02 · Analysis & visualization</div>'
    '<div class="section-title">Hasil Perhitungan & Grafik</div></div>',
    unsafe_allow_html=True,
)

if active_tab == "MF1 Venturi":
    d1 = params["d1_mm"] / 1000.0
    d2 = params["d2_mm"] / 1000.0
    g = params["g"]
    a2 = (np.pi / 4.0) * (d2 ** 2)
    beta = d2 / d1

    calc = df.copy()
    calc["Q_orifice_Ls"] = calc["Debit Orifice (m³/s)"] * 1000.0
    dh = calc["Beda Tinggi Venturi (m)"].clip(lower=1e-9)
    calc["Q_teoritis_m3s"] = a2 * np.sqrt((2.0 * g * dh) / max(1.0 - beta**4, 1e-6))
    calc["Q_teoritis_Ls"] = calc["Q_teoritis_m3s"] * 1000.0
    calc["Cd"] = calc["Debit Orifice (m³/s)"] / calc["Q_teoritis_m3s"]

    nu = 1.79e-6 / (1.0 + 0.03368 * calc["Suhu Air (°C)"] + 0.000221 * (calc["Suhu Air (°C)"] ** 2))
    v_throat = calc["Debit Orifice (m³/s)"] / a2
    calc["Re"] = (v_throat * d2) / nu

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Debit Maksimum", f"{calc['Q_orifice_Ls'].max():.3f} L/s", border=True)
    m2.metric("Koefisien Debit Cd Rata-rata", f"{calc['Cd'].mean():.4f}", border=True)
    m3.metric("Beda Tinggi Venturi Maks", f"{calc['Beda Tinggi Venturi (m)'].max():.3f} m", border=True)
    m4.metric("Bilangan Reynolds Maks", f"{calc['Re'].max():,.0f}", border=True)

    col_left, col_right = st.columns(2, gap="medium")

    with col_left:
        fig1 = go.Figure()
        fig1.add_trace(
            go.Scatter(
                x=calc["Kecepatan Pompa (rpm)"],
                y=calc["Q_orifice_Ls"],
                mode="lines+markers",
                name="Debit Orifice (L/s)",
                line=dict(color="#1f4e78", width=2.5),
            )
        )
        fig1.add_trace(
            go.Scatter(
                x=calc["Kecepatan Pompa (rpm)"],
                y=calc["Q_teoritis_Ls"],
                mode="lines+markers",
                name="Debit Teoritis Venturi (L/s)",
                line=dict(color="#e67e22", width=2.5, dash="dash"),
            )
        )
        fig1.update_xaxes(title_text="Kecepatan Pompa (rpm)")
        fig1.update_yaxes(title_text="Debit Aliran (L/s)", rangemode="tozero")
        render_chart(fig1, "Debit Aliran terhadap Kecepatan Pompa", show_legend=True)

    with col_right:
        fig2 = go.Figure()
        fig2.add_trace(
            go.Scatter(
                x=calc["Re"],
                y=calc["Cd"],
                mode="lines+markers",
                name="Koefisien Debit Cd",
                line=dict(color="#1d4ed8", width=2.5),
            )
        )
        fig2.update_xaxes(title_text="Bilangan Reynolds (Re)")
        fig2.update_yaxes(title_text="Koefisien Debit Cd")
        render_chart(fig2, "Koefisien Debit Cd terhadap Bilangan Reynolds", show_legend=False)

elif active_tab == "MF2 Rugi Pipa Material":
    rho, g = params["rho"], params["g"]
    calc = df.copy()
    calc["Head Loss (m)"] = ((calc["Tekanan Masuk P1 (bar)"] - calc["Tekanan Keluar P2 (bar)"]) * 1e5) / (rho * g)
    area = (np.pi / 4.0) * (calc["Diameter Dalam (m)"].clip(lower=1e-6) ** 2)
    vel = (calc["Debit Aliran (m³/s)"] / area).clip(lower=1e-6)
    calc["Faktor Gesekan f"] = (2 * g * calc["Diameter Dalam (m)"] * calc["Head Loss (m)"]) / (
        calc["Panjang Pipa (m)"].clip(lower=1e-6) * (vel ** 2)
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Head Loss Maksimum", f"{calc['Head Loss (m)'].max():.3f} m", border=True)
    m2.metric("Head Loss Rata-rata", f"{calc['Head Loss (m)'].mean():.3f} m", border=True)
    m3.metric("Faktor Gesekan f Rata-rata", f"{calc['Faktor Gesekan f'].mean():.4f}", border=True)
    m4.metric("Jumlah Variasi Pipa", f"{calc['Jenis Pipa'].nunique()} Material", border=True)

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        fig1 = go.Figure()
        for mat, grp in calc.groupby("Jenis Pipa"):
            fig1.add_trace(go.Scatter(x=grp["Debit Aliran (m³/s)"] * 1000, y=grp["Head Loss (m)"], mode="lines+markers", name=mat))
        fig1.update_xaxes(title_text="Debit Aliran (L/s)")
        fig1.update_yaxes(title_text="Head Loss (m)")
        render_chart(fig1, "Head Loss terhadap Debit Aliran per Material", show_legend=True)

    with c2:
        fig2 = go.Figure()
        for mat, grp in calc.groupby("Jenis Pipa"):
            fig2.add_trace(go.Scatter(x=grp["Debit Aliran (m³/s)"] * 1000, y=grp["Faktor Gesekan f"], mode="lines+markers", name=mat))
        fig2.update_xaxes(title_text="Debit Aliran (L/s)")
        fig2.update_yaxes(title_text="Faktor Gesekan Darcy (f)")
        render_chart(fig2, "Faktor Gesekan (f) terhadap Debit Aliran", show_legend=True)

elif active_tab == "MF2 Rugi Pipa Katup":
    rho, g = params["rho"], params["g"]
    calc = df.copy()
    calc["Head Loss Katup (m)"] = ((calc["Tekanan Masuk P1 (bar)"] - calc["Tekanan Keluar P2 (bar)"]) * 1e5) / (rho * g)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Head Loss Katup Maks", f"{calc['Head Loss Katup (m)'].max():.3f} m", border=True)
    m2.metric("Head Loss Katup Min", f"{calc['Head Loss Katup (m)'].min():.3f} m", border=True)
    m3.metric("Debit Maksimum", f"{calc['Debit Aliran (m³/s)'].max()*1000:.2f} L/s", border=True)
    m4.metric("Rentang Bukaan", f"{calc['Bukaan Katup (°)'].min():.0f}° – {calc['Bukaan Katup (°)'].max():.0f}°", border=True)

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        fig1 = go.Figure()
        for mat, grp in calc.groupby("Jenis Pipa"):
            fig1.add_trace(go.Scatter(x=grp["Bukaan Katup (°)"], y=grp["Head Loss Katup (m)"], mode="lines+markers", name=mat))
        fig1.update_xaxes(title_text="Bukaan Katup (°)")
        fig1.update_yaxes(title_text="Head Loss (m)")
        render_chart(fig1, "Head Loss terhadap Sudut Bukaan Katup", show_legend=True)

    with c2:
        fig2 = go.Figure()
        for mat, grp in calc.groupby("Jenis Pipa"):
            fig2.add_trace(go.Scatter(x=grp["Bukaan Katup (°)"], y=grp["Debit Aliran (m³/s)"] * 1000, mode="lines+markers", name=mat))
        fig2.update_xaxes(title_text="Bukaan Katup (°)")
        fig2.update_yaxes(title_text="Debit Aliran (L/s)")
        render_chart(fig2, "Debit Aliran terhadap Bukaan Katup", show_legend=True)

elif active_tab == "MF3 Fan Venturi":
    calc = df.copy()
    calc["Daya Listrik (W)"] = calc["Tegangan Listrik (V)"] * calc["Arus Listrik (A)"]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Tekanan Statis Maks", f"{calc['Beda Tekanan Statis ΔP (kPa)'].max():.4f} kPa", border=True)
    m2.metric("Tekanan Venturi Maks", f"{calc['Beda Tekanan Venturi ΔP (kPa)'].max():.4f} kPa", border=True)
    m3.metric("Daya Motor Maks", f"{calc['Daya Listrik (W)'].max():.1f} W", border=True)
    m4.metric("Putaran Maksimum", f"{calc['Putaran Fan (rpm)'].max():,.0f} rpm", border=True)

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        fig1 = go.Figure()
        for celah, grp in calc.groupby("Celah Keluaran (cm)"):
            fig1.add_trace(go.Scatter(x=grp["Putaran Fan (rpm)"], y=grp["Beda Tekanan Statis ΔP (kPa)"], mode="lines+markers", name=f"Celah {celah:g} cm"))
        fig1.update_xaxes(title_text="Putaran Fan (rpm)")
        fig1.update_yaxes(title_text="Beda Tekanan Statis ΔP (kPa)")
        render_chart(fig1, "Tekanan Statis Fan terhadap Putaran", show_legend=True)

    with c2:
        fig2 = go.Figure()
        for celah, grp in calc.groupby("Celah Keluaran (cm)"):
            fig2.add_trace(go.Scatter(x=grp["Putaran Fan (rpm)"], y=grp["Daya Listrik (W)"], mode="lines+markers", name=f"Celah {celah:g} cm"))
        fig2.update_xaxes(title_text="Putaran Fan (rpm)")
        fig2.update_yaxes(title_text="Daya Input Fan (W)")
        render_chart(fig2, "Konsumsi Daya Fan terhadap Putaran", show_legend=True)

elif active_tab == "MF3 Fan Pitot":
    rho_air = params["rho_air"]
    calc = df.copy()
    calc["Kecepatan Udara (m/s)"] = np.sqrt((2.0 * calc["Beda Tekanan Pitot ΔP (kPa)"].clip(lower=0.0) * 1000.0) / rho_air)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Kecepatan Udara Maks", f"{calc['Kecepatan Udara (m/s)'].max():.2f} m/s", border=True)
    m2.metric("ΔP Pitot Maksimum", f"{calc['Beda Tekanan Pitot ΔP (kPa)'].max():.4f} kPa", border=True)
    m3.metric("Tekanan Statis Maks", f"{calc['Tekanan Statis Ps4 (kPa)'].max():.4f} kPa", border=True)
    m4.metric("Suhu Udara Rata-rata", f"{calc['Suhu Udara (°C)'].mean():.1f} °C", border=True)

    c1, c2 = st.columns(2, gap="medium")
    open_df = calc[calc["Kondisi Katup"].astype(str).str.lower() == "terbuka"]
    plot_df = open_df if not open_df.empty else calc

    with c1:
        fig1 = go.Figure()
        for rpm, grp in plot_df.groupby("Putaran Fan (rpm)"):
            fig1.add_trace(go.Scatter(x=grp["Posisi Pitot Y (cm)"], y=grp["Kecepatan Udara (m/s)"], mode="lines+markers", name=f"{rpm:g} rpm"))
        fig1.update_xaxes(title_text="Posisi Pitot Y (cm)")
        fig1.update_yaxes(title_text="Kecepatan Udara (m/s)")
        render_chart(fig1, "Profil Kecepatan Udara Melintang Saluran", show_legend=True)

    with c2:
        fig2 = go.Figure()
        for rpm, grp in plot_df.groupby("Putaran Fan (rpm)"):
            fig2.add_trace(go.Scatter(x=grp["Posisi Pitot Y (cm)"], y=grp["Beda Tekanan Pitot ΔP (kPa)"], mode="lines+markers", name=f"{rpm:g} rpm"))
        fig2.update_xaxes(title_text="Posisi Pitot Y (cm)")
        fig2.update_yaxes(title_text="Beda Tekanan Pitot ΔP (kPa)")
        render_chart(fig2, "Distribusi Tekanan Dinamis Pitot", show_legend=True)

elif active_tab == "MF4 Saluran Terbuka":
    g = params["g"]
    calc = df.copy()
    calc["Q Aktual (L/s)"] = calc["Volume Tangki (L)"] / calc["Waktu Pengisian (s)"].clip(lower=1e-6)
    q_m3s = calc["Q Aktual (L/s)"] / 1000.0
    h = calc["Tinggi Muka Air H (m)"].clip(lower=0.0)

    q_th = np.where(
        calc["Jenis Bendung"].astype(str).str.contains("Persegi", case=False, na=False),
        (2.0 / 3.0) * calc["Lebar Bendung B (m)"] * np.sqrt(2.0 * g) * (h ** 1.5),
        (8.0 / 15.0) * np.tan(np.radians(calc["Setengah Sudut α (°)"])) * np.sqrt(2.0 * g) * (h ** 2.5),
    )
    calc["Cd Bendung"] = q_m3s / np.maximum(q_th, 1e-9)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Debit Aktual Maks", f"{calc['Q Aktual (L/s)'].max():.3f} L/s", border=True)
    m2.metric("Cd Bendung Rata-rata", f"{calc['Cd Bendung'].mean():.3f}", border=True)
    m3.metric("Tinggi Muka Air Maks", f"{h.max()*1000:.1f} mm", border=True)
    m4.metric("Waktu Pengisian Tercepat", f"{calc['Waktu Pengisian (s)'].min():.2f} s", border=True)

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        fig1 = go.Figure()
        for jenis, grp in calc.groupby("Jenis Bendung"):
            fig1.add_trace(go.Scatter(x=grp["Tinggi Muka Air H (m)"] * 1000, y=grp["Q Aktual (L/s)"], mode="lines+markers", name=jenis))
        fig1.update_xaxes(title_text="Tinggi Muka Air H (mm)")
        fig1.update_yaxes(title_text="Debit Aktual (L/s)")
        render_chart(fig1, "Debit Aliran terhadap Tinggi Muka Air (H)", show_legend=True)

    with c2:
        fig2 = go.Figure()
        for jenis, grp in calc.groupby("Jenis Bendung"):
            fig2.add_trace(go.Scatter(x=grp["Tinggi Muka Air H (m)"] * 1000, y=grp["Cd Bendung"], mode="lines+markers", name=jenis))
        fig2.update_xaxes(title_text="Tinggi Muka Air H (mm)")
        fig2.update_yaxes(title_text="Koefisien Debit Cd")
        render_chart(fig2, "Koefisien Debit Bendung terhadap H", show_legend=True)

elif active_tab == "PP1 Konduksi":
    dx = params["dx_mm"] / 1000.0
    area = (np.pi / 4.0) * ((params["d_rod_mm"] / 1000.0) ** 2)
    calc = df.copy()
    calc["Daya Heater (W)"] = calc["Tegangan Listrik (V)"] * calc["Arus Listrik (A)"]
    calc["Delta T (°C)"] = (calc["Suhu T1 (°C)"] - calc["Suhu T2 (°C)"]).clip(lower=0.1)
    calc["Konduktivitas k (W/m·K)"] = (calc["Daya Heater (W)"] * dx) / (area * calc["Delta T (°C)"])

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Suhu T1 Maksimum", f"{calc['Suhu T1 (°C)'].max():.1f} °C", border=True)
    m2.metric("Selisih Suhu ΔT Maks", f"{calc['Delta T (°C)'].max():.1f} °C", border=True)
    m3.metric("Daya Heater Rata-rata", f"{calc['Daya Heater (W)'].mean():.2f} W", border=True)
    m4.metric("Konduktivitas Akhir (k)", f"{calc['Konduktivitas k (W/m·K)'].iloc[-1]:.2f} W/m·K", border=True)

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        fig1 = go.Figure()
        fig1.add_trace(go.Scatter(x=calc["Waktu (menit)"], y=calc["Suhu T1 (°C)"], mode="lines+markers", name="Suhu T1 (°C)"))
        fig1.add_trace(go.Scatter(x=calc["Waktu (menit)"], y=calc["Suhu T2 (°C)"], mode="lines+markers", name="Suhu T2 (°C)"))
        fig1.update_xaxes(title_text="Waktu (menit)")
        fig1.update_yaxes(title_text="Suhu (°C)")
        render_chart(fig1, "Profil Kenaikan Suhu Konduksi T1 & T2", show_legend=True)

    with c2:
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(x=calc["Waktu (menit)"], y=calc["Konduktivitas k (W/m·K)"], mode="lines+markers", name="Konduktivitas k"))
        fig2.update_xaxes(title_text="Waktu (menit)")
        fig2.update_yaxes(title_text="Konduktivitas Termal k (W/m·K)")
        render_chart(fig2, "Konduktivitas Termal Tampak terhadap Waktu", show_legend=False)

elif active_tab == "PP2 Konveksi HE":
    cp = params["cp_water"]
    calc = df.copy()
    m_hot = calc["Debit Fluida Panas (GPM)"] * 0.06309
    m_cold = calc["Debit Fluida Dingin (GPM)"] * 0.06309
    calc["Q Panas (W)"] = m_hot * cp * (calc["Suhu Masuk Panas Th1 (°C)"] - calc["Suhu Keluar Panas Th2 (°C)"])
    calc["Q Dingin (W)"] = m_cold * cp * (calc["Suhu Keluar Dingin Tc2 (°C)"] - calc["Suhu Masuk Dingin Tc1 (°C)"])
    calc["Efektivitas (%)"] = (calc["Q Dingin (W)"] / calc["Q Panas (W)"].clip(lower=1.0)) * 100.0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Laju Kalor Panas Rata-rata", f"{calc['Q Panas (W)'].mean():.1f} W", border=True)
    m2.metric("Laju Kalor Dingin Rata-rata", f"{calc['Q Dingin (W)'].mean():.1f} W", border=True)
    m3.metric("Efektivitas Termal", f"{calc['Efektivitas (%)'].mean():.1f} %", border=True)
    m4.metric("Beda Suhu Masuk Maks", f"{(calc['Suhu Masuk Panas Th1 (°C)'] - calc['Suhu Masuk Dingin Tc1 (°C)']).max():.1f} °C", border=True)

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        fig1 = go.Figure()
        fig1.add_trace(go.Scatter(x=calc["No"], y=calc["Suhu Masuk Panas Th1 (°C)"], mode="lines+markers", name="Th1 Masuk"))
        fig1.add_trace(go.Scatter(x=calc["No"], y=calc["Suhu Keluar Panas Th2 (°C)"], mode="lines+markers", name="Th2 Keluar"))
        fig1.add_trace(go.Scatter(x=calc["No"], y=calc["Suhu Keluar Dingin Tc2 (°C)"], mode="lines+markers", name="Tc2 Keluar"))
        fig1.add_trace(go.Scatter(x=calc["No"], y=calc["Suhu Masuk Dingin Tc1 (°C)"], mode="lines+markers", name="Tc1 Masuk"))
        fig1.update_xaxes(title_text="Pengamatan ke-")
        fig1.update_yaxes(title_text="Suhu (°C)")
        render_chart(fig1, "Distribusi Suhu Fluida Panas & Dingin", show_legend=True)

    with c2:
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(x=calc["No"], y=calc["Q Panas (W)"], mode="lines+markers", name="Q Lepas (Panas)"))
        fig2.add_trace(go.Scatter(x=calc["No"], y=calc["Q Dingin (W)"], mode="lines+markers", name="Q Serap (Dingin)"))
        fig2.update_xaxes(title_text="Pengamatan ke-")
        fig2.update_yaxes(title_text="Laju Perpindahan Kalor (W)")
        render_chart(fig2, "Perbandingan Laju Kalor Panas vs Dingin", show_legend=True)

elif active_tab == "PP3 Radiasi Intensitas":
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Intensitas Radiasi Maks", f"{df['Intensitas Radiasi (W/m²)'].max():.1f} W/m²", border=True)
    m2.metric("Intensitas Radiasi Min", f"{df['Intensitas Radiasi (W/m²)'].min():.1f} W/m²", border=True)
    m3.metric("Suhu Lingkungan Maks", f"{df['Suhu Lingkungan (°C)'].max():.1f} °C", border=True)
    m4.metric("Jumlah Titik Lokasi", f"{df['Titik Lokasi'].nunique()} Titik", border=True)

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        fig1 = go.Figure()
        for lokasi, grp in df.groupby("Titik Lokasi"):
            fig1.add_trace(go.Scatter(x=grp["Waktu Pengamatan"], y=grp["Intensitas Radiasi (W/m²)"], mode="lines+markers", name=lokasi))
        fig1.update_xaxes(title_text="Waktu Pengamatan")
        fig1.update_yaxes(title_text="Intensitas Radiasi (W/m²)")
        render_chart(fig1, "Intensitas Radiasi Surya per Titik Lokasi", show_legend=True)

    with c2:
        fig2 = go.Figure()
        for lokasi, grp in df.groupby("Titik Lokasi"):
            fig2.add_trace(go.Scatter(x=grp["Waktu Pengamatan"], y=grp["Suhu Lingkungan (°C)"], mode="lines+markers", name=lokasi))
        fig2.update_xaxes(title_text="Waktu Pengamatan")
        fig2.update_yaxes(title_text="Suhu Lingkungan (°C)")
        render_chart(fig2, "Perubahan Suhu Lingkungan per Lokasi", show_legend=True)

elif active_tab == "PP3 Radiasi Benda Hitam":
    calc = df.copy()
    calc["Kenaikan Suhu (°C)"] = calc["Suhu Benda (°C)"] - calc["Suhu Lingkungan (°C)"]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Suhu Benda Tertinggi", f"{calc['Suhu Benda (°C)'].max():.1f} °C", border=True)
    m2.metric("Kenaikan Suhu Maks", f"{calc['Kenaikan Suhu (°C)'].max():.1f} °C", border=True)
    m3.metric("Radiasi Rata-rata", f"{calc['Intensitas Radiasi (W/m²)'].mean():.1f} W/m²", border=True)
    m4.metric("Jumlah Spesimen", f"{calc['Nama Benda'].nunique()} Pelat", border=True)

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        fig1 = go.Figure()
        for benda, grp in calc.groupby("Nama Benda"):
            fig1.add_trace(go.Scatter(x=grp["Waktu Pengamatan"], y=grp["Suhu Benda (°C)"], mode="lines+markers", name=benda))
        fig1.update_xaxes(title_text="Waktu Pengamatan")
        fig1.update_yaxes(title_text="Suhu Permukaan Benda (°C)")
        render_chart(fig1, "Kenaikan Suhu Spesimen Benda Hitam", show_legend=True)

    with c2:
        fig2 = go.Figure()
        for benda, grp in calc.groupby("Nama Benda"):
            fig2.add_trace(go.Scatter(x=grp["Waktu Pengamatan"], y=grp["Kenaikan Suhu (°C)"], mode="lines+markers", name=benda))
        fig2.update_xaxes(title_text="Waktu Pengamatan")
        fig2.update_yaxes(title_text="Selisih Suhu ΔT (°C)")
        render_chart(fig2, "Gradien Suhu Benda terhadap Lingkungan", show_legend=True)

elif active_tab == "PP3 Radiasi Solar PV":
    area_pv = params["area_pv"]
    calc = df.copy()
    calc["Daya Output (W)"] = calc["Tegangan Output (V)"] * calc["Arus Output (A)"]
    calc["Efisiensi PV (%)"] = (calc["Daya Output (W)"] / (calc["Iradiasi Surya (W/m²)"].clip(lower=1e-6) * area_pv)) * 100.0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Daya Output Maks", f"{calc['Daya Output (W)'].max():.2f} W", border=True)
    m2.metric("Efisiensi PV Rata-rata", f"{calc['Efisiensi PV (%)'].mean():.2f} %", border=True)
    m3.metric("Iradiasi Surya Maks", f"{calc['Iradiasi Surya (W/m²)'].max():.1f} W/m²", border=True)
    m4.metric("Suhu Panel Maks", f"{calc['Suhu Panel (°C)'].max():.1f} °C", border=True)

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        fig1 = go.Figure()
        fig1.add_trace(go.Scatter(x=calc["Waktu Pengamatan"], y=calc["Daya Output (W)"], mode="lines+markers", name="Daya Output (W)"))
        fig1.update_xaxes(title_text="Waktu Pengamatan")
        fig1.update_yaxes(title_text="Daya Listrik Output (W)")
        render_chart(fig1, "Daya Listrik Panel Surya terhadap Waktu", show_legend=False)

    with c2:
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(x=calc["Iradiasi Surya (W/m²)"], y=calc["Efisiensi PV (%)"], mode="lines+markers", name="Efisiensi PV (%)"))
        fig2.update_xaxes(title_text="Iradiasi Surya (W/m²)")
        fig2.update_yaxes(title_text="Efisiensi Konversi (%)")
        render_chart(fig2, "Efisiensi Panel Surya terhadap Iradiasi", show_legend=False)

else:  # Data Pengukuran Umum
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Suhu Rata-rata", f"{df['Suhu (°C)'].mean():.2f} °C", border=True)
    m2.metric("Tekanan Rata-rata", f"{df['Tekanan (Pa)'].mean():,.1f} Pa", border=True)
    m3.metric("Tegangan Rata-rata", f"{df['Tegangan Listrik (V)'].mean():.2f} V", border=True)
    m4.metric("Daya Maksimum", f"{df['Daya Listrik (W)'].max():.2f} W", border=True)

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        fig1 = go.Figure()
        fig1.add_trace(go.Scatter(x=df["Waktu Aktual"], y=df["Suhu (°C)"], mode="lines+markers", name="Suhu (°C)"))
        fig1.update_xaxes(title_text="Waktu Aktual")
        fig1.update_yaxes(title_text="Suhu (°C)")
        render_chart(fig1, "Tren Pembacaan Suhu Sensor", show_legend=False)

    with c2:
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(x=df["Waktu Aktual"], y=df["Daya Listrik (W)"], mode="lines+markers", name="Daya (W)"))
        fig2.update_xaxes(title_text="Waktu Aktual")
        fig2.update_yaxes(title_text="Daya Listrik (W)")
        render_chart(fig2, "Tren Daya Listrik Terukur", show_legend=False)