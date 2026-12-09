import io
import math
import re
from urllib.parse import quote
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Smart Measurement System - Laboratorium Teknik",
    page_icon="📟",
    layout="wide",
)

DEFAULT_GSHEET_URL = (
    "https://docs.google.com/spreadsheets/d/1WtZzNoRbFieGRijHyLtDKBjFnxPu56XXmb1_nt034dA/edit?usp=sharing"
)

ALL_GSHEET_TABS = [
    "Data_Pengukuran",
    "konversi satuan",
    "MF1_Venturi",
    "MF2_Rugi_Pipa_Material",
    "MF2_Rugi_Pipa_Katup",
    "MF3_Fan_Venturi",
    "MF3_Fan_Pitot",
    "MF4_Saluran_Terbuka",
    "PP1_Konduksi",
    "PP2_Konveksi_HE",
    "PP3_Radiasi_Intensitas",
    "PP3_Radiasi_BendaHitam",
    "PP3_Radiasi_SolarPV",
]


# ==============================================================================
# 1. UTILITAS PARSING GOOGLE SPREADSHEET & PEMBERSIHAN DATA LOKAL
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
    """Mendeteksi apakah sheet diekspor dengan format angka lokal Indonesia (desimal koma, ribuan titik)."""
    comma_decimal_count = 0
    dot_decimal_count = 0
    for col in df.columns:
        if df[col].dtype == object:
            for val in df[col].dropna().astype(str):
                s = val.strip().replace("\xa0", "").replace(" ", "")
                if re.match(r"^[+-]?\d{1,3}(\.\d{3})*,\d+$", s) or re.match(r"^[+-]?\d+,\d+$", s):
                    comma_decimal_count += 1
                elif re.match(r"^[+-]?\d+\.\d+$", s) and not re.match(r"^[+-]?[1-9]\d{0,2}(\.\d{3})+$", s):
                    dot_decimal_count += 1
    return comma_decimal_count > 0 and comma_decimal_count >= dot_decimal_count


def parse_locale_number(val, is_id_locale: bool = False) -> float:
    """Mengonversi string angka berformat Indonesia ('1.200', '0,000455') maupun US ('1,200', '0.000455') ke float."""
    if pd.isna(val):
        return np.nan
    if isinstance(val, (int, float, np.number)):
        return float(val)

    s = str(val).strip().replace("\xa0", "").replace(" ", "")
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


def sanitize_numeric_columns(df: pd.DataFrame, text_cols=None) -> pd.DataFrame:
    """Membersihkan header, kolom/baris kosong, serta mengonversi kolom numerik secara akurat."""
    if df is None or df.empty:
        return pd.DataFrame()

    out = df.copy()
    out.columns = [str(c).strip() for c in out.columns]
    out = out.loc[:, ~out.columns.str.match(r"^Unnamed:\s*\d+$", case=False)]
    out = out.dropna(how="all").reset_index(drop=True)

    text_cols = set(text_cols or [])
    is_id = detect_indonesian_locale(out)

    for col in out.columns:
        if col in text_cols:
            out[col] = out[col].fillna("").astype(str).str.strip()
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
            out[col] = out[col].fillna("").astype(str).str.strip()

    if "No" in out.columns and pd.api.types.is_numeric_dtype(out["No"]):
        out = out[out["No"].notna()].reset_index(drop=True)

    return out


def load_google_sheet(url: str, sheet_name: str, text_cols=None) -> pd.DataFrame:
    """Membaca data tab Google Spreadsheet publik melalui endpoint gviz/tq CSV."""
    sheet_id = extract_gsheet_id(url)
    if not sheet_id:
        raise ValueError("URL atau ID Google Spreadsheet tidak valid. Periksa kembali link yang dimasukkan.")

    clean_sheet = str(sheet_name).strip()
    gviz_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv&sheet={quote(clean_sheet)}"

    req = Request(gviz_url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req, timeout=20) as resp:
        raw_bytes = resp.read()

    raw_text = raw_bytes.decode("utf-8-sig", errors="replace")
    if raw_text.lstrip().startswith("<!DOCTYPE html") or "<html" in raw_text[:300].lower():
        raise PermissionError(
            "Google Spreadsheet tidak dapat diakses publik. Atur izin berbagi menjadi 'Siapa saja yang memiliki link dapat melihat'."
        )

    df_raw = pd.read_csv(io.StringIO(raw_text), dtype=str)
    if df_raw.empty:
        raise ValueError(f"Tab sheet '{clean_sheet}' kosong atau tidak ditemukan.")

    return sanitize_numeric_columns(df_raw, text_cols=text_cols)


def validate_required_columns(df: pd.DataFrame, required_cols: list, expected_sheet: str):
    """Memvalidasi keberadaan kolom wajib agar tidak terjadi KeyError saat pengolahan data/grafik."""
    if df is None or df.empty:
        return False, "Data masih kosong. Silakan muat atau pilih sumber data terlebih dahulu."
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        return (
            False,
            f"Kolom wajib **{', '.join(missing)}** tidak ditemukan pada sheet yang dimuat. "
            f"Gunakan sheet **{expected_sheet}** untuk sub-modul ini.",
        )
    return True, ""


