import io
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
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==============================================================================
# GAYA ANTARMUKA BERSIH (INSTRUMENTATION & LAB WORKBENCH)
# ==============================================================================
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.6rem;
            padding-bottom: 2.2rem;
            max-width: 1360px;
        }
        .lab-header {
            background: #ffffff;
            border: 1px solid #d8e0e8;
            border-left: 5px solid #30628c;
            border-radius: 6px;
            padding: 18px 22px;
            margin-bottom: 1.1rem;
        }
        .lab-title {
            font-size: 1.55rem;
            font-weight: 700;
            color: #162231;
            margin: 0;
            letter-spacing: -0.01em;
        }
        .lab-subtitle {
            font-size: 0.92rem;
            color: #4a5968;
            margin: 4px 0 0 0;
        }
        .lab-authors {
            font-size: 0.82rem;
            color: #30628c;
            font-weight: 600;
            margin: 8px 0 0 0;
        }
        div[data-testid="stMetric"] {
            background: #f8fafc;
            border: 1px solid #dce3ec;
            border-radius: 6px;
            padding: 12px 14px;
        }
        div[data-testid="stMetricValue"] {
            font-variant-numeric: tabular-nums;
            font-size: 1.35rem;
            color: #162231;
        }
        div[data-testid="stMetricLabel"] {
            font-size: 0.82rem;
            color: #4a5968;
        }
        .sensor-card {
            border: 1px solid #d8e0e8;
            border-radius: 6px;
            padding: 14px;
            min-height: 118px;
            background: #f8fafc;
            color: #162231;
            margin-bottom: 8px;
        }
        .sensor-card.active {
            border: 1.5px solid #30628c;
            background: #f0f6fc;
        }
        .sensor-card-tag {
            display: inline-block;
            font-size: 0.72rem;
            font-weight: 600;
            color: #30628c;
            background: #e1ecf7;
            padding: 2px 7px;
            border-radius: 4px;
            margin-bottom: 6px;
        }
        .sensor-card-title {
            font-weight: 700;
            font-size: 0.98rem;
            margin-bottom: 4px;
        }
        .sensor-card-desc {
            font-size: 0.8rem;
            color: #526171;
            line-height: 1.35;
        }
        .lab-footer {
            text-align: center;
            padding: 12px 0 4px 0;
            color: #5b6a79;
            font-size: 0.84rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

DEFAULT_GSHEET_URL = (
    "https://docs.google.com/spreadsheets/d/1WtZzNoRbFieGRijHyLtDKBjFnxPu56XXmb1_nt034dA/edit?usp=sharing"
)

ALL_GSHEET_TABS = [
    "Data Pengukuran",
    "Konversi Satuan",
    "MF1 Venturi",
    "MF2 Rugi Pipa Material",
    "MF2 Rugi Pipa Katup",
    "MF3 Fan Venturi",
    "MF3 Fan Pitot",
    "MF4 Saluran Terbuka",
    "PP1 Konduksi",
    "PP2 Konveksi HE",
    "PP3 Radiasi Intensitas",
    "PP3 Radiasi Benda Hitam",
    "PP3 Radiasi Solar PV",
]

# Pemetaan kompatibilitas apabila pengguna mengunggah file CSV/Excel versi lama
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


# ==============================================================================
# 1. PARSER GOOGLE SPREADSHEET & PEMBERSIH FORMAT ANGKA LOKAL
# ==============================================================================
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
    """Mendeteksi apakah kolom string menggunakan koma desimal dan titik ribuan."""
    comma_decimal_count = 0
    dot_decimal_count = 0
    for col in df.columns:
        if df[col].dtype == object:
            for val in df[col].dropna().astype(str):
                s = val.strip().replace(" ", "").replace(" ", "")
                if re.match(r"^[+-]?\d{1,3}(\.\d{3})*,\d+$", s) or re.match(r"^[+-]?\d+,\d+$", s):
                    comma_decimal_count += 1
                elif re.match(r"^[+-]?\d+\.\d+$", s) and not re.match(r"^[+-]?[1-9]\d{0,2}(\.\d{3})+$", s):
                    dot_decimal_count += 1
    return comma_decimal_count > 0 and comma_decimal_count >= dot_decimal_count


def parse_locale_number(val, is_id_locale: bool = False) -> float:
    """Mengonversi teks angka berformat Indonesia ('1.200', '77,18') maupun internasional ke float."""
    if pd.isna(val):
        return np.nan
    if isinstance(val, (int, float, np.number)):
        return float(val)

    s = str(val).strip().replace(" ", "").replace(" ", "")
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
        if s.count(",") > 1:
            s = s.replace(",", "")
        else:
            s = s.replace(",", ".")
    elif has_dot and not has_comma:
        if is_id_locale:
            if re.match(r"^[+-]?\d{1,3}(\.\d{3})+$", s):
                s = s.replace(".", "")
        else:
            if re.match(r"^[+-]?[1-9]\d{0,2}(\.\d{3})+$", s):
                s = s.replace(".", "")

    try:
        return float(s)
    except ValueError:
        return np.nan


def sanitize_dataframe(df: pd.DataFrame, text_cols=None) -> pd.DataFrame:
    """Membersihkan header, menormalkan alias lama bila ada, dan mengonversi angka sesuai locale."""
    if df is None or df.empty:
        return pd.DataFrame()

    out = df.copy()
    out.columns = [LEGACY_COLUMN_ALIASES.get(str(c).strip(), str(c).strip()) for c in out.columns]
    out = out.loc[:, ~out.columns.str.match(r"^Unnamed:\s*\d+$", case=False)]
    out = out.dropna(how="all").reset_index(drop=True)

    text_cols = set(text_cols or [])
    is_id = detect_indonesian_locale(out)

    for col in out.columns:
        if col in text_cols:
            cleaned_text = out[col].fillna("").astype(str).str.strip()
            cleaned_text = cleaned_text.str.replace("_", " ", regex=False)
            out[col] = cleaned_text
            continue

        if pd.api.types.is_numeric_dtype(out[col]):
            out[col] = pd.to_numeric(out[col], errors="coerce")
            continue

        parsed = out[col].apply(lambda v: parse_locale_number(v, is_id_locale=is_id))
        non_null_orig = out[col].dropna().astype(str).str.strip()
        non_null_orig = non_null_orig[non_null_orig != ""]

        if len(non_null_orig) > 0 and parsed.notna().sum() >= 0.7 * len(non_null_orig):
            out[col] = parsed
        else:
            out[col] = out[col].fillna("").astype(str).str.strip().str.replace("_", " ", regex=False)

    if "No" in out.columns and pd.api.types.is_numeric_dtype(out["No"]):
        out = out[out["No"].notna()].reset_index(drop=True)

    return out


def load_google_sheet(url: str, sheet_name: str, text_cols=None) -> pd.DataFrame:
    """Mengambil data tab Google Spreadsheet publik melalui endpoint CSV."""
    sheet_id = extract_gsheet_id(url)
    if not sheet_id:
        raise ValueError("Tautan atau ID Google Spreadsheet tidak valid.")

    clean_sheet = str(sheet_name).strip()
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

    return sanitize_dataframe(df_raw, text_cols=text_cols)


def validate_required_columns(df: pd.DataFrame, required_cols: list, expected_sheet: str):
    if df is None or df.empty:
        return False, "Belum ada data yang dimuat pada lembar kerja ini."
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
    """Interpolasi densitas (kg/m³) dan viskositas kinematik (m²/s) air pada 20–40 °C."""
    t_grid = np.array([20.0, 25.0, 30.0, 35.0, 40.0])
    rho_grid = np.array([998.2, 997.0, 995.6, 994.0, 992.2])
    nu_grid = np.array([1.004e-6, 0.893e-6, 0.801e-6, 0.724e-6, 0.658e-6])
    t_val = 27.0 if pd.isna(temp_c) else float(temp_c)
    return float(np.interp(t_val, t_grid, rho_grid)), float(np.interp(t_val, t_grid, nu_grid))


def air_density(temp_c: float, p_atm: float = 101325.0) -> float:
    """Densitas udara (kg/m³) berdasarkan persamaan gas ideal."""
    t_val = 27.5 if pd.isna(temp_c) else float(temp_c)
    return p_atm / (287.05 * (t_val + 273.15))


def style_plotly(fig: go.Figure, height: int = 390) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=16, r=16, t=48, b=16),
        font=dict(size=12, color="#162231"),
        title=dict(font=dict(size=14, color="#162231")),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
    )
    fig.update_xaxes(showgrid=True, gridcolor="#eef2f6", zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor="#eef2f6", zeroline=False)
    return fig


