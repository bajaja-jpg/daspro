import re
import urllib.parse

import pandas as pd
import plotly.graph_objects as go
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
        "color": "#ef4444",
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
        "color": "#2563eb",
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
        "color": "#10b981",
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
        "color": "#f59e0b",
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
        "color": "#8b5cf6",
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
st.caption(
    "Dashboard pembacaan database pengukuran multi-variabel, konversi satuan, tabel, "
    "dan grafik interaktif berbasis Google Spreadsheet."
)
st.caption("Dibuat oleh Althaaf Ar Rachman dan Muhammad Bima At-Taki.")

# Koneksi Database Google Spreadsheet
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

# 1. Pilih satu atau lebih variabel pengukuran
variable_names = list(CONFIG.keys())
if "selected_vars" not in st.session_state:
    st.session_state.selected_vars = ["Suhu"]

head_col1, head_col2, head_col3 = st.columns([3, 1, 1], vertical_alignment="center")
with head_col1:
    st.subheader("1. Pilih variabel pengukuran (bisa pilih 1, beberapa, atau semua)")
with head_col2:
    if st.button("✅ Pilih Semua", use_container_width=True):
        st.session_state.selected_vars = variable_names.copy()
        st.rerun()
with head_col3:
    if st.button("↺ Reset (1 Variabel)", use_container_width=True):
        st.session_state.selected_vars = ["Suhu"]
        st.rerun()