def safe_div(num, den):
    """Pembagian vektor yang aman terhadap pembagi 0 dan NaN."""
    num_arr = np.asarray(num, dtype=float)
    den_arr = np.asarray(den, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        res = np.where((den_arr != 0) & ~np.isnan(den_arr), num_arr / den_arr, np.nan)
    return res


def water_properties(temp_c: float):
    """Interpolasi densitas (kg/m3) dan viskositas kinematik (m2/s) air pada suhu 20-40 °C."""
    t_grid = np.array([20.0, 25.0, 30.0, 35.0, 40.0])
    rho_grid = np.array([998.2, 997.0, 995.6, 994.0, 992.2])
    nu_grid = np.array([1.004e-6, 0.893e-6, 0.801e-6, 0.724e-6, 0.658e-6])
    t_val = 27.0 if pd.isna(temp_c) else float(temp_c)
    rho = float(np.interp(t_val, t_grid, rho_grid))
    nu = float(np.interp(t_val, t_grid, nu_grid))
    return rho, nu


def air_density(temp_c: float, p_atm: float = 101325.0) -> float:
    """Densitas udara (kg/m3) berdasarkan hukum gas ideal."""
    t_val = 27.5 if pd.isna(temp_c) else float(temp_c)
    return p_atm / (287.05 * (t_val + 273.15))


# ==============================================================================
# 2. DATA BAWAAN (PRESET JOBSHEET PRAKTIKUM & DATA MONITORING)
# ==============================================================================
def get_builtin_data(key: str) -> pd.DataFrame:
    if key == "Data_Pengukuran":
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
    if key == "konversi satuan":
        base = get_builtin_data("Data_Pengukuran")
        return pd.DataFrame({
            "No": base["No"],
            "Waktu Aktual": base["Waktu Aktual"],
            "Interval Waktu (detik)": base["Interval Waktu (detik)"],
            "Suhu (°C)": base["Suhu (°C)"],
            "Suhu (°F)": np.round(base["Suhu (°C)"] * 9 / 5 + 32, 3),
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
    if key == "MF1_Venturi":
        return pd.DataFrame({
            "No": [1, 2, 3, 4, 5, 6, 7, 8],
            "Kecepatan_Pompa_rpm": [1200, 1400, 1600, 1800, 2000, 2200, 2400, 2600],
            "Q_Orifice_m3s": [0.000455, 0.000577, 0.000701, 0.000819, 0.000935, 0.001050, 0.001172, 0.001283],
            "Venturi_h_m": [0.045, 0.072, 0.105, 0.142, 0.185, 0.232, 0.285, 0.340],
            "Temp_Air_C": [26.5, 26.8, 26.9, 27.1, 27.3, 27.3, 27.5, 27.8],
        })
    if key == "MF2_Rugi_Pipa_Material":
        return pd.DataFrame({
            "No": list(range(1, 13)),
            "Jenis_Pipa": ["PVC"] * 3 + ["Akrilik"] * 3 + ["Tembaga"] * 3 + ["Galvanis"] * 3,
            "Panjang_Pipa_m": [2.0] * 12,
            "Diameter_Dalam_m": [0.0254] * 3 + [0.0240] * 3 + [0.0220] * 3 + [0.0254] * 3,
            "Debit_m3s": [0.00035, 0.00055, 0.00075] * 4,
            "P1_bar": [2.008, 2.098, 2.188] * 4,
            "P2_bar": [2.003, 2.087, 2.169, 2.002, 2.084, 2.163, 1.998, 2.077, 2.151, 2.001, 2.082, 2.159],
        })
    if key == "MF2_Rugi_Pipa_Katup":
        return pd.DataFrame({
            "No": list(range(1, 11)),
            "Jenis_Pipa": ["PVC"] * 5 + ["Galvanis"] * 5,
            "Bukaan_Katup_deg": [15, 30, 45, 60, 75] * 2,
            "Debit_m3s": [0.00028, 0.00042, 0.00056, 0.00068, 0.00078] * 2,
            "P1_bar": [2.200, 2.125, 2.050, 1.975, 1.900] * 2,
            "P2_bar": [2.172, 2.100, 2.028, 1.957, 1.883, 2.171, 2.099, 2.025, 1.952, 1.874],
        })
    if key == "MF3_Fan_Venturi":
        return pd.DataFrame({
            "No": list(range(1, 16)),
            "Temp_C": [27.2]*3 + [27.4]*3 + [27.6]*3 + [27.8]*3 + [28.0]*3,
            "Delta_P_s43_kPa": [0.0248, 0.0203, 0.0160, 0.0965, 0.0816, 0.0648, 0.2236, 0.1795, 0.1424, 0.3874, 0.3211, 0.2554, 0.6183, 0.5145, 0.3936],
            "Delta_P_venturi_kPa": [0.0018, 0.0079, 0.0158, 0.0073, 0.0326, 0.0649, 0.0164, 0.0708, 0.1409, 0.0289, 0.1297, 0.2529, 0.0447, 0.1966, 0.4029],
            "Putaran_rpm": [500]*3 + [1000]*3 + [1500]*3 + [2000]*3 + [2500]*3,
            "Tegangan_V": [80.0]*3 + [115.0]*3 + [150.0]*3 + [185.0]*3 + [220.0]*3,
            "Arus_A": [0.67, 0.75, 0.83, 1.04, 1.12, 1.20, 1.55, 1.63, 1.71, 2.17, 2.25, 2.33, 2.89, 2.97, 3.05],
            "Celah_Keluaran_cm": [2, 6, 10] * 5,
        })
    if key == "MF3_Fan_Pitot":
        return pd.DataFrame({
            "No": list(range(1, 25)),
            "Temp_C": [27.3]*6 + [27.6]*6 + [27.9]*6 + [27.7]*6,
            "P_s4_kPa": [0.0163]*6 + [0.1462]*6 + [0.4062]*6 + [0.1795]*6,
            "Delta_P_pitot_kPa": [
                0.0073, 0.0073, 0.0066, 0.0058, 0.0046, 0.0029,
                0.0678, 0.0621, 0.0603, 0.0520, 0.0399, 0.0264,
                0.1875, 0.1754, 0.1658, 0.1447, 0.1128, 0.0703,
                0.0451, 0.0423, 0.0397, 0.0338, 0.0265, 0.0176,
            ],
            "Putaran_rpm": [500]*6 + [1500]*6 + [2500]*6 + [1500]*6,
            "Tegangan_V": [80.8]*6 + [150.4]*6 + [220.0]*6 + [150.2]*6,
            "Arus_A": [0.67]*6 + [1.58]*6 + [2.98]*6 + [1.62]*6,
            "Y_Pitot_cm": [0, 1, 2, 3, 4, 5] * 4,
            "Kondisi_Katup": ["Terbuka"]*18 + ["Setengah_Terbuka"]*6,
        })
    if key == "MF4_Saluran_Terbuka":
        return pd.DataFrame({
            "No": list(range(1, 11)),
            "Jenis_Bendung": ["Persegi"]*5 + ["Segitiga_V"]*5,
            "Lebar_B_m": [0.05]*5 + [0.00]*5,
            "Setengah_Sudut_alfa_deg": [0.0]*5 + [30.0]*5,
            "Kenaikan_Air_H_m": [0.015, 0.022, 0.030, 0.038, 0.046, 0.025, 0.035, 0.045, 0.055, 0.065],
            "Volume_Tangki_L": [15.0]*5 + [10.0]*5,
            "Waktu_Isi_s": [89.13, 50.33, 32.03, 22.40, 16.86, 125.17, 54.57, 28.92, 17.28, 11.64],
        })
    if key == "PP1_Konduksi":
        return pd.DataFrame({
            "No": list(range(1, 17)),
            "Waktu_menit": list(range(0, 16)),
            "T1_C": [28.3, 36.8, 43.8, 49.3, 54.0, 57.3, 59.8, 62.2, 63.8, 65.3, 66.0, 66.9, 67.5, 67.8, 68.6, 68.9],
            "T2_C": [27.5, 30.5, 32.9, 35.2, 37.0, 38.4, 39.8, 40.9, 42.0, 42.4, 43.0, 43.5, 43.6, 44.3, 44.6, 45.2],
            "V_Volt": [84.9, 85.1, 85.0, 84.6, 85.3, 85.2, 85.2, 84.7, 85.4, 84.6, 85.2, 85.7, 84.7, 84.8, 85.0, 84.8],
            "I_Amp": [0.412, 0.420, 0.415, 0.422, 0.415, 0.428, 0.416, 0.418, 0.424, 0.414, 0.421, 0.427, 0.412, 0.421, 0.421, 0.424],
        })
    if key == "PP2_Konveksi_HE":
        return pd.DataFrame({
            "No": list(range(1, 9)),
            "Fluida_Panas": ["Air"] * 8,
            "T_Dinding_Inner_C": [66.8, 65.6, 64.6, 63.7, 63.0, 62.5, 62.2, 62.0],
            "T_Dinding_Annulus_C": [34.2, 34.3, 34.4, 34.7, 34.8, 34.9, 35.0, 35.0],
            "Th1_C": [78.5, 76.8, 75.2, 73.9, 72.8, 72.0, 71.5, 71.2],
            "Th2_C": [64.2, 63.5, 62.9, 62.5, 62.2, 62.0, 61.8, 61.7],
            "Flow_Hot_GPM": [1.2] * 8,
            "Tc1_C": [26.4, 26.8, 27.3, 27.8, 28.2, 28.5, 28.7, 28.8],
            "Tc2_C": [35.6, 35.4, 35.2, 35.1, 35.0, 34.9, 34.9, 34.8],
            "Flow_Cold_GPM": [1.8] * 8,
        })
    if key == "PP3_Radiasi_Intensitas":
        lokasi = [
            "Titik 1 (Lapangan Terbuka)",
            "Titik 2 (Atap Gedung)",
            "Titik 3 (Halaman Parkir)",
            "Titik 4 (Koridor Semi-Terbuka)",
            "Titik 5 (Bawah Pohon)",
            "Titik 6 (Teras Lab)",
        ]
        waktu = ["10:00", "10:05", "10:10", "10:15"]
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
            "Titik_Lokasi": lokasi * 4,
            "Waktu_Pengamatan": [w for w in waktu for _ in range(6)],
            "Intensitas_Radiasi_Wm2": intensitas,
            "Temp_Sekitar_C": temp,
        })
    if key == "PP3_Radiasi_BendaHitam":
        benda = ["Pelat Besi Hitam", "Pelat Aluminium Hitam", "Pelat Tembaga Hitam", "Pelat Akrilik Hitam", "Pelat Kayu Hitam"]
        waktu = ["0 menit", "10 menit", "20 menit", "30 menit", "40 menit"]
        irad = [840.0]*5 + [865.0]*5 + [890.0]*5 + [905.0]*5 + [910.0]*5
        tb = [
            30.0, 30.0, 30.2, 30.3, 30.3,
            37.5, 38.5, 39.3, 36.0, 35.8,
            41.3, 42.8, 43.5, 39.5, 37.9,
            43.6, 45.2, 46.1, 41.8, 39.4,
            44.8, 46.5, 47.4, 43.0, 40.5,
        ]
        ts = [30.2]*5 + [30.6]*5 + [31.0]*5 + [31.4]*5 + [31.6]*5
        return pd.DataFrame({
            "No": list(range(1, 26)),
            "Nama_Benda": benda * 5,
            "Waktu_Pengamatan": [w for w in waktu for _ in range(5)],
            "Intensitas_Radiasi_Wm2": irad,
            "Temp_Benda_C": tb,
            "Temp_Sekitar_C": ts,
        })
    if key == "PP3_Radiasi_SolarPV":
        return pd.DataFrame({
            "No": list(range(1, 9)),
            "Waktu_Pengamatan": ["09:30", "09:45", "10:00", "10:15", "10:30", "10:45", "11:00", "11:15"],
            "Temp_Sekitar_C": [28.5, 29.1, 29.8, 30.4, 31.0, 31.6, 32.1, 32.0],
            "Temp_Panel_C": [43.9, 46.1, 48.6, 50.7, 52.8, 54.5, 55.6, 54.6],
            "Iradiasi_Wm2": [640.0, 710.0, 785.0, 845.0, 910.0, 955.0, 980.0, 940.0],
            "Tegangan_V": [20.13, 19.92, 19.80, 19.66, 19.45, 19.41, 19.35, 19.44],
            "Arus_A": [2.06, 2.23, 2.48, 2.71, 2.92, 3.06, 3.21, 3.02],
        })
    return pd.DataFrame()


# ==============================================================================
# 3. FUNGSI PERHITUNGAN & GRAFIK UNTUK SETIAP MODUL
# ==============================================================================
def process_monitoring_umum(df: pd.DataFrame):
    out = df.copy()
    if "Suhu (°C)" in out.columns:
        out["Suhu (°F)"] = np.round(out["Suhu (°C)"] * 9.0 / 5.0 + 32.0, 3)
        out["Suhu (K)"] = np.round(out["Suhu (°C)"] + 273.15, 2)
    if "Tekanan (Pa)" in out.columns:
        out["Tekanan (kPa)"] = np.round(out["Tekanan (Pa)"] / 1000.0, 4)
        out["Tekanan (bar)"] = np.round(out["Tekanan (Pa)"] / 100000.0, 6)
    if "Arus Listrik (A)" in out.columns:
        out["Arus Listrik (mA)"] = np.round(out["Arus Listrik (A)"] * 1000.0, 2)
    if "Tegangan Listrik (V)" in out.columns:
        out["Tegangan Listrik (mV)"] = np.round(out["Tegangan Listrik (V)"] * 1000.0, 2)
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

    h_mano = pd.to_numeric(out["Venturi_h_m"], errors="coerce")
    q_ref = pd.to_numeric(out["Q_Orifice_m3s"], errors="coerce")
    temp_c = pd.to_numeric(out["Temp_Air_C"], errors="coerce") if "Temp_Air_C" in out.columns else pd.Series(27.0, index=out.index)

    dh_air = np.maximum(0.0, h_mano * (sg_mano - 1.0))
    q_teoritis = a2 * np.sqrt((2.0 * g * dh_air) / denom_geom)
    cd = safe_div(q_ref, q_teoritis)
    v2 = safe_div(q_ref, a2)

    re_list, rho_list = [], []
    for t_val, v_val in zip(temp_c, v2):
        rho, nu = water_properties(t_val)
        rho_list.append(rho)
        re_list.append((v_val * d2_m / nu) if (not pd.isna(v_val) and nu > 0) else np.nan)

    out["Head_Air_m"] = np.round(dh_air, 5)
    out["Q_Teoritis_m3s"] = np.round(q_teoritis, 6)
    out["Koefisien_Debit_Cd"] = np.round(cd, 4)
    out["Kecepatan_Throat_ms"] = np.round(v2, 4)
    out["Bilangan_Reynolds"] = np.round(re_list, 1)
    out["Densitas_Air_kgm3"] = np.round(rho_list, 2)
    return out


def calc_mf2_material(df: pd.DataFrame, temp_air_c: float) -> pd.DataFrame:
    out = df.copy()
    g = 9.81
    rho, nu = water_properties(temp_air_c)

    L = pd.to_numeric(out["Panjang_Pipa_m"], errors="coerce")
    D = pd.to_numeric(out["Diameter_Dalam_m"], errors="coerce")
    Q = pd.to_numeric(out["Debit_m3s"], errors="coerce")
    P1 = pd.to_numeric(out["P1_bar"], errors="coerce")
    P2 = pd.to_numeric(out["P2_bar"], errors="coerce")

    A = math.pi * (D ** 2) / 4.0
    V = safe_div(Q, A)
    dp_pa = np.maximum(0.0, (P1 - P2) * 1e5)
    hf = safe_div(dp_pa, rho * g)
    f_darcy = safe_div(hf * 2.0 * g * D, L * (V ** 2))
    Re = safe_div(V * D, nu)

    out["Kecepatan_ms"] = np.round(V, 4)
    out["Delta_P_Pa"] = np.round(dp_pa, 2)
    out["Head_Loss_Mayor_m"] = np.round(hf, 5)
    out["Faktor_Gesekan_f"] = np.round(f_darcy, 5)
    out["Bilangan_Reynolds"] = np.round(Re, 1)
    return out


def calc_mf2_katup(df: pd.DataFrame, d_katup_m: float, temp_air_c: float) -> pd.DataFrame:
    out = df.copy()
    g = 9.81
    rho, _ = water_properties(temp_air_c)
    A = math.pi * (d_katup_m ** 2) / 4.0

    Q = pd.to_numeric(out["Debit_m3s"], errors="coerce")
    P1 = pd.to_numeric(out["P1_bar"], errors="coerce")
    P2 = pd.to_numeric(out["P2_bar"], errors="coerce")

    V = safe_div(Q, A)
    dp_pa = np.maximum(0.0, (P1 - P2) * 1e5)
    hm = safe_div(dp_pa, rho * g)
    kl = safe_div(hm * 2.0 * g, V ** 2)

    out["Kecepatan_ms"] = np.round(V, 4)
    out["Delta_P_Pa"] = np.round(dp_pa, 2)
    out["Head_Loss_Minor_m"] = np.round(hm, 5)
    out["Koefisien_Rugi_KL"] = np.round(kl, 4)
    return out


def calc_mf3_fan_venturi(df: pd.DataFrame, d1_m: float, d2_m: float, cosphi: float) -> pd.DataFrame:
    out = df.copy()
    a2 = math.pi * (d2_m ** 2) / 4.0
    beta = d2_m / d1_m if d1_m > 0 else np.nan
    denom_geom = max(1e-12, 1.0 - beta ** 4) if not pd.isna(beta) else np.nan

    temp_c = pd.to_numeric(out["Temp_C"], errors="coerce")
    dp_fan_pa = np.maximum(0.0, pd.to_numeric(out["Delta_P_s43_kPa"], errors="coerce") * 1000.0)
    dp_ven_pa = np.maximum(0.0, pd.to_numeric(out["Delta_P_venturi_kPa"], errors="coerce") * 1000.0)
    V_volt = pd.to_numeric(out["Tegangan_V"], errors="coerce")
    I_amp = pd.to_numeric(out["Arus_A"], errors="coerce")

    rho = temp_c.apply(air_density)
    Q_udara = a2 * np.sqrt(safe_div(2.0 * dp_ven_pa, rho * denom_geom))
    P_udara = Q_udara * dp_fan_pa
    P_listrik = V_volt * I_amp * cosphi
    efisiensi = safe_div(P_udara, P_listrik) * 100.0

    out["Densitas_Udara_kgm3"] = np.round(rho, 4)
    out["Debit_Udara_m3s"] = np.round(Q_udara, 5)
    out["Daya_Udara_W"] = np.round(P_udara, 3)
    out["Daya_Input_W"] = np.round(P_listrik, 3)
    out["Efisiensi_Fan_persen"] = np.round(efisiensi, 2)
    return out


def calc_mf3_fan_pitot(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    temp_c = pd.to_numeric(out["Temp_C"], errors="coerce")
    dp_pitot_pa = np.maximum(0.0, pd.to_numeric(out["Delta_P_pitot_kPa"], errors="coerce") * 1000.0)
    rho = temp_c.apply(air_density)
    v_lokal = np.sqrt(safe_div(2.0 * dp_pitot_pa, rho))

    out["Densitas_Udara_kgm3"] = np.round(rho, 4)
    out["Kecepatan_Lokal_ms"] = np.round(v_lokal, 3)
    return out


def calc_mf4_saluran(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    g = 9.81

    vol_m3 = pd.to_numeric(out["Volume_Tangki_L"], errors="coerce") / 1000.0
    waktu_s = pd.to_numeric(out["Waktu_Isi_s"], errors="coerce")
    H = pd.to_numeric(out["Kenaikan_Air_H_m"], errors="coerce")
    B = pd.to_numeric(out["Lebar_B_m"], errors="coerce")
    alfa_deg = pd.to_numeric(out["Setengah_Sudut_alfa_deg"], errors="coerce")

    Q_aktual = safe_div(vol_m3, waktu_s)
    q_teoritis_list = []

    for jenis, b_val, a_val, h_val in zip(out["Jenis_Bendung"].astype(str), B, alfa_deg, H):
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

    out["Q_Aktual_m3s"] = np.round(Q_aktual, 6)
    out["Q_Teoritis_m3s"] = np.round(q_teoritis, 6)
    out["Koefisien_Debit_Cd"] = np.round(cd, 4)
    return out


def calc_pp1_konduksi(df: pd.DataFrame, diameter_m: float, jarak_dx_m: float) -> pd.DataFrame:
    out = df.copy()
    A = math.pi * (diameter_m ** 2) / 4.0

    T1 = pd.to_numeric(out["T1_C"], errors="coerce")
    T2 = pd.to_numeric(out["T2_C"], errors="coerce")
    V = pd.to_numeric(out["V_Volt"], errors="coerce")
    I = pd.to_numeric(out["I_Amp"], errors="coerce")

    Q_heater = V * I
    delta_T = T1 - T2
    q_flux = safe_div(Q_heater, A)
    k_termal = safe_div(Q_heater * jarak_dx_m, A * delta_T)
    R_termal = safe_div(delta_T, Q_heater)

    out["Daya_Heater_W"] = np.round(Q_heater, 2)
    out["Delta_T_C"] = np.round(delta_T, 2)
    out["Fluks_Kalor_Wm2"] = np.round(q_flux, 1)
    out["Konduktivitas_k_WmK"] = np.round(k_termal, 2)
    out["Resistansi_Termal_KW"] = np.round(R_termal, 4)
    return out


def calc_pp2_konveksi(df: pd.DataFrame, area_he_m2: float) -> pd.DataFrame:
    out = df.copy()
    m_dot_h = pd.to_numeric(out["Flow_Hot_GPM"], errors="coerce") * 6.309e-5 * 985.0
    m_dot_c = pd.to_numeric(out["Flow_Cold_GPM"], errors="coerce") * 6.309e-5 * 996.0
    cp = 4184.0

    Th1 = pd.to_numeric(out["Th1_C"], errors="coerce")
    Th2 = pd.to_numeric(out["Th2_C"], errors="coerce")
    Tc1 = pd.to_numeric(out["Tc1_C"], errors="coerce")
    Tc2 = pd.to_numeric(out["Tc2_C"], errors="coerce")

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

    out["Q_Hot_W"] = np.round(Q_hot, 2)
    out["Q_Cold_W"] = np.round(Q_cold, 2)
    out["LMTD_C"] = np.round(lmtd, 2)
    out["Koefisien_U_Wm2K"] = np.round(U_coeff, 2)
    out["Efektivitas_Termal_persen"] = np.round(efektivitas, 1)
    return out


def calc_pp3_intensitas(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["Intensitas_Radiasi_Wm2"] = pd.to_numeric(out["Intensitas_Radiasi_Wm2"], errors="coerce")
    out["Temp_Sekitar_C"] = pd.to_numeric(out["Temp_Sekitar_C"], errors="coerce")
    max_rad = out["Intensitas_Radiasi_Wm2"].max()
    out["Rasio_Terhadap_Maks_persen"] = np.round(safe_div(out["Intensitas_Radiasi_Wm2"], max_rad) * 100.0, 1)
    return out


def calc_pp3_bendahitam(df: pd.DataFrame, emisivitas: float) -> pd.DataFrame:
    out = df.copy()
    sigma = 5.67e-8
    Tb = pd.to_numeric(out["Temp_Benda_C"], errors="coerce")
    Ts = pd.to_numeric(out["Temp_Sekitar_C"], errors="coerce")
    I_rad = pd.to_numeric(out["Intensitas_Radiasi_Wm2"], errors="coerce")

    Tb_K = Tb + 273.15
    Ts_K = Ts + 273.15
    q_emisi = emisivitas * sigma * ((Tb_K ** 4) - (Ts_K ** 4))

    out["Delta_T_Permukaan_C"] = np.round(Tb - Ts, 2)
    out["Fluks_Emisi_Neto_Wm2"] = np.round(q_emisi, 2)
    out["Rasio_Emisi_Iradiasi_persen"] = np.round(safe_div(q_emisi, I_rad) * 100.0, 2)
    return out


def calc_pp3_solarpv(df: pd.DataFrame, luas_pv_m2: float) -> pd.DataFrame:
    out = df.copy()
    irad = pd.to_numeric(out["Iradiasi_Wm2"], errors="coerce")
    V = pd.to_numeric(out["Tegangan_V"], errors="coerce")
    I = pd.to_numeric(out["Arus_A"], errors="coerce")
    T_panel = pd.to_numeric(out["Temp_Panel_C"], errors="coerce")
    T_amb = pd.to_numeric(out["Temp_Sekitar_C"], errors="coerce")

    P_dc = V * I
    P_surya = irad * luas_pv_m2
    eff_pv = safe_div(P_dc, P_surya) * 100.0

    out["Daya_Output_DC_W"] = np.round(P_dc, 2)
    out["Daya_Surya_Masuk_W"] = np.round(P_surya, 2)
    out["Efisiensi_PV_persen"] = np.round(eff_pv, 2)
    out["Kenaikan_Suhu_Panel_C"] = np.round(T_panel - T_amb, 2)
    return out


# ==============================================================================
# 4. KONFIGURASI MODUL & PEMETAAN SHEET OTOMATIS
# ==============================================================================
MODULE_CONFIG = {
    "0. Monitoring Umum & Konversi Satuan": {
        "submodules": {
            "Sub-Modul A: Data Pengukuran Sensor (Data_Pengukuran)": {
                "default_sheet": "Data_Pengukuran",
                "text_cols": ["Waktu Aktual"],
                "required_cols": ["Suhu (°C)", "Tekanan (Pa)", "Arus Listrik (A)", "Tegangan Listrik (V)"],
            },
            "Sub-Modul B: Tabel Konversi Satuan Lengkap (konversi satuan)": {
                "default_sheet": "konversi satuan",
                "text_cols": ["Waktu Aktual"],
                "required_cols": ["Suhu (°C)", "Suhu (°F)", "Suhu (K)", "Tekanan (Pa)", "Tekanan (kPa)", "Tekanan (bar)"],
            },
        }
    },
    "MF1 - Pengukuran Laju Aliran (Venturi & Orifice)": {
        "submodules": {
            "Kalibrasi Venturimeter & Orifice": {
                "default_sheet": "MF1_Venturi",
                "text_cols": [],
                "required_cols": ["Kecepatan_Pompa_rpm", "Q_Orifice_m3s", "Venturi_h_m"],
            }
        }
    },
    "MF2 - Rugi-Rugi Aliran Pipa (Mayor & Minor)": {
        "submodules": {
            "Sub-Modul A: Rugi Mayor (Variasi Material Pipa)": {
                "default_sheet": "MF2_Rugi_Pipa_Material",
                "text_cols": ["Jenis_Pipa"],
                "required_cols": ["Jenis_Pipa", "Panjang_Pipa_m", "Diameter_Dalam_m", "Debit_m3s", "P1_bar", "P2_bar"],
            },
            "Sub-Modul B: Rugi Minor (Bukaan Katup)": {
                "default_sheet": "MF2_Rugi_Pipa_Katup",
                "text_cols": ["Jenis_Pipa"],
                "required_cols": ["Jenis_Pipa", "Bukaan_Katup_deg", "Debit_m3s", "P1_bar", "P2_bar"],
            },
        }
    },
    "MF3 - Karakteristik Fan Sentrifugal": {
        "submodules": {
            "Sub-Modul A: Kurva Karakteristik Fan (Venturi)": {
                "default_sheet": "MF3_Fan_Venturi",
                "text_cols": [],
                "required_cols": ["Temp_C", "Delta_P_s43_kPa", "Delta_P_venturi_kPa", "Putaran_rpm", "Tegangan_V", "Arus_A"],
            },
            "Sub-Modul B: Profil Kecepatan Aliran (Tabung Pitot)": {
                "default_sheet": "MF3_Fan_Pitot",
                "text_cols": ["Kondisi_Katup"],
                "required_cols": ["Temp_C", "Delta_P_pitot_kPa", "Putaran_rpm", "Y_Pitot_cm", "Kondisi_Katup"],
            },
        }
    },
    "MF4 - Pengukuran Aliran Saluran Terbuka": {
        "submodules": {
            "Kalibrasi Bendung Persegi & Segitiga (V-Notch)": {
                "default_sheet": "MF4_Saluran_Terbuka",
                "text_cols": ["Jenis_Bendung"],
                "required_cols": ["Jenis_Bendung", "Kenaikan_Air_H_m", "Volume_Tangki_L", "Waktu_Isi_s"],
            }
        }
    },
    "PP1 - Perpindahan Panas Konduksi": {
        "submodules": {
            "Konduksi Aksial Silinder Logam": {
                "default_sheet": "PP1_Konduksi",
                "text_cols": [],
                "required_cols": ["Waktu_menit", "T1_C", "T2_C", "V_Volt", "I_Amp"],
            }
        }
    },
    "PP2 - Perpindahan Panas Konveksi (Heat Exchanger)": {
        "submodules": {
            "Penukar Kalor Pipa Ganda (Double-Pipe HE)": {
                "default_sheet": "PP2_Konveksi_HE",
                "text_cols": ["Fluida_Panas"],
                "required_cols": ["Th1_C", "Th2_C", "Flow_Hot_GPM", "Tc1_C", "Tc2_C", "Flow_Cold_GPM"],
            }
        }
    },
    "PP3 - Perpindahan Panas Radiasi & Surya": {
        "submodules": {
            "Sub-Modul A: Distribusi Intensitas Radiasi Lokasi": {
                "default_sheet": "PP3_Radiasi_Intensitas",
                "text_cols": ["Titik_Lokasi", "Waktu_Pengamatan"],
                "required_cols": ["Titik_Lokasi", "Waktu_Pengamatan", "Intensitas_Radiasi_Wm2", "Temp_Sekitar_C"],
            },
            "Sub-Modul B: Penyerapan & Emisi Benda Hitam": {
                "default_sheet": "PP3_Radiasi_BendaHitam",
                "text_cols": ["Nama_Benda", "Waktu_Pengamatan"],
                "required_cols": ["Nama_Benda", "Waktu_Pengamatan", "Intensitas_Radiasi_Wm2", "Temp_Benda_C", "Temp_Sekitar_C"],
            },
            "Sub-Modul C: Karakteristik Panel Surya (Solar PV)": {
                "default_sheet": "PP3_Radiasi_SolarPV",
                "text_cols": ["Waktu_Pengamatan"],
                "required_cols": ["Waktu_Pengamatan", "Temp_Sekitar_C", "Temp_Panel_C", "Iradiasi_Wm2", "Tegangan_V", "Arus_A"],
            },
        }
    },
}


# ==============================================================================
# 5. ANTARMUKA PENGGUNA (SIDEBAR & HEADER)
# ==============================================================================
if "gsheet_cache" not in st.session_state:
    st.session_state["gsheet_cache"] = {}
if "gsheet_url_input" not in st.session_state:
    st.session_state["gsheet_url_input"] = DEFAULT_GSHEET_URL

st.title("📟 Smart Measurement System — Platform Praktikum & Pengukuran")
st.caption("Dashboard analisis eksperimen Mekanika Fluida, Perpindahan Panas, dan Instrumentasi Terpadu.")
st.caption("Dibuat oleh Althaaf Ar Rachman dan Muhammad Bima At-Taki.")

with st.sidebar:
    st.header("🧭 Navigasi Modul")
    selected_module = st.selectbox("Pilih Modul Praktikum", list(MODULE_CONFIG.keys()))
    submodules_dict = MODULE_CONFIG[selected_module]["submodules"]
    selected_submodule = st.selectbox("Pilih Sub-Modul / Pengujian", list(submodules_dict.keys()))
    sub_cfg = submodules_dict[selected_submodule]

    st.markdown("---")
    st.subheader("🔗 Tautan Database Online")
    direct_url = build_direct_gsheet_url(st.session_state["gsheet_url_input"])
    st.link_button("🌐 Buka Google Spreadsheet", direct_url, use_container_width=True)
    st.caption(f"Tab sheet yang sesuai modul ini: **`{sub_cfg['default_sheet']}`**")

    st.markdown("---")
    st.subheader("⚙️ Parameter Konstanta Alat")
    if "MF1" in selected_module:
        d1_mm = st.number_input("Diameter Pipa Inlet D1 (mm)", min_value=5.0, max_value=200.0, value=26.0, step=0.5)
        d2_mm = st.number_input("Diameter Throat Venturi D2 (mm)", min_value=2.0, max_value=150.0, value=16.0, step=0.5)
        sg_mano = st.number_input("Specific Gravity Fluida Manometer", min_value=1.05, max_value=15.0, value=1.75, step=0.05)
    elif "MF2" in selected_module:
        temp_air_mf2 = st.number_input("Suhu Air Fluida (°C)", min_value=10.0, max_value=60.0, value=27.0, step=0.5)
        d_katup_mm = st.number_input("Diameter Pipa Katup (mm)", min_value=5.0, max_value=200.0, value=25.4, step=0.5)
    elif "MF3" in selected_module:
        d1_fan_mm = st.number_input("Diameter Saluran Masuk D1 (mm)", min_value=20.0, max_value=500.0, value=100.0, step=5.0)
        d2_fan_mm = st.number_input("Diameter Throat Venturi Fan D2 (mm)", min_value=10.0, max_value=300.0, value=60.0, step=2.0)
        cosphi_fan = st.number_input("Faktor Daya Motor (cos φ)", min_value=0.1, max_value=1.0, value=0.85, step=0.05)
    elif "PP1" in selected_module:
        d_batang_mm = st.number_input("Diameter Spesimen Silinder (mm)", min_value=5.0, max_value=100.0, value=25.0, step=1.0)
        dx_mm = st.number_input("Jarak Antar Termokopel Δx (mm)", min_value=5.0, max_value=200.0, value=30.0, step=5.0)
    elif "PP2" in selected_module:
        area_he_m2 = st.number_input("Luas Perpindahan Kalor Efektif A (m²)", min_value=0.005, max_value=5.0, value=0.045, step=0.005, format="%.4f")
    elif "PP3" in selected_module:
        emisivitas_bh = st.number_input("Emisivitas Permukaan Benda Hitam (ε)", min_value=0.1, max_value=1.0, value=0.95, step=0.01)
        luas_pv_m2 = st.number_input("Luas Permukaan Panel Surya (m²)", min_value=0.01, max_value=10.0, value=0.25, step=0.01)


# ==============================================================================
# 6. PANEL PEMILIHAN METODE INPUT DATA (OTOMATIS SINKRON PER MODUL)
# ==============================================================================
st.subheader("1. Metode Input Data Pengukuran")
input_method = st.radio(
    "Pilih sumber data eksperimen:",
    [
        "Data Bawaan Jobsheet (Preset)",
        "Google Spreadsheet (Online / Real-Time)",
        "Unggah File CSV / Excel",
        "Input Manual / Edit Tabel Langsung",
    ],
    horizontal=True,
)

active_df = pd.DataFrame()
default_sheet = sub_cfg["default_sheet"]
text_cols = sub_cfg["text_cols"]

if input_method == "Data Bawaan Jobsheet (Preset)":
    active_df = get_builtin_data(default_sheet)
    st.info(f"Menggunakan dataset standar praktikum untuk **{default_sheet}** ({len(active_df)} baris data).")

elif input_method == "Google Spreadsheet (Online / Real-Time)":
    col_url, col_btn_open = st.columns([4, 1.4])
    with col_url:
        gsheet_url = st.text_input(
            "Link atau ID Google Spreadsheet",
            value=st.session_state["gsheet_url_input"],
            key="gsheet_url_widget",
            help="Tempel link Google Spreadsheet (pastikan akses berbagi diatur ke 'Siapa saja yang memiliki link dapat melihat').",
        )
        st.session_state["gsheet_url_input"] = gsheet_url
    with col_btn_open:
        st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        st.link_button("🔗 Buka Web Sheet", build_direct_gsheet_url(gsheet_url), use_container_width=True)

    sheet_select_key = f"sheet_selector_{selected_module}_{selected_submodule}"
    if sheet_select_key not in st.session_state:
        st.session_state[sheet_select_key] = default_sheet

    col_sheet, col_custom, col_load = st.columns([2.2, 1.8, 1.4])
    with col_sheet:
        selected_tab = st.selectbox(
            "Pilih Tab Sheet (Otomatis sesuai modul)",
            options=ALL_GSHEET_TABS,
            key=sheet_select_key,
        )
    with col_custom:
        custom_tab = st.text_input(
            "Atau ketik nama tab kustom (opsional)",
            value="",
            placeholder=f"Default: {selected_tab}",
            key=f"custom_tab_{selected_module}_{selected_submodule}",
        )
    target_sheet = custom_tab.strip() if custom_tab.strip() else selected_tab

    with col_load:
        st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        load_clicked = st.button("🔄 Muat / Segarkan Data", type="primary", use_container_width=True)

    cache_key = (extract_gsheet_id(gsheet_url), target_sheet)

    if load_clicked or cache_key not in st.session_state["gsheet_cache"]:
        try:
            with st.spinner(f"Mengambil & memvalidasi tab '{target_sheet}' dari Google Spreadsheet..."):
                fetched_df = load_google_sheet(gsheet_url, target_sheet, text_cols=text_cols)
                st.session_state["gsheet_cache"][cache_key] = fetched_df
            st.success(f"Berhasil memuat **{len(fetched_df)} baris** dari sheet **`{target_sheet}`**.")
        except Exception as exc:
            st.error(f"Gagal memuat data dari Google Spreadsheet: {exc}")

    active_df = st.session_state["gsheet_cache"].get(cache_key, pd.DataFrame())

    is_valid_cols, val_msg = validate_required_columns(active_df, sub_cfg["required_cols"], default_sheet)
    if not active_df.empty and not is_valid_cols:
        st.warning(val_msg)
        if target_sheet != default_sheet:
            if st.button(f"⚡ Muat Tab yang Sesuai ({default_sheet})", key=f"fix_tab_{selected_submodule}"):
                st.session_state[sheet_select_key] = default_sheet
                st.rerun()

elif input_method == "Unggah File CSV / Excel":
    uploaded = st.file_uploader("Unggah file data (.csv atau .xlsx)", type=["csv", "xlsx"])
    if uploaded is not None:
        try:
            if uploaded.name.lower().endswith(".csv"):
                raw_up = pd.read_csv(uploaded, dtype=str)
            else:
                xls = pd.ExcelFile(uploaded)
                chosen_xl_sheet = st.selectbox("Pilih Sheet Excel", xls.sheet_names)
                raw_up = pd.read_excel(xls, sheet_name=chosen_xl_sheet, dtype=str)
            active_df = sanitize_numeric_columns(raw_up, text_cols=text_cols)
            st.success(f"File **{uploaded.name}** berhasil dimuat ({len(active_df)} baris).")
        except Exception as exc:
            st.error(f"Gagal membaca file: {exc}")
    else:
        st.info("Unggah file CSV atau Excel untuk memulai perhitungan.")

else:
    base_manual = get_builtin_data(default_sheet).head(6)
    st.caption("Ubah angka langsung pada sel tabel atau tambah baris baru di bagian bawah:")
    edited = st.data_editor(base_manual, num_rows="dynamic", use_container_width=True, key=f"editor_{default_sheet}")
    active_df = sanitize_numeric_columns(edited, text_cols=text_cols)


# ==============================================================================
# 7. PENGOLAHAN DATA, METRIK RINGKASAN & VISUALISASI GRAFIK INTERAKTIF
# ==============================================================================
st.markdown("---")
st.subheader("2. Hasil Pengolahan Data & Visualisasi Grafik")

is_valid, err_msg = validate_required_columns(active_df, sub_cfg["required_cols"], default_sheet)
if not is_valid:
    st.info(err_msg)
    st.stop()

try:
    if selected_module == "0. Monitoring Umum & Konversi Satuan":
        res_df = process_monitoring_umum(active_df)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Jumlah Sampel", f"{len(res_df)} data")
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
                fig1 = px.line(res_df, x=x_col, y=unit_suhu, markers=True, title=f"Tren {unit_suhu}")
                fig1.update_layout(height=400)
                st.plotly_chart(fig1, use_container_width=True)
        with col_g2:
            unit_daya = st.selectbox("Satuan Grafik Daya & Listrik", ["Daya Listrik (W)", "Daya Listrik (kW)", "Tegangan Listrik (V)", "Arus Listrik (A)"])
            if unit_daya in res_df.columns:
                fig2 = px.line(res_df, x=x_col, y=unit_daya, markers=True, title=f"Tren {unit_daya}", color_discrete_sequence=["#ef4444"])
                fig2.update_layout(height=400)
                st.plotly_chart(fig2, use_container_width=True)

    elif "MF1" in selected_module:
        res_df = calc_mf1_venturi(active_df, d1_mm / 1000.0, d2_mm / 1000.0, sg_mano)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Debit Maksimum", f"{res_df['Q_Orifice_m3s'].max()*1000:.3f} L/s")
        c2.metric("Cd Rata-rata", f"{res_df['Koefisien_Debit_Cd'].mean():.4f}")
        c3.metric("Head Venturi Maks", f"{res_df['Venturi_h_m'].max():.3f} m")
        c4.metric("Reynolds Maks", f"{res_df['Bilangan_Reynolds'].max():,.0f}")

        col_g1, col_g2 = st.columns(2)
        with col_g1:
            fig1 = go.Figure()
            fig1.add_trace(go.Scatter(x=res_df["Kecepatan_Pompa_rpm"], y=res_df["Q_Orifice_m3s"] * 1000, mode="lines+markers", name="Q Orifice (L/s)"))
            fig1.add_trace(go.Scatter(x=res_df["Kecepatan_Pompa_rpm"], y=res_df["Q_Teoritis_m3s"] * 1000, mode="lines+markers", name="Q Teoritis Venturi (L/s)"))
            fig1.update_layout(title="Debit Aliran vs Kecepatan Pompa (RPM)", xaxis_title="Kecepatan Pompa (rpm)", yaxis_title="Debit (L/s)", height=400)
            st.plotly_chart(fig1, use_container_width=True)
        with col_g2:
            fig2 = px.line(res_df, x="Bilangan_Reynolds", y="Koefisien_Debit_Cd", markers=True, title="Koefisien Debit (Cd) vs Bilangan Reynolds")
            fig2.update_layout(height=400)
            st.plotly_chart(fig2, use_container_width=True)

    elif "MF2" in selected_module and "Sub-Modul A" in selected_submodule:
        res_df = calc_mf2_material(active_df, temp_air_mf2)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Head Loss Maks", f"{res_df['Head_Loss_Mayor_m'].max():.4f} m")
        c2.metric("Faktor Gesekan f Rata-rata", f"{res_df['Faktor_Gesekan_f'].mean():.5f}")
        c3.metric("Kecepatan Maks", f"{res_df['Kecepatan_ms'].max():.2f} m/s")
        c4.metric("Reynolds Maks", f"{res_df['Bilangan_Reynolds'].max():,.0f}")

        col_g1, col_g2 = st.columns(2)
        with col_g1:
            fig1 = px.line(res_df, x="Debit_m3s", y="Head_Loss_Mayor_m", color="Jenis_Pipa", markers=True, title="Head Loss Mayor (hf) vs Debit Aliran")
            fig1.update_layout(height=400)
            st.plotly_chart(fig1, use_container_width=True)
        with col_g2:
            fig2 = px.line(res_df, x="Bilangan_Reynolds", y="Faktor_Gesekan_f", color="Jenis_Pipa", markers=True, title="Faktor Gesekan Darcy (f) vs Reynolds")
            fig2.update_layout(height=400)
            st.plotly_chart(fig2, use_container_width=True)

    elif "MF2" in selected_module and "Sub-Modul B" in selected_submodule:
        res_df = calc_mf2_katup(active_df, d_katup_mm / 1000.0, temp_air_mf2)

        c1, c2, c3 = st.columns(3)
        c1.metric("Head Loss Minor Maks", f"{res_df['Head_Loss_Minor_m'].max():.4f} m")
        c2.metric("Koefisien KL Maks", f"{res_df['Koefisien_Rugi_KL'].max():.3f}")
        c3.metric("Koefisien KL Min", f"{res_df['Koefisien_Rugi_KL'].min():.3f}")

        col_g1, col_g2 = st.columns(2)
        with col_g1:
            fig1 = px.line(res_df, x="Bukaan_Katup_deg", y="Koefisien_Rugi_KL", color="Jenis_Pipa", markers=True, title="Koefisien Rugi Minor (KL) vs Bukaan Katup")
            fig1.update_layout(height=400)
            st.plotly_chart(fig1, use_container_width=True)
        with col_g2:
            fig2 = px.line(res_df, x="Bukaan_Katup_deg", y="Head_Loss_Minor_m", color="Jenis_Pipa", markers=True, title="Head Loss Minor (hm) vs Bukaan Katup")
            fig2.update_layout(height=400)
            st.plotly_chart(fig2, use_container_width=True)

    elif "MF3" in selected_module and "Sub-Modul A" in selected_submodule:
        res_df = calc_mf3_fan_venturi(active_df, d1_fan_mm / 1000.0, d2_fan_mm / 1000.0, cosphi_fan)
        res_df["Putaran_Label"] = res_df["Putaran_rpm"].apply(lambda x: f"{int(x)} rpm" if not pd.isna(x) else "-")

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Debit Udara Maks", f"{res_df['Debit_Udara_m3s'].max():.4f} m³/s")
        c2.metric("Kenaikan Tekanan Maks", f"{res_df['Delta_P_s43_kPa'].max():.4f} kPa")
        c3.metric("Daya Udara Maks", f"{res_df['Daya_Udara_W'].max():.2f} W")
        c4.metric("Efisiensi Fan Maks", f"{res_df['Efisiensi_Fan_persen'].max():.2f} %")

        col_g1, col_g2 = st.columns(2)
        with col_g1:
            fig1 = px.line(
                res_df.sort_values(["Putaran_rpm", "Debit_Udara_m3s"]),
                x="Debit_Udara_m3s",
                y="Delta_P_s43_kPa",
                color="Putaran_Label",
                markers=True,
                title="Kurva Karakteristik Fan: ΔP Statis vs Debit Udara",
            )
            fig1.update_layout(height=400)
            st.plotly_chart(fig1, use_container_width=True)
        with col_g2:
            fig2 = px.line(
                res_df.sort_values(["Putaran_rpm", "Debit_Udara_m3s"]),
                x="Debit_Udara_m3s",
                y="Efisiensi_Fan_persen",
                color="Putaran_Label",
                markers=True,
                title="Efisiensi Fan (%) vs Debit Udara",
            )
            fig2.update_layout(height=400)
            st.plotly_chart(fig2, use_container_width=True)

    elif "MF3" in selected_module and "Sub-Modul B" in selected_submodule:
        res_df = calc_mf3_fan_pitot(active_df)
        res_df["Seri_Pengujian"] = (
            res_df["Putaran_rpm"].apply(lambda x: f"{int(x)} rpm" if not pd.isna(x) else "-")
            + " ("
            + res_df["Kondisi_Katup"].astype(str)
            + ")"
        )

        c1, c2, c3 = st.columns(3)
        c1.metric("Kecepatan Aliran Maks", f"{res_df['Kecepatan_Lokal_ms'].max():.2f} m/s")
        c2.metric("Kecepatan Rata-rata", f"{res_df['Kecepatan_Lokal_ms'].mean():.2f} m/s")
        c3.metric("Densitas Udara Rata-rata", f"{res_df['Densitas_Udara_kgm3'].mean():.4f} kg/m³")

        fig1 = px.line(
            res_df.sort_values(["Seri_Pengujian", "Y_Pitot_cm"]),
            x="Y_Pitot_cm",
            y="Kecepatan_Lokal_ms",
            color="Seri_Pengujian",
            markers=True,
            title="Profil Distribusi Kecepatan Udara Melintang Saluran (Tabung Pitot)",
        )
        fig1.update_layout(height=420)
        st.plotly_chart(fig1, use_container_width=True)

    elif "MF4" in selected_module:
        res_df = calc_mf4_saluran(active_df)

        c1, c2, c3 = st.columns(3)
        c1.metric("Q Aktual Maks", f"{res_df['Q_Aktual_m3s'].max()*1000:.3f} L/s")
        c2.metric("Cd Rata-rata", f"{res_df['Koefisien_Debit_Cd'].mean():.4f}")
        c3.metric("Tinggi Air H Maks", f"{res_df['Kenaikan_Air_H_m'].max()*100:.2f} cm")

        col_g1, col_g2 = st.columns(2)
        with col_g1:
            fig1 = px.line(
                res_df.sort_values(["Jenis_Bendung", "Kenaikan_Air_H_m"]),
                x="Kenaikan_Air_H_m",
                y="Q_Aktual_m3s",
                color="Jenis_Bendung",
                markers=True,
                title="Kurva Kalibrasi Bendung: Q Aktual vs Tinggi Muka Air (H)",
            )
            fig1.update_layout(height=400)
            st.plotly_chart(fig1, use_container_width=True)
        with col_g2:
            fig2 = px.line(
                res_df.sort_values(["Jenis_Bendung", "Kenaikan_Air_H_m"]),
                x="Kenaikan_Air_H_m",
                y="Koefisien_Debit_Cd",
                color="Jenis_Bendung",
                markers=True,
                title="Koefisien Debit (Cd) vs Tinggi Muka Air (H)",
            )
            fig2.update_layout(height=400)
            st.plotly_chart(fig2, use_container_width=True)

    elif "PP1" in selected_module:
        res_df = calc_pp1_konduksi(active_df, d_batang_mm / 1000.0, dx_mm / 1000.0)
        steady_k = res_df["Konduktivitas_k_WmK"].tail(5).mean()

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Daya Heater Rata-rata", f"{res_df['Daya_Heater_W'].mean():.2f} W")
        c2.metric("ΔT Maksimum", f"{res_df['Delta_T_C'].max():.2f} °C")
        c3.metric("Fluks Kalor Rata-rata", f"{res_df['Fluks_Kalor_Wm2'].mean():,.1f} W/m²")
        c4.metric("Konduktivitas k (Steady)", f"{steady_k:.2f} W/m·K")

        col_g1, col_g2 = st.columns(2)
        with col_g1:
            fig1 = go.Figure()
            fig1.add_trace(go.Scatter(x=res_df["Waktu_menit"], y=res_df["T1_C"], mode="lines+markers", name="Suhu T1 (°C)"))
            fig1.add_trace(go.Scatter(x=res_df["Waktu_menit"], y=res_df["T2_C"], mode="lines+markers", name="Suhu T2 (°C)"))
            fig1.update_layout(title="Profil Pemanasan Spesimen (T1 & T2 vs Waktu)", xaxis_title="Waktu (menit)", yaxis_title="Suhu (°C)", height=400)
            st.plotly_chart(fig1, use_container_width=True)
        with col_g2:
            fig2 = px.line(res_df, x="Waktu_menit", y="Konduktivitas_k_WmK", markers=True, title="Konduktivitas Termal Tampak (k) vs Waktu")
            fig2.update_layout(height=400)
            st.plotly_chart(fig2, use_container_width=True)

    elif "PP2" in selected_module:
        res_df = calc_pp2_konveksi(active_df, area_he_m2)
        x_idx = res_df["No"] if "No" in res_df.columns else np.arange(1, len(res_df) + 1)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Q Panas Rata-rata", f"{res_df['Q_Hot_W'].mean():.1f} W")
        c2.metric("Q Dingin Rata-rata", f"{res_df['Q_Cold_W'].mean():.1f} W")
        c3.metric("LMTD Rata-rata", f"{res_df['LMTD_C'].mean():.2f} °C")
        c4.metric("Koefisien U Rata-rata", f"{res_df['Koefisien_U_Wm2K'].mean():.1f} W/m²·K")

        col_g1, col_g2 = st.columns(2)
        with col_g1:
            fig1 = go.Figure()
            fig1.add_trace(go.Scatter(x=x_idx, y=res_df["Th1_C"], mode="lines+markers", name="Th1 Masuk (°C)"))
            fig1.add_trace(go.Scatter(x=x_idx, y=res_df["Th2_C"], mode="lines+markers", name="Th2 Keluar (°C)"))
            fig1.add_trace(go.Scatter(x=x_idx, y=res_df["Tc1_C"], mode="lines+markers", name="Tc1 Masuk (°C)"))
            fig1.add_trace(go.Scatter(x=x_idx, y=res_df["Tc2_C"], mode="lines+markers", name="Tc2 Keluar (°C)"))
            fig1.update_layout(title="Profil Suhu Fluida Panas & Dingin", xaxis_title="Sampel Ke-", yaxis_title="Suhu (°C)", height=400)
            st.plotly_chart(fig1, use_container_width=True)
        with col_g2:
            fig2 = px.line(res_df, x=x_idx, y="Koefisien_U_Wm2K", markers=True, title="Koefisien Perpindahan Panas Menyeluruh (U)")
            fig2.update_layout(xaxis_title="Sampel Ke-", height=400)
            st.plotly_chart(fig2, use_container_width=True)

    elif "PP3" in selected_module and "Sub-Modul A" in selected_submodule:
        res_df = calc_pp3_intensitas(active_df)

        c1, c2, c3 = st.columns(3)
        c1.metric("Intensitas Tertinggi", f"{res_df['Intensitas_Radiasi_Wm2'].max():.1f} W/m²")
        c2.metric("Intensitas Terendah", f"{res_df['Intensitas_Radiasi_Wm2'].min():.1f} W/m²")
        c3.metric("Suhu Lingkungan Rata-rata", f"{res_df['Temp_Sekitar_C'].mean():.2f} °C")

        col_g1, col_g2 = st.columns(2)
        with col_g1:
            fig1 = px.line(res_df, x="Waktu_Pengamatan", y="Intensitas_Radiasi_Wm2", color="Titik_Lokasi", markers=True, title="Intensitas Radiasi Matahari per Lokasi")
            fig1.update_layout(height=400)
            st.plotly_chart(fig1, use_container_width=True)
        with col_g2:
            avg_loc = res_df.groupby("Titik_Lokasi", as_index=False)["Intensitas_Radiasi_Wm2"].mean()
            fig2 = px.bar(avg_loc, x="Titik_Lokasi", y="Intensitas_Radiasi_Wm2", color="Titik_Lokasi", title="Rata-rata Intensitas Radiasi per Titik")
            fig2.update_layout(showlegend=False, height=400)
            st.plotly_chart(fig2, use_container_width=True)

    elif "PP3" in selected_module and "Sub-Modul B" in selected_submodule:
        res_df = calc_pp3_bendahitam(active_df, emisivitas_bh)
        res_df["Menit_Sort"] = res_df["Waktu_Pengamatan"].astype(str).str.extract(r"(\d+\.?\d*)")[0].astype(float)
        res_df = res_df.sort_values(["Menit_Sort", "Nama_Benda"]).reset_index(drop=True)

        c1, c2, c3 = st.columns(3)
        c1.metric("Suhu Benda Maksimum", f"{res_df['Temp_Benda_C'].max():.1f} °C")
        c2.metric("ΔT Permukaan Maks", f"{res_df['Delta_T_Permukaan_C'].max():.1f} °C")
        c3.metric("Fluks Emisi Neto Maks", f"{res_df['Fluks_Emisi_Neto_Wm2'].max():.2f} W/m²")

        col_g1, col_g2 = st.columns(2)
        with col_g1:
            fig1 = px.line(res_df, x="Waktu_Pengamatan", y="Temp_Benda_C", color="Nama_Benda", markers=True, title="Kenaikan Suhu Spesimen Benda Hitam vs Waktu")
            fig1.update_layout(height=400)
            st.plotly_chart(fig1, use_container_width=True)
        with col_g2:
            fig2 = px.line(res_df, x="Waktu_Pengamatan", y="Fluks_Emisi_Neto_Wm2", color="Nama_Benda", markers=True, title="Fluks Emisi Termal Neto (Stefan-Boltzmann)")
            fig2.update_layout(height=400)
            st.plotly_chart(fig2, use_container_width=True)

    elif "PP3" in selected_module and "Sub-Modul C" in selected_submodule:
        res_df = calc_pp3_solarpv(active_df, luas_pv_m2)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Daya Output DC Maks", f"{res_df['Daya_Output_DC_W'].max():.2f} W")
        c2.metric("Efisiensi PV Rata-rata", f"{res_df['Efisiensi_PV_persen'].mean():.2f} %")
        c3.metric("Iradiasi Maksimum", f"{res_df['Iradiasi_Wm2'].max():.1f} W/m²")
        c4.metric("Suhu Panel Maks", f"{res_df['Temp_Panel_C'].max():.1f} °C")

        col_g1, col_g2 = st.columns(2)
        with col_g1:
            fig1 = px.line(res_df, x="Waktu_Pengamatan", y="Daya_Output_DC_W", markers=True, title="Daya Listrik DC Panel Surya vs Waktu")
            fig1.update_layout(height=400)
            st.plotly_chart(fig1, use_container_width=True)
        with col_g2:
            fig2 = px.scatter(res_df, x="Iradiasi_Wm2", y="Efisiensi_PV_persen", size="Temp_Panel_C", color="Temp_Panel_C", title="Efisiensi PV (%) terhadap Iradiasi & Suhu Panel")
            fig2.update_layout(height=400)
            st.plotly_chart(fig2, use_container_width=True)

    st.subheader("3. Tabel Hasil Perhitungan Lengkap")
    st.dataframe(res_df, use_container_width=True, hide_index=True)

    csv_export = res_df.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="⬇️ Unduh Hasil Analisis (CSV)",
        data=csv_export,
        file_name=f"hasil_{default_sheet}.csv",
        mime="text/csv",
    )

except Exception as e:
    st.error(f"Terjadi kendala saat memproses data atau grafik: {e}")

st.markdown("---")
st.markdown(
    """<div style="text-align:center;padding:8px 0;color:#64748b;">
    <div>Smart Measurement System — Laboratorium Teknik</div>
    <div style="font-weight:600;">Dibuat oleh Althaaf Ar Rachman dan Muhammad Bima At-Taki</div>
    </div>""",
    unsafe_allow_html=True,
)