# ==============================================================================
# 2. DATASET STANDAR PRAKTIKUM (SELARAS DENGAN 13 TAB SPREADSHEET TERBARU)
# ==============================================================================
def get_builtin_data(tab_name: str) -> pd.DataFrame:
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
    if tab_name == "MF1 Venturi":
        return pd.DataFrame({
            "No": [1, 2, 3, 4, 5, 6, 7, 8],
            "Kecepatan Pompa (rpm)": [1200, 1400, 1600, 1800, 2000, 2200, 2400, 2600],
            "Debit Orifice (m³/s)": [0.000455, 0.000577, 0.000701, 0.000819, 0.000935, 0.001050, 0.001172, 0.001283],
            "Beda Tinggi Venturi (m)": [0.045, 0.072, 0.105, 0.142, 0.185, 0.232, 0.285, 0.340],
            "Suhu Air (°C)": [26.5, 26.8, 26.9, 27.1, 27.3, 27.3, 27.5, 27.8],
        })
    if tab_name == "MF2 Rugi Pipa Material":
        return pd.DataFrame({
            "No": list(range(1, 13)),
            "Jenis Pipa": ["PVC"] * 3 + ["Akrilik"] * 3 + ["Tembaga"] * 3 + ["Galvanis"] * 3,
            "Panjang Pipa (m)": [2.0] * 12,
            "Diameter Dalam (m)": [0.0254] * 3 + [0.0240] * 3 + [0.0220] * 3 + [0.0254] * 3,
            "Debit Aliran (m³/s)": [0.00035, 0.00055, 0.00075] * 4,
            "Tekanan Masuk P1 (bar)": [2.008, 2.098, 2.188] * 4,
            "Tekanan Keluar P2 (bar)": [2.003, 2.087, 2.169, 2.002, 2.084, 2.163, 1.998, 2.077, 2.151, 2.001, 2.082, 2.159],
        })
    if tab_name == "MF2 Rugi Pipa Katup":
        return pd.DataFrame({
            "No": list(range(1, 11)),
            "Jenis Pipa": ["PVC"] * 5 + ["Galvanis"] * 5,
            "Bukaan Katup (°)": [15, 30, 45, 60, 75] * 2,
            "Debit Aliran (m³/s)": [0.00028, 0.00042, 0.00056, 0.00068, 0.00078] * 2,
            "Tekanan Masuk P1 (bar)": [2.200, 2.125, 2.050, 1.975, 1.900] * 2,
            "Tekanan Keluar P2 (bar)": [2.172, 2.100, 2.028, 1.957, 1.883, 2.171, 2.099, 2.025, 1.952, 1.874],
        })
    if tab_name == "MF3 Fan Venturi":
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
    if tab_name == "MF3 Fan Pitot":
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
    if tab_name == "MF4 Saluran Terbuka":
        return pd.DataFrame({
            "No": list(range(1, 11)),
            "Jenis Bendung": ["Persegi"] * 5 + ["Segitiga V"] * 5,
            "Lebar Bendung B (m)": [0.05] * 5 + [0.00] * 5,
            "Setengah Sudut α (°)": [0.0] * 5 + [30.0] * 5,
            "Tinggi Muka Air H (m)": [0.015, 0.022, 0.030, 0.038, 0.046, 0.025, 0.035, 0.045, 0.055, 0.065],
            "Volume Tangki (L)": [15.0] * 5 + [10.0] * 5,
            "Waktu Pengisian (s)": [89.13, 50.33, 32.03, 22.40, 16.86, 125.17, 54.57, 28.92, 17.28, 11.64],
        })
    if tab_name == "PP1 Konduksi":
        return pd.DataFrame({
            "No": list(range(1, 17)),
            "Waktu (menit)": list(range(0, 16)),
            "Suhu T1 (°C)": [28.3, 36.8, 43.8, 49.3, 54.0, 57.3, 59.8, 62.2, 63.8, 65.3, 66.0, 66.9, 67.5, 67.8, 68.6, 68.9],
            "Suhu T2 (°C)": [27.5, 30.5, 32.9, 35.2, 37.0, 38.4, 39.8, 40.9, 42.0, 42.4, 43.0, 43.5, 43.6, 44.3, 44.6, 45.2],
            "Tegangan Listrik (V)": [84.9, 85.1, 85.0, 84.6, 85.3, 85.2, 85.2, 84.7, 85.4, 84.6, 85.2, 85.7, 84.7, 84.8, 85.0, 84.8],
            "Arus Listrik (A)": [0.412, 0.420, 0.415, 0.422, 0.415, 0.428, 0.416, 0.418, 0.424, 0.414, 0.421, 0.427, 0.412, 0.421, 0.421, 0.424],
        })
    if tab_name == "PP2 Konveksi HE":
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
    if tab_name == "PP3 Radiasi Intensitas":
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
            893.5, 966.0, 853.2, 436.8, 271.2, 560.4,
            882.0, 951.2, 839.5, 425.0, 258.4, 549.1,
        ]
        temp = [
            32.4, 32.6, 32.3, 30.6, 30.0, 31.1,
            32.7, 32.9, 32.5, 30.8, 30.2, 31.3,
            32.9, 33.2, 32.7, 31.0, 30.4, 31.5,
            32.8, 33.0, 32.6, 30.9, 30.3, 31.4,
        ]
        return pd.DataFrame({
            "No": list(range(1, 25)),
            "Titik Lokasi": lokasi * 4,
            "Waktu Pengamatan": [w for w in waktu for _ in range(6)],
            "Intensitas Radiasi (W/m²)": intensitas,
            "Suhu Lingkungan (°C)": temp,
        })
    if tab_name == "PP3 Radiasi Benda Hitam":
        benda = ["Pelat Besi Hitam", "Pelat Aluminium Hitam", "Pelat Tembaga Hitam", "Pelat Akrilik Hitam", "Pelat Kayu Hitam"]
        waktu = ["0 menit", "10 menit", "20 menit", "30 menit", "40 menit"]
        irad = [840.0] * 5 + [865.0] * 5 + [890.0] * 5 + [905.0] * 5 + [910.0] * 5
        tb = [
            30.0, 30.0, 30.2, 30.3, 30.3,
            37.5, 38.5, 39.3, 36.0, 35.8,
            41.3, 42.8, 43.5, 39.5, 37.9,
            43.6, 45.2, 46.1, 41.8, 39.4,
            44.8, 46.5, 47.4, 43.0, 40.5,
        ]
        ts = [30.2] * 5 + [30.6] * 5 + [31.0] * 5 + [31.4] * 5 + [31.6] * 5
        return pd.DataFrame({
            "No": list(range(1, 26)),
            "Nama Benda": benda * 5,
            "Waktu Pengamatan": [w for w in waktu for _ in range(5)],
            "Intensitas Radiasi (W/m²)": irad,
            "Suhu Benda (°C)": tb,
            "Suhu Lingkungan (°C)": ts,
        })
    if tab_name == "PP3 Radiasi Solar PV":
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
# 3. FUNGSI KALKULASI TEKNIK (HEADER & NOTASI TANPA GARIS BAWAH)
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


def calc_mf1_venturi(df: pd.DataFrame, d1_m: float, d2_m: float, sg_mano: float) -> pd.DataFrame:
    out = df.copy()
    g = 9.81
    a2 = math.pi * (d2_m ** 2) / 4.0
    beta = d2_m / d1_m if d1_m > 0 else np.nan
    denom_geom = max(1e-12, 1.0 - beta ** 4) if not pd.isna(beta) else np.nan

    h_mano = pd.to_numeric(out["Beda Tinggi Venturi (m)"], errors="coerce")
    q_ref = pd.to_numeric(out["Debit Orifice (m³/s)"], errors="coerce")
    temp_c = pd.to_numeric(out["Suhu Air (°C)"], errors="coerce") if "Suhu Air (°C)" in out.columns else pd.Series(27.0, index=out.index)

    dh_air = np.maximum(0.0, h_mano * (sg_mano - 1.0))
    q_teoritis = a2 * np.sqrt((2.0 * g * dh_air) / denom_geom)
    cd = safe_div(q_ref, q_teoritis)
    v2 = safe_div(q_ref, a2)

    re_list, rho_list = [], []
    for t_val, v_val in zip(temp_c, v2):
        rho, nu = water_properties(t_val)
        rho_list.append(rho)
        re_list.append((v_val * d2_m / nu) if (not pd.isna(v_val) and nu > 0) else np.nan)

    out["Head Ekivalen Air (m)"] = np.round(dh_air, 5)
    out["Debit Teoritis (m³/s)"] = np.round(q_teoritis, 6)
    out["Koefisien Debit Cd"] = np.round(cd, 4)
    out["Kecepatan Throat (m/s)"] = np.round(v2, 4)
    out["Bilangan Reynolds"] = np.round(re_list, 1)
    out["Densitas Air (kg/m³)"] = np.round(rho_list, 2)
    return out


