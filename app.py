import re
import urllib.parse

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Smart Measurement System",
    page_icon="📟",
    layout="wide",
)

DEFAULT_SHEET_URL = (
    "https://docs.google.com/spreadsheets/d/"
    "1WtZzNoRbFieGRijHyLtDKBjFnxPu56XXmb1_nt034dA/edit?usp=drivesdk"
)

CONFIG = {
    "Suhu": {
        "icon": "🌡️",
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
        "icon": "🧭",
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
        "icon": "🔌",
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
        "icon": "⚡",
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
        "icon": "📈",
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

    # Konversi kolom numerik secara aman (termasuk jika ada koma desimal)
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


st.title("📟 Smart Measurement System")
st.caption("Dashboard pembacaan database pengukuran, konversi satuan, tabel, dan grafik berbasis Google Spreadsheet.")
st.caption("Dibuat oleh Althaaf Ar Rachman dan Muhammad Bima At-Taki.")

# Bagian koneksi database Google Spreadsheet
with st.container(border=True):
    st.subheader("🔗 Koneksi Database Google Spreadsheet")
    col_url, col_sheet, col_btn = st.columns([3, 1.3, 1], vertical_alignment="bottom")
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
        if st.button("🔄 Segarkan Data", use_container_width=True):
            st.cache_data.clear()
            st.rerun()

# Memuat data dari spreadsheet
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
        "**Siapa saja yang memiliki link (Anyone with the link) → Pelihat (Viewer)**."
    )
    st.stop()

if raw_df is None or raw_df.empty:
    st.warning("Spreadsheet berhasil diakses, tetapi belum ada baris data pada sheet yang dipilih.")
    st.stop()

# 1. Pilih variabel pengukuran
st.subheader("1. Pilih variabel pengukuran")
cols = st.columns(5)
variable_names = list(CONFIG.keys())
if "variable" not in st.session_state:
    st.session_state.variable = "Suhu"

for col, name in zip(cols, variable_names):
    cfg = CONFIG[name]
    is_selected = st.session_state.variable == name
    border_color = "#2563eb" if is_selected else "#d7dee8"
    bg_color = "#eff6ff" if is_selected else "#f8fafc"
    with col:
        st.markdown(
            f"""
            <div style="border:2px solid {border_color};border-radius:14px;padding:14px;
                        min-height:130px;text-align:center;background:{bg_color};color:#172033">
                <div style="font-size:34px">{cfg['icon']}</div>
                <div style="font-weight:700">{name}</div>
                <div style="font-size:12px;color:#5b6575;margin-top:6px">{cfg['description']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button(f"Pilih {name}", key=f"select_{name}", use_container_width=True):
            st.session_state.variable = name
            st.rerun()

variable = st.session_state.variable
cfg = CONFIG[variable]

st.markdown("---")
left, right = st.columns([1, 2], gap="large")

total_rows = len(raw_df)

with left:
    st.subheader("2. Pengaturan tampilan & satuan")
    st.markdown(f"### {cfg['icon']} {variable}")
    st.write(f"**Satuan sumber:** {cfg['source_unit']}")
    target_unit = st.selectbox("Satuan keluaran", cfg["units"], key=f"unit_{variable}")

    if total_rows > 1:
        row_range = st.slider(
            "Rentang baris data (No)",
            min_value=1,
            max_value=total_rows,
            value=(1, total_rows),
        )
    else:
        row_range = (1, 1)

    x_axis_option = st.selectbox(
        "Sumbu-X Grafik",
        options=["Waktu Aktual", "Waktu Kumulatif (detik)", "No"],
        index=0,
    )

with right:
    st.subheader("3. Informasi sumber database")
    mode_desc = (
        "Nilai diambil dari sheet <b>Data_Pengukuran</b> dan dikonversi otomatis oleh aplikasi."
        if sheet_source == "Data_Pengukuran"
        else "Nilai konversi diambil langsung dari rumus pada sheet <b>konversi satuan</b>."
    )
    st.markdown(
        f"""
        <div style="display:flex;gap:18px;align-items:center;border:1px solid #d7dee8;
                    border-radius:16px;padding:20px;background:#f8fafc;color:#172033">
          <div style="font-size:76px">{cfg['icon']}</div>
          <div>
            <div style="font-size:23px;font-weight:750">{variable}</div>
            <div style="margin-top:6px">{cfg['description']}</div>
            <div style="margin-top:8px;font-size:13px;color:#5b6575">
              Sumber sheet: <b>{sheet_source}</b> • Total rekaman: <b>{total_rows} baris</b> •
              Satuan sumber: <b>{cfg['source_unit']}</b> → Keluaran: <b>{target_unit}</b>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.info(
        f"Alur kerja: hubungkan link Google Spreadsheet → pilih variabel pengukuran → "
        f"tentukan satuan keluaran → analisis statistik, grafik, dan tabel. {mode_desc}"
    )

# Filter baris sesuai slider
filtered_df = raw_df.iloc[row_range[0] - 1 : row_range[1]].copy()

source_col = cfg["source_col"]
target_col = cfg["unit_cols"][target_unit]

if source_col not in filtered_df.columns:
    st.error(f"Kolom '{source_col}' tidak ditemukan pada sheet '{sheet_source}'.")
    st.stop()

raw_values = filtered_df[source_col]
if sheet_source == "konversi satuan" and target_col in filtered_df.columns:
    converted_values = filtered_df[target_col]
else:
    converted_values = convert_series(raw_values, variable, target_unit)

result_df = pd.DataFrame({
    "No": filtered_df["No"].astype(int),
    "Waktu Aktual": filtered_df["Waktu Aktual"] if "Waktu Aktual" in filtered_df.columns else "-",
    "Interval Waktu (detik)": filtered_df["Interval Waktu (detik)"],
    "Waktu Kumulatif (detik)": filtered_df["Waktu Kumulatif (detik)"],
    "Variabel": variable,
    "Nilai Asli": raw_values,
    "Satuan Asli": cfg["source_unit"],
    "Nilai Konversi": converted_values.round(6),
    "Satuan Keluaran": target_unit,
})

valid_df = result_df.dropna(subset=["Nilai Konversi"]).copy()

st.markdown("---")
st.subheader("4. Ringkasan hasil pengukuran")
if valid_df.empty:
    st.warning("Tidak ada nilai numerik yang valid pada kolom variabel yang dipilih.")
else:
    vals = valid_df["Nilai Konversi"]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Data Valid", f"{len(valid_df)} baris")
    m2.metric("Minimum", f"{vals.min():.3f} {target_unit}")
    m3.metric("Maksimum", f"{vals.max():.3f} {target_unit}")
    m4.metric("Rata-rata", f"{vals.mean():.3f} {target_unit}")

    st.subheader("5. Grafik pengukuran")
    y_label = f"Nilai ({target_unit})"
    chart_df = valid_df.rename(columns={"Nilai Konversi": y_label})
    fig = px.line(
        chart_df,
        x=x_axis_option,
        y=y_label,
        markers=True,
        title=f"{variable} ({target_unit}) terhadap {x_axis_option}",
    )
    fig.update_layout(height=420, margin=dict(l=15, r=15, t=60, b=15))
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("6. Tabel data hasil pengukuran")
    st.dataframe(valid_df, use_container_width=True, hide_index=True)

    with st.expander("📄 Lihat seluruh tabel mentah dari Google Spreadsheet"):
        st.dataframe(raw_df, use_container_width=True, hide_index=True)

    csv_data = valid_df.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "⬇ Unduh data hasil (CSV)",
        data=csv_data,
        file_name=f"hasil_{variable.lower().replace(' ', '_')}_{target_unit}.csv",
        mime="text/csv",
    )

st.markdown("---")
st.markdown(
    """<div style="text-align:center;padding:8px 0;color:#64748b;">
    <div>Smart Measurement System</div>
    <div style="font-weight:600;">Dibuat oleh Althaaf Ar Rachman dan Muhammad Bima At-Taki</div>
    </div>""",
    unsafe_allow_html=True,
)