cols = st.columns(5)
for col, name in zip(cols, variable_names):
    cfg = CONFIG[name]
    is_selected = name in st.session_state.selected_vars
    border_color = cfg["color"] if is_selected else "#d7dee8"
    bg_color = "#eff6ff" if is_selected else "#f8fafc"
    badge_text = "AKTIF" if is_selected else "NONAKTIF"
    badge_bg = cfg["color"] if is_selected else "#94a3b8"

    with col:
        st.markdown(
            f"""
            <div style="border:2px solid {border_color};border-radius:14px;padding:14px;
                        min-height:150px;text-align:center;background:{bg_color};color:#172033">
                <div style="display:inline-block;padding:2px 8px;border-radius:999px;
                            font-size:10px;font-weight:700;color:white;background:{badge_bg};margin-bottom:6px">
                    {badge_text}
                </div>
                <div style="font-size:32px">{cfg['icon']}</div>
                <div style="font-weight:700">{name}</div>
                <div style="font-size:12px;color:#5b6575;margin-top:4px">{cfg['description']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        btn_label = f"✓ {name}" if is_selected else f"+ {name}"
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
                    st.toast("Minimal 1 variabel pengukuran harus tetap aktif.", icon="⚠️")
            else:
                st.session_state.selected_vars.append(name)
                st.rerun()

# Urutkan pilihan agar konsisten sesuai urutan CONFIG
selected_vars = [v for v in variable_names if v in st.session_state.selected_vars]

st.markdown("---")
left, right = st.columns([1.15, 1.85], gap="large")
total_rows = len(raw_df)

target_units = {}
with left:
    st.subheader("2. Pengaturan satuan & rentang data")
    for var in selected_vars:
        cfg = CONFIG[var]
        target_units[var] = st.selectbox(
            f"{cfg['icon']} Satuan keluaran {var} (sumber: {cfg['source_unit']})",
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
    active_badges = " ".join(
        f"<span style='display:inline-block;padding:5px 12px;margin:4px 6px 4px 0;"
        f"border-radius:999px;background:{CONFIG[v]['color']};color:white;"
        f"font-size:13px;font-weight:600;'>{CONFIG[v]['icon']} {v} ({target_units[v]})</span>"
        for v in selected_vars
    )
    mode_desc = (
        "Nilai diambil dari sheet <b>Data_Pengukuran</b> lalu dikonversi otomatis oleh program."
        if sheet_source == "Data_Pengukuran"
        else "Nilai konversi diambil langsung dari rumus pada sheet <b>konversi satuan</b>."
    )
    st.markdown(
        f"""
        <div style="border:1px solid #d7dee8;border-radius:16px;padding:20px;background:#f8fafc;color:#172033">
          <div style="font-size:18px;font-weight:750;margin-bottom:8px">
            Terpilih {len(selected_vars)} dari {len(variable_names)} besaran pengukuran:
          </div>
          <div style="margin-bottom:12px">{active_badges}</div>
          <div style="font-size:13px;color:#5b6575">
            Sumber sheet: <b>{sheet_source}</b> • Rentang baris: <b>{row_range[0]}–{row_range[1]}</b> dari <b>{total_rows} baris</b>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.info(
        f"Alur kerja: pilih 1 atau lebih besaran → atur satuan konversi tiap besaran → "
        f"sesuaikan tampilan grafik terpadu & kontrol hide/show per besaran. {mode_desc}"
    )

# Filter baris sesuai slider
filtered_df = raw_df.iloc[row_range[0] - 1 : row_range[1]].copy()

# Siapkan tabel hasil gabungan untuk semua variabel terpilih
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
st.markdown("---")
st.subheader("4. Ringkasan hasil pengukuran")
for var in selected_vars:
    cfg = CONFIG[var]
    t_unit = target_units[var]
    col_name = converted_cols_map[var]
    valid_vals = combined_df[col_name].dropna()

    st.markdown(f"**{cfg['icon']} {var} ({t_unit})**")
    if valid_vals.empty:
        st.warning(f"Tidak ada data numerik yang valid untuk {var}.")
    else:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Data Valid", f"{len(valid_vals)} baris")
        m2.metric("Minimum", f"{valid_vals.min():.3f} {t_unit}")
        m3.metric("Maksimum", f"{valid_vals.max():.3f} {t_unit}")
        m4.metric("Rata-rata", f"{valid_vals.mean():.3f} {t_unit}")

# 5. Satu Grafik Terpadu dengan Kontrol Tampilan & Hide/Show per Besaran
st.markdown("---")
st.subheader("5. Grafik pengukuran terpadu")

with st.container(border=True):
    st.markdown("**🎛️ Penyesuaian tampilan & kontrol tampilkan/sembunyikan (Hide/Show) grafik:**")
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

    st.caption("Centang besaran yang ingin ditampilkan pada grafik (atau klik legenda di dalam grafik untuk hide/show):")
    vis_cols = st.columns(len(selected_vars))
    visible_vars = []
    for idx, var in enumerate(selected_vars):
        cfg = CONFIG[var]
        with vis_cols[idx]:
            is_shown = st.checkbox(
                f"{cfg['icon']} {var}",
                value=True,
                key=f"chart_vis_{var}",
            )
            if is_shown:
                visible_vars.append(var)

if not visible_vars:
    st.info("Semua besaran sedang disembunyikan pada grafik. Centang minimal satu besaran di atas untuk menampilkannya.")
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
            line=dict(color=cfg["color"], width=2.5),
            marker=dict(size=7, color=cfg["color"]),
            hovertemplate=hover_tpl,
        )

        if use_multi_yaxis:
            trace_kwargs["yaxis"] = "y" if idx == 0 else f"y{idx + 1}"

        fig.add_trace(go.Scatter(**trace_kwargs))

    layout_kwargs = dict(
        title=f"Grafik Pengukuran Terpadu ({', '.join(visible_vars)}) terhadap {x_axis_option}",
        height=480,
        hovermode="x unified" if not use_multi_yaxis else "closest",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.03,
            xanchor="left",
            x=0,
            itemclick="toggle",
            itemdoubleclick="toggleothers",
        ),
        margin=dict(l=20, r=20, t=90, b=30),
        xaxis=dict(title=x_axis_option),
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
        layout_kwargs["yaxis"] = dict(title="Nilai Ternormalisasi (0–100%)", range=[-5, 105])
    else:
        first_var = visible_vars[0]
        y_title = (
            f"{first_var} ({target_units[first_var]})"
            if len(visible_vars) == 1
            else "Nilai Pengukuran"
        )
        layout_kwargs["yaxis"] = dict(title=y_title)

    fig.update_layout(**layout_kwargs)
    st.plotly_chart(fig, use_container_width=True)

# 6. Tabel data hasil pengukuran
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

with st.expander("📄 Lihat seluruh tabel mentah dari Google Spreadsheet"):
    st.dataframe(raw_df, use_container_width=True, hide_index=True)

csv_data = table_df.to_csv(index=False).encode("utf-8-sig")
st.download_button(
    "⬇ Unduh data hasil (CSV)",
    data=csv_data,
    file_name="hasil_pengukuran_multi_variabel.csv",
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