def calc_mf2_material(df: pd.DataFrame, temp_air_c: float) -> pd.DataFrame:
    out = df.copy()
    g = 9.81
    rho, nu = water_properties(temp_air_c)

    L = pd.to_numeric(out["Panjang Pipa (m)"], errors="coerce")
    D = pd.to_numeric(out["Diameter Dalam (m)"], errors="coerce")
    Q = pd.to_numeric(out["Debit Aliran (m³/s)"], errors="coerce")
    P1 = pd.to_numeric(out["Tekanan Masuk P1 (bar)"], errors="coerce")
    P2 = pd.to_numeric(out["Tekanan Keluar P2 (bar)"], errors="coerce")

    A = math.pi * (D ** 2) / 4.0
    V = safe_div(Q, A)
    dp_pa = np.maximum(0.0, (P1 - P2) * 1e5)
    hf = safe_div(dp_pa, rho * g)
    f_darcy = safe_div(hf * 2.0 * g * D, L * (V ** 2))
    Re = safe_div(V * D, nu)

    out["Kecepatan Aliran (m/s)"] = np.round(V, 4)
    out["Penurunan Tekanan ΔP (Pa)"] = np.round(dp_pa, 2)
    out["Rugi Head Mayor hf (m)"] = np.round(hf, 5)
    out["Faktor Gesekan f"] = np.round(f_darcy, 5)
    out["Bilangan Reynolds"] = np.round(Re, 1)
    return out


def calc_mf2_katup(df: pd.DataFrame, d_katup_m: float, temp_air_c: float) -> pd.DataFrame:
    out = df.copy()
    g = 9.81
    rho, _ = water_properties(temp_air_c)
    A = math.pi * (d_katup_m ** 2) / 4.0

    Q = pd.to_numeric(out["Debit Aliran (m³/s)"], errors="coerce")
    P1 = pd.to_numeric(out["Tekanan Masuk P1 (bar)"], errors="coerce")
    P2 = pd.to_numeric(out["Tekanan Keluar P2 (bar)"], errors="coerce")

    V = safe_div(Q, A)
    dp_pa = np.maximum(0.0, (P1 - P2) * 1e5)
    hm = safe_div(dp_pa, rho * g)
    kl = safe_div(hm * 2.0 * g, V ** 2)

    out["Kecepatan Aliran (m/s)"] = np.round(V, 4)
    out["Penurunan Tekanan ΔP (Pa)"] = np.round(dp_pa, 2)
    out["Rugi Head Minor hm (m)"] = np.round(hm, 5)
    out["Koefisien Rugi KL"] = np.round(kl, 4)
    return out


def calc_mf3_fan_venturi(df: pd.DataFrame, d1_m: float, d2_m: float, cosphi: float) -> pd.DataFrame:
    out = df.copy()
    a2 = math.pi * (d2_m ** 2) / 4.0
    beta = d2_m / d1_m if d1_m > 0 else np.nan
    denom_geom = max(1e-12, 1.0 - beta ** 4) if not pd.isna(beta) else np.nan

    temp_c = pd.to_numeric(out["Suhu Udara (°C)"], errors="coerce")
    dp_fan_pa = np.maximum(0.0, pd.to_numeric(out["Beda Tekanan Statis ΔP (kPa)"], errors="coerce") * 1000.0)
    dp_ven_pa = np.maximum(0.0, pd.to_numeric(out["Beda Tekanan Venturi ΔP (kPa)"], errors="coerce") * 1000.0)
    V_volt = pd.to_numeric(out["Tegangan Listrik (V)"], errors="coerce")
    I_amp = pd.to_numeric(out["Arus Listrik (A)"], errors="coerce")

    rho = temp_c.apply(air_density)
    Q_udara = a2 * np.sqrt(safe_div(2.0 * dp_ven_pa, rho * denom_geom))
    P_udara = Q_udara * dp_fan_pa
    P_listrik = V_volt * I_amp * cosphi
    efisiensi = safe_div(P_udara, P_listrik) * 100.0

    out["Densitas Udara (kg/m³)"] = np.round(rho, 4)
    out["Debit Udara (m³/s)"] = np.round(Q_udara, 5)
    out["Daya Udara (W)"] = np.round(P_udara, 3)
    out["Daya Listrik Input (W)"] = np.round(P_listrik, 3)
    out["Efisiensi Fan (%)"] = np.round(efisiensi, 2)
    return out


def calc_mf3_fan_pitot(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    temp_c = pd.to_numeric(out["Suhu Udara (°C)"], errors="coerce")
    dp_pitot_pa = np.maximum(0.0, pd.to_numeric(out["Beda Tekanan Pitot ΔP (kPa)"], errors="coerce") * 1000.0)
    rho = temp_c.apply(air_density)
    v_lokal = np.sqrt(safe_div(2.0 * dp_pitot_pa, rho))

    out["Densitas Udara (kg/m³)"] = np.round(rho, 4)
    out["Kecepatan Lokal (m/s)"] = np.round(v_lokal, 3)
    return out


def calc_mf4_saluran(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    g = 9.81

    vol_m3 = pd.to_numeric(out["Volume Tangki (L)"], errors="coerce") / 1000.0
    waktu_s = pd.to_numeric(out["Waktu Pengisian (s)"], errors="coerce")
    H = pd.to_numeric(out["Tinggi Muka Air H (m)"], errors="coerce")
    B = pd.to_numeric(out["Lebar Bendung B (m)"], errors="coerce")
    alfa_deg = pd.to_numeric(out["Setengah Sudut α (°)"], errors="coerce")

    Q_aktual = safe_div(vol_m3, waktu_s)
    q_teoritis_list = []

    for jenis, b_val, a_val, h_val in zip(out["Jenis Bendung"].astype(str), B, alfa_deg, H):
        if pd.isna(h_val) or h_val <= 0:
            q_teoritis_list.append(np.nan)
            continue
        if "segitiga" in jenis.lower() or "v" in jenis.lower():
            tan_a = math.tan(math.radians(0.0 if pd.isna(a_val) else float(a_val)))
            qt = (8.0 / 15.0) * math.sqrt(2.0 * g) * tan_a * (h_val ** 2.5)
        else:
            b_clean = 0.05 if pd.isna(b_val) or b_val <= 0 else float(b_val)
            qt = (2.0 / 3.0) * math.sqrt(2.0 * g) * b_clean * (h_val ** 1.5)
        q_teoritis_list.append(qt)

    q_teoritis = np.array(q_teoritis_list, dtype=float)
    cd = safe_div(Q_aktual, q_teoritis)

    out["Debit Aktual (m³/s)"] = np.round(Q_aktual, 6)
    out["Debit Teoritis (m³/s)"] = np.round(q_teoritis, 6)
    out["Koefisien Debit Cd"] = np.round(cd, 4)
    return out


def calc_pp1_konduksi(df: pd.DataFrame, diameter_m: float, jarak_dx_m: float) -> pd.DataFrame:
    out = df.copy()
    A = math.pi * (diameter_m ** 2) / 4.0

    T1 = pd.to_numeric(out["Suhu T1 (°C)"], errors="coerce")
    T2 = pd.to_numeric(out["Suhu T2 (°C)"], errors="coerce")
    V = pd.to_numeric(out["Tegangan Listrik (V)"], errors="coerce")
    I = pd.to_numeric(out["Arus Listrik (A)"], errors="coerce")

    Q_heater = V * I
    delta_T = T1 - T2
    q_flux = safe_div(Q_heater, A)
    k_termal = safe_div(Q_heater * jarak_dx_m, A * delta_T)
    R_termal = safe_div(delta_T, Q_heater)

    out["Daya Pemanas (W)"] = np.round(Q_heater, 2)
    out["Beda Suhu ΔT (°C)"] = np.round(delta_T, 2)
    out["Fluks Kalor (W/m²)"] = np.round(q_flux, 1)
    out["Konduktivitas Termal k (W/m·K)"] = np.round(k_termal, 2)
    out["Resistansi Termal (K/W)"] = np.round(R_termal, 4)
    return out


def calc_pp2_konveksi(df: pd.DataFrame, area_he_m2: float) -> pd.DataFrame:
    out = df.copy()
    m_dot_h = pd.to_numeric(out["Debit Fluida Panas (GPM)"], errors="coerce") * 6.309e-5 * 985.0
    m_dot_c = pd.to_numeric(out["Debit Fluida Dingin (GPM)"], errors="coerce") * 6.309e-5 * 996.0
    cp = 4184.0

    Th1 = pd.to_numeric(out["Suhu Masuk Panas Th1 (°C)"], errors="coerce")
    Th2 = pd.to_numeric(out["Suhu Keluar Panas Th2 (°C)"], errors="coerce")
    Tc1 = pd.to_numeric(out["Suhu Masuk Dingin Tc1 (°C)"], errors="coerce")
    Tc2 = pd.to_numeric(out["Suhu Keluar Dingin Tc2 (°C)"], errors="coerce")

    Q_hot = m_dot_h * cp * np.maximum(0.0, Th1 - Th2)
    Q_cold = m_dot_c * cp * np.maximum(0.0, Tc2 - Tc1)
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
    efektivitas = safe_div(Q_cold, Q_hot) * 100.0

    out["Laju Kalor Panas Qh (W)"] = np.round(Q_hot, 2)
    out["Laju Kalor Dingin Qc (W)"] = np.round(Q_cold, 2)
    out["LMTD (°C)"] = np.round(lmtd, 2)
    out["Koefisien Perpindahan Kalor U (W/m²·K)"] = np.round(U_coeff, 2)
    out["Efektivitas Termal (%)"] = np.round(efektivitas, 1)
    return out


def calc_pp3_intensitas(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["Intensitas Radiasi (W/m²)"] = pd.to_numeric(out["Intensitas Radiasi (W/m²)"], errors="coerce")
    out["Suhu Lingkungan (°C)"] = pd.to_numeric(out["Suhu Lingkungan (°C)"], errors="coerce")
    max_rad = out["Intensitas Radiasi (W/m²)"].max()
    out["Rasio Terhadap Maksimum (%)"] = np.round(safe_div(out["Intensitas Radiasi (W/m²)"], max_rad) * 100.0, 1)
    return out


def calc_pp3_bendahitam(df: pd.DataFrame, emisivitas: float) -> pd.DataFrame:
    out = df.copy()
    sigma = 5.67e-8
    Tb = pd.to_numeric(out["Suhu Benda (°C)"], errors="coerce")
    Ts = pd.to_numeric(out["Suhu Lingkungan (°C)"], errors="coerce")
    I_rad = pd.to_numeric(out["Intensitas Radiasi (W/m²)"], errors="coerce")

    Tb_K = Tb + 273.15
    Ts_K = Ts + 273.15
    q_emisi = emisivitas * sigma * ((Tb_K ** 4) - (Ts_K ** 4))

    out["Beda Suhu Permukaan ΔT (°C)"] = np.round(Tb - Ts, 2)
    out["Fluks Emisi Neto (W/m²)"] = np.round(q_emisi, 2)
    out["Rasio Emisi terhadap Iradiasi (%)"] = np.round(safe_div(q_emisi, I_rad) * 100.0, 2)
    return out


def calc_pp3_solarpv(df: pd.DataFrame, luas_pv_m2: float) -> pd.DataFrame:
    out = df.copy()
    irad = pd.to_numeric(out["Iradiasi Surya (W/m²)"], errors="coerce")
    V = pd.to_numeric(out["Tegangan Output (V)"], errors="coerce")
    I = pd.to_numeric(out["Arus Output (A)"], errors="coerce")
    T_panel = pd.to_numeric(out["Suhu Panel (°C)"], errors="coerce")
    T_amb = pd.to_numeric(out["Suhu Lingkungan (°C)"], errors="coerce")

    P_dc = V * I
    P_surya = irad * luas_pv_m2
    eff_pv = safe_div(P_dc, P_surya) * 100.0

    out["Daya Keluaran DC (W)"] = np.round(P_dc, 2)
    out["Daya Radiasi Surya (W)"] = np.round(P_surya, 2)
    out["Efisiensi Panel PV (%)"] = np.round(eff_pv, 2)
    out["Kenaikan Suhu Panel (°C)"] = np.round(T_panel - T_amb, 2)
    return out


# ==============================================================================
# 4. PEMETAAN MODUL & TAB SPREADSHEET TERBARU
# ==============================================================================
MODULE_CONFIG = {
    "0. Monitoring & Konversi Satuan": {
        "submodules": {
            "Data Pengukuran Utama": {
                "default_sheet": "Data Pengukuran",
                "text_cols": ["Waktu Aktual"],
                "required_cols": ["Suhu (°C)", "Tekanan (Pa)", "Arus Listrik (A)", "Tegangan Listrik (V)"],
            },
            "Konversi Multi-Satuan": {
                "default_sheet": "Konversi Satuan",
                "text_cols": ["Waktu Aktual"],
                "required_cols": ["Suhu (°C)", "Suhu (°F)", "Suhu (K)", "Tekanan (Pa)", "Tekanan (kPa)", "Tekanan (bar)"],
            },
        }
    },
    "MF1 · Pengukuran Laju Aliran (Venturi & Orifice)": {
        "submodules": {
            "Kalibrasi Venturimeter dan Orifice": {
                "default_sheet": "MF1 Venturi",
                "text_cols": [],
                "required_cols": ["Kecepatan Pompa (rpm)", "Debit Orifice (m³/s)", "Beda Tinggi Venturi (m)"],
            }
        }
    },
    "MF2 · Rugi Aliran Pipa (Mayor & Minor)": {
        "submodules": {
            "Rugi Mayor — Variasi Material Pipa": {
                "default_sheet": "MF2 Rugi Pipa Material",
                "text_cols": ["Jenis Pipa"],
                "required_cols": ["Jenis Pipa", "Panjang Pipa (m)", "Diameter Dalam (m)", "Debit Aliran (m³/s)", "Tekanan Masuk P1 (bar)", "Tekanan Keluar P2 (bar)"],
            },
            "Rugi Minor — Variasi Bukaan Katup": {
                "default_sheet": "MF2 Rugi Pipa Katup",
                "text_cols": ["Jenis Pipa"],
                "required_cols": ["Jenis Pipa", "Bukaan Katup (°)", "Debit Aliran (m³/s)", "Tekanan Masuk P1 (bar)", "Tekanan Keluar P2 (bar)"],
            },
        }
    },
    "MF3 · Karakteristik Fan Sentrifugal": {
        "submodules": {
            "Kurva Performa Fan (Tabung Venturi)": {
                "default_sheet": "MF3 Fan Venturi",
                "text_cols": [],
                "required_cols": ["Suhu Udara (°C)", "Beda Tekanan Statis ΔP (kPa)", "Beda Tekanan Venturi ΔP (kPa)", "Putaran Fan (rpm)", "Tegangan Listrik (V)", "Arus Listrik (A)"],
            },
            "Profil Kecepatan Aliran (Tabung Pitot)": {
                "default_sheet": "MF3 Fan Pitot",
                "text_cols": ["Kondisi Katup"],
                "required_cols": ["Suhu Udara (°C)", "Beda Tekanan Pitot ΔP (kPa)", "Putaran Fan (rpm)", "Posisi Pitot Y (cm)", "Kondisi Katup"],
            },
        }
    },
    "MF4 · Aliran Saluran Terbuka": {
        "submodules": {
            "Kalibrasi Bendung Persegi dan Segitiga V": {
                "default_sheet": "MF4 Saluran Terbuka",
                "text_cols": ["Jenis Bendung"],
                "required_cols": ["Jenis Bendung", "Tinggi Muka Air H (m)", "Volume Tangki (L)", "Waktu Pengisian (s)"],
            }
        }
    },
    "PP1 · Perpindahan Panas Konduksi": {
        "submodules": {
            "Konduksi Aksial Satu Dimensi": {
                "default_sheet": "PP1 Konduksi",
                "text_cols": [],
                "required_cols": ["Waktu (menit)", "Suhu T1 (°C)", "Suhu T2 (°C)", "Tegangan Listrik (V)", "Arus Listrik (A)"],
            }
        }
    },
    "PP2 · Perpindahan Panas Konveksi": {
        "submodules": {
            "Penukar Kalor Pipa Ganda (Double-Pipe HE)": {
                "default_sheet": "PP2 Konveksi HE",
                "text_cols": ["Fluida Panas"],
                "required_cols": ["Suhu Masuk Panas Th1 (°C)", "Suhu Keluar Panas Th2 (°C)", "Debit Fluida Panas (GPM)", "Suhu Masuk Dingin Tc1 (°C)", "Suhu Keluar Dingin Tc2 (°C)", "Debit Fluida Dingin (GPM)"],
            }
        }
    },
    "PP3 · Perpindahan Panas Radiasi & Surya": {
        "submodules": {
            "Distribusi Intensitas Radiasi Lokasi": {
                "default_sheet": "PP3 Radiasi Intensitas",
                "text_cols": ["Titik Lokasi", "Waktu Pengamatan"],
                "required_cols": ["Titik Lokasi", "Waktu Pengamatan", "Intensitas Radiasi (W/m²)", "Suhu Lingkungan (°C)"],
            },
            "Penyerapan dan Emisi Benda Hitam": {
                "default_sheet": "PP3 Radiasi Benda Hitam",
                "text_cols": ["Nama Benda", "Waktu Pengamatan"],
                "required_cols": ["Nama Benda", "Waktu Pengamatan", "Intensitas Radiasi (W/m²)", "Suhu Benda (°C)", "Suhu Lingkungan (°C)"],
            },
            "Karakteristik Modul Solar PV": {
                "default_sheet": "PP3 Radiasi Solar PV",
                "text_cols": ["Waktu Pengamatan"],
                "required_cols": ["Waktu Pengamatan", "Suhu Lingkungan (°C)", "Suhu Panel (°C)", "Iradiasi Surya (W/m²)", "Tegangan Output (V)", "Arus Output (A)"],
            },
        }
    },
}


# ==============================================================================
# 5. KONFIGURASI MODE SIMULASI SENSOR (EDUKASI INSTRUMENTASI)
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
# 6. HEADER UTAMA & STATE SESI
# ==============================================================================
if "gsheet_cache" not in st.session_state:
    st.session_state["gsheet_cache"] = {}
if "gsheet_url_input" not in st.session_state:
    st.session_state["gsheet_url_input"] = DEFAULT_GSHEET_URL

st.markdown(
    """
    <div class="lab-header">
        <div class="lab-title">Smart Measurement System</div>
        <div class="lab-subtitle">Sistem Akuisisi Data, Konversi Satuan, dan Analisis Pengujian Laboratorium Teknik</div>
        <div class="lab-authors">Disusun oleh Althaaf Ar Rachman dan Muhammad Bima At-Taki</div>
    </div>
    """,
    unsafe_allow_html=True,
)

app_mode = st.radio(
    "Mode Kerja",
    ["Analisis Praktikum & Database", "Simulasi Sensor Real-Time"],
    horizontal=True,
    label_visibility="collapsed",
)


# ==============================================================================
# 7. MODE A: ANALISIS PRAKTIKUM & DATABASE GOOGLE SPREADSHEET
# ==============================================================================
if app_mode == "Analisis Praktikum & Database":
    with st.sidebar:
        st.subheader("Modul Pengujian")
        selected_module = st.selectbox("Pilih Modul", list(MODULE_CONFIG.keys()))
        submodules_dict = MODULE_CONFIG[selected_module]["submodules"]
        selected_submodule = st.selectbox("Pilih Sub-Modul", list(submodules_dict.keys()))
        sub_cfg = submodules_dict[selected_submodule]

        st.markdown("---")
        st.subheader("Tautan Spreadsheet")
        direct_url = build_direct_gsheet_url(st.session_state["gsheet_url_input"])
        st.link_button("Buka Google Spreadsheet", direct_url, use_container_width=True)
        st.caption(f"Tab rujukan modul: **{sub_cfg['default_sheet']}**")

        st.markdown("---")
        st.subheader("Konstanta Perangkat")
        if "MF1" in selected_module:
            d1_mm = st.number_input("Diameter Pipa Masuk D1 (mm)", min_value=5.0, max_value=200.0, value=26.0, step=0.5)
            d2_mm = st.number_input("Diameter Leher Venturi D2 (mm)", min_value=2.0, max_value=150.0, value=16.0, step=0.5)
            sg_mano = st.number_input("Specific Gravity Fluida Manometer", min_value=1.05, max_value=15.0, value=1.75, step=0.05)
        elif "MF2" in selected_module:
            temp_air_mf2 = st.number_input("Suhu Air Fluida (°C)", min_value=10.0, max_value=60.0, value=27.0, step=0.5)
            d_katup_mm = st.number_input("Diameter Dalam Pipa Katup (mm)", min_value=5.0, max_value=200.0, value=25.4, step=0.5)
        elif "MF3" in selected_module:
            d1_fan_mm = st.number_input("Diameter Saluran Masuk D1 (mm)", min_value=20.0, max_value=500.0, value=100.0, step=5.0)
            d2_fan_mm = st.number_input("Diameter Leher Venturi D2 (mm)", min_value=20.0, max_value=300.0, value=60.0, step=2.0)
            cosphi_fan = st.number_input("Faktor Daya Motor (cos φ)", min_value=0.1, max_value=1.0, value=0.85, step=0.05)
        elif "PP1" in selected_module:
            d_batang_mm = st.number_input("Diameter Spesimen Silinder (mm)", min_value=5.0, max_value=100.0, value=25.0, step=1.0)
            dx_mm = st.number_input("Jarak Antar Termokopel Δx (mm)", min_value=5.0, max_value=200.0, value=30.0, step=5.0)
        elif "PP2" in selected_module:
            area_he_m2 = st.number_input("Luas Perpindahan Kalor A (m²)", min_value=0.005, max_value=5.0, value=0.045, step=0.005, format="%.4f")
        elif "PP3" in selected_module:
            emisivitas_bh = st.number_input("Emisivitas Permukaan (ε)", min_value=0.1, max_value=1.0, value=0.95, step=0.01)
            luas_pv_m2 = st.number_input("Luas Permukaan Panel PV (m²)", min_value=0.01, max_value=10.0, value=0.25, step=0.01)

    st.subheader("1. Sumber Data Pengukuran")
    input_method = st.radio(
        "Sumber Data",
        [
            "Data Standar Praktikum",
            "Google Spreadsheet (Online)",
            "Unggah File CSV / Excel",
            "Edit Tabel Langsung",
        ],
        horizontal=True,
        label_visibility="collapsed",
    )

    active_df = pd.DataFrame()
    default_sheet = sub_cfg["default_sheet"]
    text_cols = sub_cfg["text_cols"]

    if input_method == "Data Standar Praktikum":
        active_df = get_builtin_data(default_sheet)
        st.caption(f"Menampilkan dataset standar untuk lembar kerja **{default_sheet}** ({len(active_df)} baris).")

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
            st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
            st.link_button("Buka Spreadsheet", build_direct_gsheet_url(gsheet_url), use_container_width=True)

        sheet_select_key = f"sheet_selector_{selected_module}_{selected_submodule}"
        if sheet_select_key not in st.session_state:
            st.session_state[sheet_select_key] = default_sheet

        col_sheet, col_custom, col_load = st.columns([2.2, 1.8, 1.3])
        with col_sheet:
            selected_tab = st.selectbox(
                "Nama Tab Sheet",
                options=ALL_GSHEET_TABS,
                key=sheet_select_key,
            )
        with col_custom:
            custom_tab = st.text_input(
                "Nama Tab Kustom (opsional)",
                value="",
                placeholder=selected_tab,
                key=f"custom_tab_{selected_module}_{selected_submodule}",
            )
        target_sheet = custom_tab.strip() if custom_tab.strip() else selected_tab

        with col_load:
            st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
            load_clicked = st.button("Muat Ulang Data", type="primary", use_container_width=True)

        cache_key = (extract_gsheet_id(gsheet_url), target_sheet)

        if load_clicked or cache_key not in st.session_state["gsheet_cache"]:
            try:
                with st.spinner(f"Memuat tab '{target_sheet}'..."):
                    fetched_df = load_google_sheet(gsheet_url, target_sheet, text_cols=text_cols)
                    st.session_state["gsheet_cache"][cache_key] = fetched_df
                st.caption(f"Tersinkronisasi dengan tab **{target_sheet}** ({len(fetched_df)} baris).")
            except Exception as exc:
                st.error(f"Gagal membaca Google Spreadsheet: {exc}")

        active_df = st.session_state["gsheet_cache"].get(cache_key, pd.DataFrame())

        is_valid_cols, val_msg = validate_required_columns(active_df, sub_cfg["required_cols"], default_sheet)
        if not active_df.empty and not is_valid_cols:
            st.warning(val_msg)
            if target_sheet != default_sheet:
                if st.button(f"Gunakan Tab {default_sheet}", key=f"fix_tab_{selected_submodule}"):
                    st.session_state[sheet_select_key] = default_sheet
                    st.rerun()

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
                active_df = sanitize_dataframe(raw_up, text_cols=text_cols)
                st.caption(f"File **{uploaded.name}** dimuat ({len(active_df)} baris).")
            except Exception as exc:
                st.error(f"Berkas tidak dapat dibaca: {exc}")
        else:
            st.info("Unggah berkas CSV atau Excel untuk memulai perhitungan.")

    else:
        base_manual = get_builtin_data(default_sheet).head(6)
        st.caption("Ubah nilai langsung pada sel tabel atau tambahkan baris pengukuran baru:")
        edited = st.data_editor(base_manual, num_rows="dynamic", use_container_width=True, key=f"editor_{default_sheet}")
        active_df = sanitize_dataframe(edited, text_cols=text_cols)

    st.markdown("---")
    st.subheader("2. Hasil Perhitungan & Grafik")

    is_valid, err_msg = validate_required_columns(active_df, sub_cfg["required_cols"], default_sheet)
    if not is_valid:
        st.info(err_msg)
        st.stop()

    try:
        if selected_module == "0. Monitoring & Konversi Satuan":
            res_df = process_monitoring_umum(active_df)

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Jumlah Sampel", f"{len(res_df)} titik")
            if "Suhu (°C)" in res_df.columns:
                c2.metric("Rata-rata Suhu", f"{res_df['Suhu (°C)'].mean():.2f} °C")
            if "Tekanan (kPa)" in res_df.columns:
                c3.metric("Rata-rata Tekanan", f"{res_df['Tekanan (kPa)'].mean():.3f} kPa")
            if "Daya Listrik (W)" in res_df.columns:
                c4.metric("Rata-rata Daya", f"{res_df['Daya Listrik (W)'].mean():.2f} W")

            x_col = "Waktu Aktual" if "Waktu Aktual" in res_df.columns else ("No" if "No" in res_df.columns else res_df.columns[0])
            col_g1, col_g2 = st.columns(2)
            with col_g1:
                unit_suhu = st.selectbox("Satuan Grafik Suhu", ["Suhu (°C)", "Suhu (°F)", "Suhu (K)"])
                if unit_suhu in res_df.columns:
                    fig1 = px.line(res_df, x=x_col, y=unit_suhu, markers=True, title=f"Perubahan {unit_suhu}")
                    fig1.update_traces(line_color="#30628c")
                    st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                unit_daya = st.selectbox("Satuan Grafik Besaran Listrik", ["Daya Listrik (W)", "Daya Listrik (kW)", "Tegangan Listrik (V)", "Arus Listrik (A)"])
                if unit_daya in res_df.columns:
                    fig2 = px.line(res_df, x=x_col, y=unit_daya, markers=True, title=f"Perubahan {unit_daya}")
                    fig2.update_traces(line_color="#b45309")
                    st.plotly_chart(style_plotly(fig2), use_container_width=True)

        elif "MF1" in selected_module:
            res_df = calc_mf1_venturi(active_df, d1_mm / 1000.0, d2_mm / 1000.0, sg_mano)

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Debit Maksimum", f"{res_df['Debit Orifice (m³/s)'].max()*1000:.3f} L/s")
            c2.metric("Koefisien Debit Cd Rata-rata", f"{res_df['Koefisien Debit Cd'].mean():.4f}")
            c3.metric("Beda Tinggi Venturi Maks", f"{res_df['Beda Tinggi Venturi (m)'].max():.3f} m")
            c4.metric("Bilangan Reynolds Maks", f"{res_df['Bilangan Reynolds'].max():,.0f}")

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = go.Figure()
                fig1.add_trace(go.Scatter(x=res_df["Kecepatan Pompa (rpm)"], y=res_df["Debit Orifice (m³/s)"] * 1000, mode="lines+markers", name="Debit Orifice (L/s)", line=dict(color="#30628c")))
                fig1.add_trace(go.Scatter(x=res_df["Kecepatan Pompa (rpm)"], y=res_df["Debit Teoritis (m³/s)"] * 1000, mode="lines+markers", name="Debit Teoritis Venturi (L/s)", line=dict(color="#d97706", dash="dash")))
                fig1.update_layout(title="Debit Aliran terhadap Kecepatan Pompa", xaxis_title="Kecepatan Pompa (rpm)", yaxis_title="Debit Aliran (L/s)")
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                fig2 = px.line(res_df, x="Bilangan Reynolds", y="Koefisien Debit Cd", markers=True, title="Koefisien Debit Cd terhadap Bilangan Reynolds")
                fig2.update_traces(line_color="#1d4ed8")
                st.plotly_chart(style_plotly(fig2), use_container_width=True)

        elif "MF2" in selected_module and "Variasi Material" in selected_submodule:
            res_df = calc_mf2_material(active_df, temp_air_mf2)

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Rugi Head Mayor Maks", f"{res_df['Rugi Head Mayor hf (m)'].max():.4f} m")
            c2.metric("Faktor Gesekan f Rata-rata", f"{res_df['Faktor Gesekan f'].mean():.5f}")
            c3.metric("Kecepatan Aliran Maks", f"{res_df['Kecepatan Aliran (m/s)'].max():.2f} m/s")
            c4.metric("Bilangan Reynolds Maks", f"{res_df['Bilangan Reynolds'].max():,.0f}")

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = px.line(res_df, x="Debit Aliran (m³/s)", y="Rugi Head Mayor hf (m)", color="Jenis Pipa", markers=True, title="Rugi Head Mayor hf terhadap Debit Aliran")
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                fig2 = px.line(res_df, x="Bilangan Reynolds", y="Faktor Gesekan f", color="Jenis Pipa", markers=True, title="Faktor Gesekan Darcy f terhadap Bilangan Reynolds")
                st.plotly_chart(style_plotly(fig2), use_container_width=True)

        elif "MF2" in selected_module and "Bukaan Katup" in selected_submodule:
            res_df = calc_mf2_katup(active_df, d_katup_mm / 1000.0, temp_air_mf2)

            c1, c2, c3 = st.columns(3)
            c1.metric("Rugi Head Minor Maks", f"{res_df['Rugi Head Minor hm (m)'].max():.4f} m")
            c2.metric("Koefisien KL Maksimum", f"{res_df['Koefisien Rugi KL'].max():.3f}")
            c3.metric("Koefisien KL Minimum", f"{res_df['Koefisien Rugi KL'].min():.3f}")

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = px.line(res_df, x="Bukaan Katup (°)", y="Koefisien Rugi KL", color="Jenis Pipa", markers=True, title="Koefisien Rugi Minor KL terhadap Bukaan Katup")
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                fig2 = px.line(res_df, x="Bukaan Katup (°)", y="Rugi Head Minor hm (m)", color="Jenis Pipa", markers=True, title="Rugi Head Minor hm terhadap Bukaan Katup")
                st.plotly_chart(style_plotly(fig2), use_container_width=True)

        elif "MF3" in selected_module and "Tabung Venturi" in selected_submodule:
            res_df = calc_mf3_fan_venturi(active_df, d1_fan_mm / 1000.0, d2_fan_mm / 1000.0, cosphi_fan)
            res_df["Putaran"] = res_df["Putaran Fan (rpm)"].apply(lambda x: f"{int(x)} rpm" if not pd.isna(x) else "-")

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Debit Udara Maks", f"{res_df['Debit Udara (m³/s)'].max():.4f} m³/s")
            c2.metric("Beda Tekanan Statis Maks", f"{res_df['Beda Tekanan Statis ΔP (kPa)'].max():.4f} kPa")
            c3.metric("Daya Udara Maks", f"{res_df['Daya Udara (W)'].max():.2f} W")
            c4.metric("Efisiensi Fan Maks", f"{res_df['Efisiensi Fan (%)'].max():.2f} %")

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = px.line(
                    res_df.sort_values(["Putaran Fan (rpm)", "Debit Udara (m³/s)"]),
                    x="Debit Udara (m³/s)",
                    y="Beda Tekanan Statis ΔP (kPa)",
                    color="Putaran",
                    markers=True,
                    title="Kurva Karakteristik Fan: ΔP Statis terhadap Debit Udara",
                )
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                fig2 = px.line(
                    res_df.sort_values(["Putaran Fan (rpm)", "Debit Udara (m³/s)"]),
                    x="Debit Udara (m³/s)",
                    y="Efisiensi Fan (%)",
                    color="Putaran",
                    markers=True,
                    title="Efisiensi Fan (%) terhadap Debit Udara",
                )
                st.plotly_chart(style_plotly(fig2), use_container_width=True)

        elif "MF3" in selected_module and "Tabung Pitot" in selected_submodule:
            res_df = calc_mf3_fan_pitot(active_df)
            res_df["Seri Pengujian"] = (
                res_df["Putaran Fan (rpm)"].apply(lambda x: f"{int(x)} rpm" if not pd.isna(x) else "-")
                + " · "
                + res_df["Kondisi Katup"].astype(str)
            )

            c1, c2, c3 = st.columns(3)
            c1.metric("Kecepatan Aliran Maks", f"{res_df['Kecepatan Lokal (m/s)'].max():.2f} m/s")
            c2.metric("Kecepatan Rata-rata", f"{res_df['Kecepatan Lokal (m/s)'].mean():.2f} m/s")
            c3.metric("Densitas Udara Rata-rata", f"{res_df['Densitas Udara (kg/m³)'].mean():.4f} kg/m³")

            fig1 = px.line(
                res_df.sort_values(["Seri Pengujian", "Posisi Pitot Y (cm)"]),
                x="Posisi Pitot Y (cm)",
                y="Kecepatan Lokal (m/s)",
                color="Seri Pengujian",
                markers=True,
                title="Profil Distribusi Kecepatan Melintang Saluran (Tabung Pitot)",
            )
            st.plotly_chart(style_plotly(fig1, height=410), use_container_width=True)

        elif "MF4" in selected_module:
            res_df = calc_mf4_saluran(active_df)

            c1, c2, c3 = st.columns(3)
            c1.metric("Debit Aktual Maks", f"{res_df['Debit Aktual (m³/s)'].max()*1000:.3f} L/s")
            c2.metric("Koefisien Debit Cd Rata-rata", f"{res_df['Koefisien Debit Cd'].mean():.4f}")
            c3.metric("Tinggi Muka Air H Maks", f"{res_df['Tinggi Muka Air H (m)'].max()*100:.2f} cm")

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = px.line(
                    res_df.sort_values(["Jenis Bendung", "Tinggi Muka Air H (m)"]),
                    x="Tinggi Muka Air H (m)",
                    y="Debit Aktual (m³/s)",
                    color="Jenis Bendung",
                    markers=True,
                    title="Kurva Debit Aktual terhadap Tinggi Muka Air H",
                )
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                fig2 = px.line(
                    res_df.sort_values(["Jenis Bendung", "Tinggi Muka Air H (m)"]),
                    x="Tinggi Muka Air H (m)",
                    y="Koefisien Debit Cd",
                    color="Jenis Bendung",
                    markers=True,
                    title="Koefisien Debit Cd terhadap Tinggi Muka Air H",
                )
                st.plotly_chart(style_plotly(fig2), use_container_width=True)

        elif "PP1" in selected_module:
            res_df = calc_pp1_konduksi(active_df, d_batang_mm / 1000.0, dx_mm / 1000.0)
            steady_k = res_df["Konduktivitas Termal k (W/m·K)"].tail(5).mean()

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Daya Pemanas Rata-rata", f"{res_df['Daya Pemanas (W)'].mean():.2f} W")
            c2.metric("Beda Suhu ΔT Maks", f"{res_df['Beda Suhu ΔT (°C)'].max():.2f} °C")
            c3.metric("Fluks Kalor Rata-rata", f"{res_df['Fluks Kalor (W/m²)'].mean():,.1f} W/m²")
            c4.metric("Konduktivitas k (Ttunak)", f"{steady_k:.2f} W/m·K")

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = go.Figure()
                fig1.add_trace(go.Scatter(x=res_df["Waktu (menit)"], y=res_df["Suhu T1 (°C)"], mode="lines+markers", name="Suhu T1 (°C)", line=dict(color="#b91c1c")))
                fig1.add_trace(go.Scatter(x=res_df["Waktu (menit)"], y=res_df["Suhu T2 (°C)"], mode="lines+markers", name="Suhu T2 (°C)", line=dict(color="#30628c")))
                fig1.update_layout(title="Distribusi Suhu Spesimen terhadap Waktu", xaxis_title="Waktu (menit)", yaxis_title="Suhu (°C)")
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                fig2 = px.line(res_df, x="Waktu (menit)", y="Konduktivitas Termal k (W/m·K)", markers=True, title="Konduktivitas Termal Tampak k terhadap Waktu")
                fig2.update_traces(line_color="#0f766e")
                st.plotly_chart(style_plotly(fig2), use_container_width=True)

        elif "PP2" in selected_module:
            res_df = calc_pp2_konveksi(active_df, area_he_m2)
            x_idx = res_df["No"] if "No" in res_df.columns else np.arange(1, len(res_df) + 1)

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Laju Kalor Panas Rata-rata", f"{res_df['Laju Kalor Panas Qh (W)'].mean():.1f} W")
            c2.metric("Laju Kalor Dingin Rata-rata", f"{res_df['Laju Kalor Dingin Qc (W)'].mean():.1f} W")
            c3.metric("LMTD Rata-rata", f"{res_df['LMTD (°C)'].mean():.2f} °C")
            c4.metric("Koefisien U Rata-rata", f"{res_df['Koefisien Perpindahan Kalor U (W/m²·K)'].mean():.1f} W/m²·K")

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = go.Figure()
                fig1.add_trace(go.Scatter(x=x_idx, y=res_df["Suhu Masuk Panas Th1 (°C)"], mode="lines+markers", name="Th1 Masuk (°C)", line=dict(color="#b91c1c")))
                fig1.add_trace(go.Scatter(x=x_idx, y=res_df["Suhu Keluar Panas Th2 (°C)"], mode="lines+markers", name="Th2 Keluar (°C)", line=dict(color="#ea580c")))
                fig1.add_trace(go.Scatter(x=x_idx, y=res_df["Suhu Masuk Dingin Tc1 (°C)"], mode="lines+markers", name="Tc1 Masuk (°C)", line=dict(color="#1d4ed8")))
                fig1.add_trace(go.Scatter(x=x_idx, y=res_df["Suhu Keluar Dingin Tc2 (°C)"], mode="lines+markers", name="Tc2 Keluar (°C)", line=dict(color="#0284c7")))
                fig1.update_layout(title="Profil Suhu Fluida Panas dan Dingin", xaxis_title="Pengambilan Data Ke-", yaxis_title="Suhu (°C)")
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                fig2 = px.line(res_df, x=x_idx, y="Koefisien Perpindahan Kalor U (W/m²·K)", markers=True, title="Koefisien Perpindahan Kalor Menyeluruh U")
                fig2.update_layout(xaxis_title="Pengambilan Data Ke-")
                fig2.update_traces(line_color="#30628c")
                st.plotly_chart(style_plotly(fig2), use_container_width=True)

        elif "PP3" in selected_module and "Distribusi Intensitas" in selected_submodule:
            res_df = calc_pp3_intensitas(active_df)

            c1, c2, c3 = st.columns(3)
            c1.metric("Intensitas Radiasi Maks", f"{res_df['Intensitas Radiasi (W/m²)'].max():.1f} W/m²")
            c2.metric("Intensitas Radiasi Min", f"{res_df['Intensitas Radiasi (W/m²)'].min():.1f} W/m²")
            c3.metric("Suhu Lingkungan Rata-rata", f"{res_df['Suhu Lingkungan (°C)'].mean():.2f} °C")

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = px.line(res_df, x="Waktu Pengamatan", y="Intensitas Radiasi (W/m²)", color="Titik Lokasi", markers=True, title="Intensitas Radiasi Matahari per Titik Lokasi")
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                avg_loc = res_df.groupby("Titik Lokasi", as_index=False)["Intensitas Radiasi (W/m²)"].mean()
                fig2 = px.bar(avg_loc, x="Titik Lokasi", y="Intensitas Radiasi (W/m²)", color="Titik Lokasi", title="Rata-rata Intensitas Radiasi per Lokasi")
                fig2.update_layout(showlegend=False)
                st.plotly_chart(style_plotly(fig2), use_container_width=True)

        elif "PP3" in selected_module and "Benda Hitam" in selected_submodule:
            res_df = calc_pp3_bendahitam(active_df, emisivitas_bh)
            res_df["Urutan Waktu"] = res_df["Waktu Pengamatan"].astype(str).str.extract(r"(\d+\.?\d*)")[0].astype(float)
            res_df = res_df.sort_values(["Urutan Waktu", "Nama Benda"]).drop(columns=["Urutan Waktu"]).reset_index(drop=True)

            c1, c2, c3 = st.columns(3)
            c1.metric("Suhu Spesimen Maksimum", f"{res_df['Suhu Benda (°C)'].max():.1f} °C")
            c2.metric("Beda Suhu Permukaan Maks", f"{res_df['Beda Suhu Permukaan ΔT (°C)'].max():.1f} °C")
            c3.metric("Fluks Emisi Neto Maks", f"{res_df['Fluks Emisi Neto (W/m²)'].max():.2f} W/m²")

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = px.line(res_df, x="Waktu Pengamatan", y="Suhu Benda (°C)", color="Nama Benda", markers=True, title="Kenaikan Suhu Spesimen Benda Hitam terhadap Waktu")
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                fig2 = px.line(res_df, x="Waktu Pengamatan", y="Fluks Emisi Neto (W/m²)", color="Nama Benda", markers=True, title="Fluks Emisi Termal Neto (Stefan-Boltzmann)")
                st.plotly_chart(style_plotly(fig2), use_container_width=True)

        elif "PP3" in selected_module and "Solar PV" in selected_submodule:
            res_df = calc_pp3_solarpv(active_df, luas_pv_m2)

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Daya Keluaran DC Maks", f"{res_df['Daya Keluaran DC (W)'].max():.2f} W")
            c2.metric("Efisiensi Panel Rata-rata", f"{res_df['Efisiensi Panel PV (%)'].mean():.2f} %")
            c3.metric("Iradiasi Surya Maks", f"{res_df['Iradiasi Surya (W/m²)'].max():.1f} W/m²")
            c4.metric("Suhu Panel Maksimum", f"{res_df['Suhu Panel (°C)'].max():.1f} °C")

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig1 = px.line(res_df, x="Waktu Pengamatan", y="Daya Keluaran DC (W)", markers=True, title="Daya Keluaran DC Modul Surya terhadap Waktu")
                fig1.update_traces(line_color="#30628c")
                st.plotly_chart(style_plotly(fig1), use_container_width=True)
            with col_g2:
                fig2 = px.scatter(res_df, x="Iradiasi Surya (W/m²)", y="Efisiensi Panel PV (%)", size="Suhu Panel (°C)", color="Suhu Panel (°C)", title="Efisiensi Panel PV terhadap Iradiasi dan Suhu")
                st.plotly_chart(style_plotly(fig2), use_container_width=True)

        st.subheader("3. Tabel Hasil Perhitungan")
        st.dataframe(res_df, use_container_width=True, hide_index=True)

        csv_export = res_df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="Unduh Tabel Hasil (CSV)",
            data=csv_export,
            file_name=f"Hasil Analisis - {default_sheet}.csv",
            mime="text/csv",
        )

    except Exception as e:
        st.error(f"Terjadi kendala saat menghitung data atau menampilkan grafik: {e}")


# ==============================================================================
# 8. MODE B: SIMULASI SENSOR REAL-TIME (EDUKASI INSTRUMENTASI)
# ==============================================================================
else:
    st.caption(
        "Mode simulasi menghasilkan data sintetis untuk latihan akuisisi data dan konversi satuan. "
        "Pilihan tipe sensor menentukan rentang derau (noise) dan resolusi pembacaan."
    )

    st.subheader("1. Variabel Pengukuran")
    cols = st.columns(5)
    variable_names = list(SIM_CONFIG.keys())
    if "sim_variable" not in st.session_state:
        st.session_state["sim_variable"] = "Suhu"

    for col, name in zip(cols, variable_names):
        cfg = SIM_CONFIG[name]
        is_selected = st.session_state["sim_variable"] == name
        card_cls = "sensor-card active" if is_selected else "sensor-card"
        with col:
            st.markdown(
                f"""
                <div class="{card_cls}">
                    <span class="sensor-card-tag">{cfg['tag']} · {cfg['source_unit']}</span>
                    <div class="sensor-card-title">{name}</div>
                    <div class="sensor-card-desc">{cfg['description']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button(f"Pilih {name}", key=f"sim_select_{name}", use_container_width=True):
                st.session_state["sim_variable"] = name
                st.rerun()

    variable = st.session_state["sim_variable"]
    cfg = SIM_CONFIG[variable]

    st.markdown("---")
    left, right = st.columns([1.1, 1.9], gap="large")

    with left:
        st.subheader("2. Parameter Akuisisi")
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
            run_button = st.button("Mulai Pengambilan", type="primary", use_container_width=True)
        with btn_col2:
            reset_button = st.button("Hapus Data", use_container_width=True)

    with right:
        st.subheader("3. Spesifikasi Kanal Aktif")
        st.markdown(
            f"""
            <div class="sensor-card active" style="min-height:auto;padding:18px;">
                <span class="sensor-card-tag">{cfg['tag']}</span>
                <div style="font-size:1.2rem;font-weight:700;margin-bottom:6px;">{variable} ({sensor_name})</div>
                <div style="font-size:0.9rem;color:#334155;">{cfg['description']}</div>
                <div style="margin-top:10px;font-size:0.84rem;color:#475569;">
                    Satuan Dasar: <b>{cfg['source_unit']}</b> &nbsp;|&nbsp;
                    Satuan Tampilan: <b>{target_unit}</b> &nbsp;|&nbsp;
                    Rentang Ukur: <b>{cfg['min']} s.d. {cfg['max']} {cfg['source_unit']}</b>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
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
        st.subheader("4. Ringkasan & Grafik Simulasi")
        df_sim = pd.DataFrame(records)
        vals = df_sim["Nilai Konversi"]
        last_unit = st.session_state["sim_last_unit"]
        last_var = st.session_state["sim_last_variable"]

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Jumlah Sampel", f"{len(df_sim)} titik")
        m2.metric("Nilai Minimum", f"{vals.min():.3f} {last_unit}")
        m3.metric("Nilai Maksimum", f"{vals.max():.3f} {last_unit}")
        m4.metric("Rata-rata", f"{vals.mean():.3f} {last_unit}")

        y_col = f"Nilai ({last_unit})"
        chart_df = df_sim.rename(columns={"Nilai Konversi": y_col})
        fig_sim = px.line(chart_df, x="Waktu (detik)", y=y_col, markers=True, title=f"{last_var} terhadap Waktu")
        fig_sim.update_traces(line_color="#30628c")
        st.plotly_chart(style_plotly(fig_sim), use_container_width=True)

        st.dataframe(df_sim, use_container_width=True, hide_index=True)
        st.download_button(
            "Unduh Data Simulasi (CSV)",
            data=df_sim.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"Hasil Simulasi - {last_var}.csv",
            mime="text/csv",
        )

st.markdown("---")
st.markdown(
    """
    <div class="lab-footer">
        <div>Smart Measurement System · Laboratorium Teknik</div>
        <div>Disusun oleh Althaaf Ar Rachman dan Muhammad Bima At-Taki</div>
    </div>
    """,
    unsafe_allow_html=True,
)
