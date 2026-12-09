import io
import math
import random
import time
from urllib.parse import quote

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------------------
# KONFIGURASI HALAMAN & IDENTITAS SISTEM
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Smart Measurement System — Laboratorium Konversi Energi",
    layout="wide",
    initial_sidebar_state="expanded",
)

SPREADSHEET_ID = "1WtZzNoRbFieGRijHyLtDKBjFnxPu56XXmb1_nt034dA"

SHEET_REGISTRY = {
    "Data Pengukuran": "Database_Smart_Measurement_Sys_Data_Pengukuran.csv",
    "Konversi Satuan": "Database_Smart_Measurement_Sys_Konversi_Satuan.csv",
    "MF1 Venturi": "Database_Smart_Measurement_Sys_MF1_Venturi.csv",
    "MF2 Rugi Pipa Material": "Database_Smart_Measurement_Sys_MF2_Rugi_Pipa_Material.csv",
    "MF2 Rugi Pipa Katup": "Database_Smart_Measurement_Sys_MF2_Rugi_Pipa_Katup.csv",
    "MF3 Fan Venturi": "Database_Smart_Measurement_Sys_MF3_Fan_Venturi.csv",
    "MF3 Fan Pitot": "Database_Smart_Measurement_Sys_MF3_Fan_Pitot.csv",
    "MF4 Saluran Terbuka": "Database_Smart_Measurement_Sys_MF4_Saluran_Terbuka.csv",
    "PP1 Konduksi": "Database_Smart_Measurement_Sys_PP1_Konduksi.csv",
    "PP2 Konveksi HE": "Database_Smart_Measurement_Sys_PP2_Konveksi_HE.csv",
    "PP3 Radiasi Intensitas": "Database_Smart_Measurement_Sys_PP3_Radiasi_Intensitas.csv",
    "PP3 Radiasi Benda Hitam": "Database_Smart_Measurement_Sys_PP3_Radiasi_Benda_Hitam.csv",
    "PP3 Radiasi Solar PV": "Database_Smart_Measurement_Sys_PP3_Radiasi_Solar_PV.csv",
}

CHANNEL_CONFIG = {
    "Suhu": {
        "code": "CH-01 · TEMP",
        "col": "Suhu (°C)",
        "source_unit": "°C",
        "units": ["°C", "°F", "K"],
        "conv_cols": {"°C": "Suhu (°C)", "°F": "Suhu (°F)", "K": "Suhu (K)"},
        "base": 25.10,
        "variation": 1.20,
        "min": -50.0,
        "max": 150.0,
        "spec": "Pengukuran temperatur termal fluida dan permukaan",
    },
    "Tekanan": {
        "code": "CH-02 · PRESS",
        "col": "Tekanan (Pa)",
        "source_unit": "Pa",
        "units": ["Pa", "kPa", "bar"],
        "conv_cols": {"Pa": "Tekanan (Pa)", "kPa": "Tekanan (kPa)", "bar": "Tekanan (bar)"},
        "base": 101325.0,
        "variation": 180.0,
        "min": 0.0,
        "max": 2_000_000.0,
        "spec": "Pengukuran tekanan statis dan atmosferik saluran",
    },
    "Arus Listrik": {
        "code": "CH-03 · CURR",
        "col": "Arus Listrik (A)",
        "source_unit": "A",
        "units": ["A", "mA"],
        "conv_cols": {"A": "Arus Listrik (A)", "mA": "Arus Listrik (mA)"},
        "base": 2.01,
        "variation": 0.24,
        "min": 0.0,
        "max": 100.0,
        "spec": "Pengukuran arus beban AC/DC rangkaian daya",
    },
    "Tegangan Listrik": {
        "code": "CH-04 · VOLT",
        "col": "Tegangan Listrik (V)",
        "source_unit": "V",
        "units": ["V", "mV"],
        "conv_cols": {"V": "Tegangan Listrik (V)", "mV": "Tegangan Listrik (mV)"},
        "base": 12.05,
        "variation": 0.25,
        "min": 0.0,
        "max": 1000.0,
        "spec": "Pengukuran beda potensial terminal beban",
    },
    "Daya Listrik": {
        "code": "CH-05 · PWR",
        "col": "Daya Listrik (W)",
        "source_unit": "W",
        "units": ["W", "kW"],
        "conv_cols": {"W": "Daya Listrik (W)", "kW": "Daya Listrik (kW)"},
        "base": 24.22,
        "variation": 3.40,
        "min": 0.0,
        "max": 100_000.0,
        "spec": "Pengukuran daya aktif terukur pada titik beban",
    },
}

SENSOR_OPTIONS = {
    "Suhu": {
        "DS18B20": (0.25, 0.0625, "Sensor suhu digital 1-Wire"),
        "LM35": (0.40, 0.10, "Sensor suhu analog linier 10 mV/°C"),
        "DHT22 / AM2302": (0.50, 0.10, "Sensor suhu dan kelembapan kapasitif"),
        "Termokopel Tipe K + MAX6675": (0.75, 0.25, "Termokopel rentang suhu tinggi"),
        "PT100 + MAX31865": (0.20, 0.10, "Detektor suhu resistansi (RTD) presisi"),
    },
    "Tekanan": {
        "BMP280": (80.0, 1.0, "Transduser tekanan barometrik piezoresistif"),
        "BME280": (100.0, 1.0, "Sensor tekanan, suhu, dan kelembapan terpadu"),
        "MPX5700": (1500.0, 100.0, "Transduser tekanan diferensial analog 0–700 kPa"),
        "Transduser Tekanan 0–1 bar (4–20 mA)": (1200.0, 100.0, "Transmiter tekanan industri standar"),
        "Transduser Tekanan 0–10 bar": (2500.0, 500.0, "Transmiter tekanan fluida rentang menengah"),
    },
    "Arus Listrik": {
        "ACS712": (0.035, 0.01, "Sensor arus efek Hall terisolasi"),
        "INA219": (0.008, 0.001, "Monitor arus dan daya DC shunt high-side"),
        "INA226": (0.004, 0.001, "Monitor arus dan tegangan DC resolusi 16-bit"),
        "SCT-013": (0.05, 0.01, "Transformator arus AC non-invasif"),
        "ACS758": (0.045, 0.01, "Sensor arus efek Hall kapasitas tinggi"),
    },
    "Tegangan Listrik": {
        "Pembagi Tegangan Presisi": (0.15, 0.01, "Rangkaian pembagi resistif tegangan DC"),
        "INA219": (0.025, 0.01, "Sensor tegangan bus DC terintegrasi"),
        "INA226": (0.015, 0.001, "Sensor tegangan bus DC akurasi tinggi"),
        "ZMPT101B": (0.50, 0.10, "Transformator tegangan AC isolasi galvanik"),
        "PZEM-004T": (0.35, 0.10, "Modul meter parameter listrik AC fasa tunggal"),
    },
    "Daya Listrik": {
        "PZEM-004T": (2.0, 1.0, "Meter daya aktif AC fasa tunggal"),
        "INA219": (0.5, 0.1, "Kalkulator daya DC terintegrasi"),
        "INA226": (0.3, 0.1, "Monitor daya DC presisi tinggi"),
        "PZEM-016": (2.5, 1.0, "Meter energi dan daya AC komunikasi Modbus"),
        "ADE7753": (1.5, 0.1, "IC pengukuran energi aktif dan reaktif"),
    },
}

# Data cadangan bawaan (identik dengan struktur 13 tab terbaru jika offline)
EMBEDDED_FALLBACK = {
    "Data Pengukuran": [
        {"No": 1, "Waktu Aktual": "2026-12-05 08:00:00", "Interval Waktu (detik)": 0, "Suhu (°C)": 25.10, "Tekanan (Pa)": 101325, "Arus Listrik (A)": 2.01, "Tegangan Listrik (V)": 12.05, "Daya Listrik (W)": 24.22},
        {"No": 2, "Waktu Aktual": "2026-12-05 08:00:05", "Interval Waktu (detik)": 5, "Suhu (°C)": 25.25, "Tekanan (Pa)": 101340, "Arus Listrik (A)": 2.04, "Tegangan Listrik (V)": 12.02, "Daya Listrik (W)": 24.52},
        {"No": 3, "Waktu Aktual": "2026-12-05 08:00:10", "Interval Waktu (detik)": 5, "Suhu (°C)": 25.40, "Tekanan (Pa)": 101310, "Arus Listrik (A)": 1.98, "Tegangan Listrik (V)": 11.98, "Daya Listrik (W)": 23.72},
        {"No": 4, "Waktu Aktual": "2026-12-05 08:00:15", "Interval Waktu (detik)": 5, "Suhu (°C)": 25.35, "Tekanan (Pa)": 101355, "Arus Listrik (A)": 2.05, "Tegangan Listrik (V)": 12.10, "Daya Listrik (W)": 24.81},
        {"No": 5, "Waktu Aktual": "2026-12-05 08:00:20", "Interval Waktu (detik)": 5, "Suhu (°C)": 25.50, "Tekanan (Pa)": 101380, "Arus Listrik (A)": 2.10, "Tegangan Listrik (V)": 12.15, "Daya Listrik (W)": 25.52},
        {"No": 6, "Waktu Aktual": "2026-12-05 08:00:25", "Interval Waktu (detik)": 5, "Suhu (°C)": 25.62, "Tekanan (Pa)": 101395, "Arus Listrik (A)": 2.08, "Tegangan Listrik (V)": 12.12, "Daya Listrik (W)": 25.21},
        {"No": 7, "Waktu Aktual": "2026-12-05 08:00:30", "Interval Waktu (detik)": 5, "Suhu (°C)": 25.70, "Tekanan (Pa)": 101410, "Arus Listrik (A)": 2.12, "Tegangan Listrik (V)": 12.08, "Daya Listrik (W)": 25.61},
        {"No": 8, "Waktu Aktual": "2026-12-05 08:00:35", "Interval Waktu (detik)": 5, "Suhu (°C)": 25.65, "Tekanan (Pa)": 101400, "Arus Listrik (A)": 2.15, "Tegangan Listrik (V)": 12.18, "Daya Listrik (W)": 26.19},
        {"No": 9, "Waktu Aktual": "2026-12-05 08:00:40", "Interval Waktu (detik)": 5, "Suhu (°C)": 25.80, "Tekanan (Pa)": 101425, "Arus Listrik (A)": 2.11, "Tegangan Listrik (V)": 12.14, "Daya Listrik (W)": 25.62},
        {"No": 10, "Waktu Aktual": "2026-12-05 08:00:45", "Interval Waktu (detik)": 5, "Suhu (°C)": 25.92, "Tekanan (Pa)": 101450, "Arus Listrik (A)": 2.18, "Tegangan Listrik (V)": 12.20, "Daya Listrik (W)": 26.60},
        {"No": 11, "Waktu Aktual": "2026-12-05 08:00:50", "Interval Waktu (detik)": 5, "Suhu (°C)": 26.05, "Tekanan (Pa)": 101435, "Arus Listrik (A)": 2.14, "Tegangan Listrik (V)": 12.16, "Daya Listrik (W)": 26.02},
        {"No": 12, "Waktu Aktual": "2026-12-05 08:00:55", "Interval Waktu (detik)": 5, "Suhu (°C)": 26.12, "Tekanan (Pa)": 101460, "Arus Listrik (A)": 2.20, "Tegangan Listrik (V)": 12.22, "Daya Listrik (W)": 26.88},
        {"No": 13, "Waktu Aktual": "2026-12-05 08:01:00", "Interval Waktu (detik)": 5, "Suhu (°C)": 26.08, "Tekanan (Pa)": 101475, "Arus Listrik (A)": 2.16, "Tegangan Listrik (V)": 12.19, "Daya Listrik (W)": 26.33},
        {"No": 14, "Waktu Aktual": "2026-12-05 08:01:05", "Interval Waktu (detik)": 5, "Suhu (°C)": 26.20, "Tekanan (Pa)": 101490, "Arus Listrik (A)": 2.22, "Tegangan Listrik (V)": 12.25, "Daya Listrik (W)": 27.20},
        {"No": 15, "Waktu Aktual": "2026-12-05 08:01:10", "Interval Waktu (detik)": 5, "Suhu (°C)": 26.30, "Tekanan (Pa)": 101505, "Arus Listrik (A)": 2.25, "Tegangan Listrik (V)": 12.28, "Daya Listrik (W)": 27.61},
    ],
    "MF1 Venturi": [
        {"No": 1, "Kecepatan Pompa (rpm)": 1200, "Debit Orifice (m³/s)": 0.000455, "Beda Tinggi Venturi (m)": 0.045, "Suhu Air (°C)": 26.5},
        {"No": 2, "Kecepatan Pompa (rpm)": 1400, "Debit Orifice (m³/s)": 0.000577, "Beda Tinggi Venturi (m)": 0.072, "Suhu Air (°C)": 26.8},
        {"No": 3, "Kecepatan Pompa (rpm)": 1600, "Debit Orifice (m³/s)": 0.000701, "Beda Tinggi Venturi (m)": 0.105, "Suhu Air (°C)": 26.9},
        {"No": 4, "Kecepatan Pompa (rpm)": 1800, "Debit Orifice (m³/s)": 0.000819, "Beda Tinggi Venturi (m)": 0.142, "Suhu Air (°C)": 27.1},
        {"No": 5, "Kecepatan Pompa (rpm)": 2000, "Debit Orifice (m³/s)": 0.000935, "Beda Tinggi Venturi (m)": 0.185, "Suhu Air (°C)": 27.3},
        {"No": 6, "Kecepatan Pompa (rpm)": 2200, "Debit Orifice (m³/s)": 0.001050, "Beda Tinggi Venturi (m)": 0.232, "Suhu Air (°C)": 27.3},
        {"No": 7, "Kecepatan Pompa (rpm)": 2400, "Debit Orifice (m³/s)": 0.001172, "Beda Tinggi Venturi (m)": 0.285, "Suhu Air (°C)": 27.5},
        {"No": 8, "Kecepatan Pompa (rpm)": 2600, "Debit Orifice (m³/s)": 0.001283, "Beda Tinggi Venturi (m)": 0.340, "Suhu Air (°C)": 27.8},
    ],
    "MF2 Rugi Pipa Material": [
        {"No": 1, "Jenis Pipa": "PVC", "Panjang Pipa (m)": 2, "Diameter Dalam (m)": 0.0254, "Debit Aliran (m³/s)": 0.00035, "Tekanan Masuk P1 (bar)": 2.008, "Tekanan Keluar P2 (bar)": 2.003},
        {"No": 2, "Jenis Pipa": "PVC", "Panjang Pipa (m)": 2, "Diameter Dalam (m)": 0.0254, "Debit Aliran (m³/s)": 0.00055, "Tekanan Masuk P1 (bar)": 2.098, "Tekanan Keluar P2 (bar)": 2.087},
        {"No": 3, "Jenis Pipa": "PVC", "Panjang Pipa (m)": 2, "Diameter Dalam (m)": 0.0254, "Debit Aliran (m³/s)": 0.00075, "Tekanan Masuk P1 (bar)": 2.188, "Tekanan Keluar P2 (bar)": 2.169},
        {"No": 4, "Jenis Pipa": "Akrilik", "Panjang Pipa (m)": 2, "Diameter Dalam (m)": 0.0240, "Debit Aliran (m³/s)": 0.00035, "Tekanan Masuk P1 (bar)": 2.008, "Tekanan Keluar P2 (bar)": 2.002},
        {"No": 5, "Jenis Pipa": "Akrilik", "Panjang Pipa (m)": 2, "Diameter Dalam (m)": 0.0240, "Debit Aliran (m³/s)": 0.00055, "Tekanan Masuk P1 (bar)": 2.098, "Tekanan Keluar P2 (bar)": 2.084},
        {"No": 6, "Jenis Pipa": "Akrilik", "Panjang Pipa (m)": 2, "Diameter Dalam (m)": 0.0240, "Debit Aliran (m³/s)": 0.00075, "Tekanan Masuk P1 (bar)": 2.188, "Tekanan Keluar P2 (bar)": 2.163},
        {"No": 7, "Jenis Pipa": "Tembaga", "Panjang Pipa (m)": 2, "Diameter Dalam (m)": 0.0220, "Debit Aliran (m³/s)": 0.00035, "Tekanan Masuk P1 (bar)": 2.008, "Tekanan Keluar P2 (bar)": 1.998},
        {"No": 8, "Jenis Pipa": "Tembaga", "Panjang Pipa (m)": 2, "Diameter Dalam (m)": 0.0220, "Debit Aliran (m³/s)": 0.00055, "Tekanan Masuk P1 (bar)": 2.098, "Tekanan Keluar P2 (bar)": 2.077},
        {"No": 9, "Jenis Pipa": "Tembaga", "Panjang Pipa (m)": 2, "Diameter Dalam (m)": 0.0220, "Debit Aliran (m³/s)": 0.00075, "Tekanan Masuk P1 (bar)": 2.188, "Tekanan Keluar P2 (bar)": 2.151},
        {"No": 10, "Jenis Pipa": "Galvanis", "Panjang Pipa (m)": 2, "Diameter Dalam (m)": 0.0254, "Debit Aliran (m³/s)": 0.00035, "Tekanan Masuk P1 (bar)": 2.008, "Tekanan Keluar P2 (bar)": 2.001},
        {"No": 11, "Jenis Pipa": "Galvanis", "Panjang Pipa (m)": 2, "Diameter Dalam (m)": 0.0254, "Debit Aliran (m³/s)": 0.00055, "Tekanan Masuk P1 (bar)": 2.098, "Tekanan Keluar P2 (bar)": 2.082},
        {"No": 12, "Jenis Pipa": "Galvanis", "Panjang Pipa (m)": 2, "Diameter Dalam (m)": 0.0254, "Debit Aliran (m³/s)": 0.00075, "Tekanan Masuk P1 (bar)": 2.188, "Tekanan Keluar P2 (bar)": 2.159},
    ],
    "MF2 Rugi Pipa Katup": [
        {"No": 1, "Jenis Pipa": "PVC", "Bukaan Katup (°)": 15, "Debit Aliran (m³/s)": 0.00028, "Tekanan Masuk P1 (bar)": 2.200, "Tekanan Keluar P2 (bar)": 2.172},
        {"No": 2, "Jenis Pipa": "PVC", "Bukaan Katup (°)": 30, "Debit Aliran (m³/s)": 0.00042, "Tekanan Masuk P1 (bar)": 2.125, "Tekanan Keluar P2 (bar)": 2.100},
        {"No": 3, "Jenis Pipa": "PVC", "Bukaan Katup (°)": 45, "Debit Aliran (m³/s)": 0.00056, "Tekanan Masuk P1 (bar)": 2.050, "Tekanan Keluar P2 (bar)": 2.028},
        {"No": 4, "Jenis Pipa": "PVC", "Bukaan Katup (°)": 60, "Debit Aliran (m³/s)": 0.00068, "Tekanan Masuk P1 (bar)": 1.975, "Tekanan Keluar P2 (bar)": 1.957},
        {"No": 5, "Jenis Pipa": "PVC", "Bukaan Katup (°)": 75, "Debit Aliran (m³/s)": 0.00078, "Tekanan Masuk P1 (bar)": 1.900, "Tekanan Keluar P2 (bar)": 1.883},
        {"No": 6, "Jenis Pipa": "Galvanis", "Bukaan Katup (°)": 15, "Debit Aliran (m³/s)": 0.00028, "Tekanan Masuk P1 (bar)": 2.200, "Tekanan Keluar P2 (bar)": 2.171},
        {"No": 7, "Jenis Pipa": "Galvanis", "Bukaan Katup (°)": 30, "Debit Aliran (m³/s)": 0.00042, "Tekanan Masuk P1 (bar)": 2.125, "Tekanan Keluar P2 (bar)": 2.099},
        {"No": 8, "Jenis Pipa": "Galvanis", "Bukaan Katup (°)": 45, "Debit Aliran (m³/s)": 0.00056, "Tekanan Masuk P1 (bar)": 2.050, "Tekanan Keluar P2 (bar)": 2.025},
        {"No": 9, "Jenis Pipa": "Galvanis", "Bukaan Katup (°)": 60, "Debit Aliran (m³/s)": 0.00068, "Tekanan Masuk P1 (bar)": 1.975, "Tekanan Keluar P2 (bar)": 1.952},
        {"No": 10, "Jenis Pipa": "Galvanis", "Bukaan Katup (°)": 75, "Debit Aliran (m³/s)": 0.00078, "Tekanan Masuk P1 (bar)": 1.900, "Tekanan Keluar P2 (bar)": 1.874},
    ],
    "MF3 Fan Venturi": [
        {"No": 1, "Suhu Udara (°C)": 27.2, "Beda Tekanan Statis ΔP (kPa)": 0.0248, "Beda Tekanan Venturi ΔP (kPa)": 0.0018, "Putaran Fan (rpm)": 500, "Tegangan Listrik (V)": 80, "Arus Listrik (A)": 0.67, "Celah Keluaran (cm)": 2},
        {"No": 2, "Suhu Udara (°C)": 27.2, "Beda Tekanan Statis ΔP (kPa)": 0.0203, "Beda Tekanan Venturi ΔP (kPa)": 0.0079, "Putaran Fan (rpm)": 500, "Tegangan Listrik (V)": 80, "Arus Listrik (A)": 0.75, "Celah Keluaran (cm)": 6},
        {"No": 3, "Suhu Udara (°C)": 27.2, "Beda Tekanan Statis ΔP (kPa)": 0.0160, "Beda Tekanan Venturi ΔP (kPa)": 0.0158, "Putaran Fan (rpm)": 500, "Tegangan Listrik (V)": 80, "Arus Listrik (A)": 0.83, "Celah Keluaran (cm)": 10},
        {"No": 4, "Suhu Udara (°C)": 27.4, "Beda Tekanan Statis ΔP (kPa)": 0.0965, "Beda Tekanan Venturi ΔP (kPa)": 0.0073, "Putaran Fan (rpm)": 1000, "Tegangan Listrik (V)": 115, "Arus Listrik (A)": 1.04, "Celah Keluaran (cm)": 2},
        {"No": 5, "Suhu Udara (°C)": 27.4, "Beda Tekanan Statis ΔP (kPa)": 0.0816, "Beda Tekanan Venturi ΔP (kPa)": 0.0326, "Putaran Fan (rpm)": 1000, "Tegangan Listrik (V)": 115, "Arus Listrik (A)": 1.12, "Celah Keluaran (cm)": 6},
        {"No": 6, "Suhu Udara (°C)": 27.4, "Beda Tekanan Statis ΔP (kPa)": 0.0648, "Beda Tekanan Venturi ΔP (kPa)": 0.0649, "Putaran Fan (rpm)": 1000, "Tegangan Listrik (V)": 115, "Arus Listrik (A)": 1.20, "Celah Keluaran (cm)": 10},
        {"No": 7, "Suhu Udara (°C)": 27.6, "Beda Tekanan Statis ΔP (kPa)": 0.2236, "Beda Tekanan Venturi ΔP (kPa)": 0.0164, "Putaran Fan (rpm)": 1500, "Tegangan Listrik (V)": 150, "Arus Listrik (A)": 1.55, "Celah Keluaran (cm)": 2},
        {"No": 8, "Suhu Udara (°C)": 27.6, "Beda Tekanan Statis ΔP (kPa)": 0.1795, "Beda Tekanan Venturi ΔP (kPa)": 0.0708, "Putaran Fan (rpm)": 1500, "Tegangan Listrik (V)": 150, "Arus Listrik (A)": 1.63, "Celah Keluaran (cm)": 6},
        {"No": 9, "Suhu Udara (°C)": 27.6, "Beda Tekanan Statis ΔP (kPa)": 0.1424, "Beda Tekanan Venturi ΔP (kPa)": 0.1409, "Putaran Fan (rpm)": 1500, "Tegangan Listrik (V)": 150, "Arus Listrik (A)": 1.71, "Celah Keluaran (cm)": 10},
        {"No": 10, "Suhu Udara (°C)": 27.8, "Beda Tekanan Statis ΔP (kPa)": 0.3874, "Beda Tekanan Venturi ΔP (kPa)": 0.0289, "Putaran Fan (rpm)": 2000, "Tegangan Listrik (V)": 185, "Arus Listrik (A)": 2.17, "Celah Keluaran (cm)": 2},
        {"No": 11, "Suhu Udara (°C)": 27.8, "Beda Tekanan Statis ΔP (kPa)": 0.3211, "Beda Tekanan Venturi ΔP (kPa)": 0.1297, "Putaran Fan (rpm)": 2000, "Tegangan Listrik (V)": 185, "Arus Listrik (A)": 2.25, "Celah Keluaran (cm)": 6},
        {"No": 12, "Suhu Udara (°C)": 27.8, "Beda Tekanan Statis ΔP (kPa)": 0.2554, "Beda Tekanan Venturi ΔP (kPa)": 0.2529, "Putaran Fan (rpm)": 2000, "Tegangan Listrik (V)": 185, "Arus Listrik (A)": 2.33, "Celah Keluaran (cm)": 10},
        {"No": 13, "Suhu Udara (°C)": 28.0, "Beda Tekanan Statis ΔP (kPa)": 0.6183, "Beda Tekanan Venturi ΔP (kPa)": 0.0447, "Putaran Fan (rpm)": 2500, "Tegangan Listrik (V)": 220, "Arus Listrik (A)": 2.89, "Celah Keluaran (cm)": 2},
        {"No": 14, "Suhu Udara (°C)": 28.0, "Beda Tekanan Statis ΔP (kPa)": 0.5145, "Beda Tekanan Venturi ΔP (kPa)": 0.1966, "Putaran Fan (rpm)": 2500, "Tegangan Listrik (V)": 220, "Arus Listrik (A)": 2.97, "Celah Keluaran (cm)": 6},
        {"No": 15, "Suhu Udara (°C)": 28.0, "Beda Tekanan Statis ΔP (kPa)": 0.3936, "Beda Tekanan Venturi ΔP (kPa)": 0.4029, "Putaran Fan (rpm)": 2500, "Tegangan Listrik (V)": 220, "Arus Listrik (A)": 3.05, "Celah Keluaran (cm)": 10},
    ],
    "MF3 Fan Pitot": [
        {"No": 1, "Suhu Udara (°C)": 27.3, "Tekanan Statis Ps4 (kPa)": 0.0163, "Beda Tekanan Pitot ΔP (kPa)": 0.0073, "Putaran Fan (rpm)": 500, "Tegangan Listrik (V)": 80.8, "Arus Listrik (A)": 0.67, "Posisi Pitot Y (cm)": 0, "Kondisi Katup": "Terbuka"},
        {"No": 2, "Suhu Udara (°C)": 27.3, "Tekanan Statis Ps4 (kPa)": 0.0163, "Beda Tekanan Pitot ΔP (kPa)": 0.0073, "Putaran Fan (rpm)": 500, "Tegangan Listrik (V)": 80.8, "Arus Listrik (A)": 0.67, "Posisi Pitot Y (cm)": 1, "Kondisi Katup": "Terbuka"},
        {"No": 3, "Suhu Udara (°C)": 27.3, "Tekanan Statis Ps4 (kPa)": 0.0163, "Beda Tekanan Pitot ΔP (kPa)": 0.0066, "Putaran Fan (rpm)": 500, "Tegangan Listrik (V)": 80.8, "Arus Listrik (A)": 0.67, "Posisi Pitot Y (cm)": 2, "Kondisi Katup": "Terbuka"},
        {"No": 4, "Suhu Udara (°C)": 27.3, "Tekanan Statis Ps4 (kPa)": 0.0163, "Beda Tekanan Pitot ΔP (kPa)": 0.0058, "Putaran Fan (rpm)": 500, "Tegangan Listrik (V)": 80.8, "Arus Listrik (A)": 0.67, "Posisi Pitot Y (cm)": 3, "Kondisi Katup": "Terbuka"},
        {"No": 5, "Suhu Udara (°C)": 27.3, "Tekanan Statis Ps4 (kPa)": 0.0163, "Beda Tekanan Pitot ΔP (kPa)": 0.0046, "Putaran Fan (rpm)": 500, "Tegangan Listrik (V)": 80.8, "Arus Listrik (A)": 0.67, "Posisi Pitot Y (cm)": 4, "Kondisi Katup": "Terbuka"},
        {"No": 6, "Suhu Udara (°C)": 27.3, "Tekanan Statis Ps4 (kPa)": 0.0163, "Beda Tekanan Pitot ΔP (kPa)": 0.0029, "Putaran Fan (rpm)": 500, "Tegangan Listrik (V)": 80.8, "Arus Listrik (A)": 0.67, "Posisi Pitot Y (cm)": 5, "Kondisi Katup": "Terbuka"},
        {"No": 7, "Suhu Udara (°C)": 27.6, "Tekanan Statis Ps4 (kPa)": 0.1462, "Beda Tekanan Pitot ΔP (kPa)": 0.0678, "Putaran Fan (rpm)": 1500, "Tegangan Listrik (V)": 150.4, "Arus Listrik (A)": 1.58, "Posisi Pitot Y (cm)": 0, "Kondisi Katup": "Terbuka"},
        {"No": 8, "Suhu Udara (°C)": 27.6, "Tekanan Statis Ps4 (kPa)": 0.1462, "Beda Tekanan Pitot ΔP (kPa)": 0.0621, "Putaran Fan (rpm)": 1500, "Tegangan Listrik (V)": 150.4, "Arus Listrik (A)": 1.58, "Posisi Pitot Y (cm)": 1, "Kondisi Katup": "Terbuka"},
        {"No": 9, "Suhu Udara (°C)": 27.6, "Tekanan Statis Ps4 (kPa)": 0.1462, "Beda Tekanan Pitot ΔP (kPa)": 0.0603, "Putaran Fan (rpm)": 1500, "Tegangan Listrik (V)": 150.4, "Arus Listrik (A)": 1.58, "Posisi Pitot Y (cm)": 2, "Kondisi Katup": "Terbuka"},
        {"No": 10, "Suhu Udara (°C)": 27.6, "Tekanan Statis Ps4 (kPa)": 0.1462, "Beda Tekanan Pitot ΔP (kPa)": 0.0520, "Putaran Fan (rpm)": 1500, "Tegangan Listrik (V)": 150.4, "Arus Listrik (A)": 1.58, "Posisi Pitot Y (cm)": 3, "Kondisi Katup": "Terbuka"},
        {"No": 11, "Suhu Udara (°C)": 27.6, "Tekanan Statis Ps4 (kPa)": 0.1462, "Beda Tekanan Pitot ΔP (kPa)": 0.0399, "Putaran Fan (rpm)": 1500, "Tegangan Listrik (V)": 150.4, "Arus Listrik (A)": 1.58, "Posisi Pitot Y (cm)": 4, "Kondisi Katup": "Terbuka"},
        {"No": 12, "Suhu Udara (°C)": 27.6, "Tekanan Statis Ps4 (kPa)": 0.1462, "Beda Tekanan Pitot ΔP (kPa)": 0.0264, "Putaran Fan (rpm)": 1500, "Tegangan Listrik (V)": 150.4, "Arus Listrik (A)": 1.58, "Posisi Pitot Y (cm)": 5, "Kondisi Katup": "Terbuka"},
        {"No": 13, "Suhu Udara (°C)": 27.9, "Tekanan Statis Ps4 (kPa)": 0.4062, "Beda Tekanan Pitot ΔP (kPa)": 0.1875, "Putaran Fan (rpm)": 2500, "Tegangan Listrik (V)": 220.0, "Arus Listrik (A)": 2.98, "Posisi Pitot Y (cm)": 0, "Kondisi Katup": "Terbuka"},
        {"No": 14, "Suhu Udara (°C)": 27.9, "Tekanan Statis Ps4 (kPa)": 0.4062, "Beda Tekanan Pitot ΔP (kPa)": 0.1754, "Putaran Fan (rpm)": 2500, "Tegangan Listrik (V)": 220.0, "Arus Listrik (A)": 2.98, "Posisi Pitot Y (cm)": 1, "Kondisi Katup": "Terbuka"},
        {"No": 15, "Suhu Udara (°C)": 27.9, "Tekanan Statis Ps4 (kPa)": 0.4062, "Beda Tekanan Pitot ΔP (kPa)": 0.1658, "Putaran Fan (rpm)": 2500, "Tegangan Listrik (V)": 220.0, "Arus Listrik (A)": 2.98, "Posisi Pitot Y (cm)": 2, "Kondisi Katup": "Terbuka"},
        {"No": 16, "Suhu Udara (°C)": 27.9, "Tekanan Statis Ps4 (kPa)": 0.4062, "Beda Tekanan Pitot ΔP (kPa)": 0.1447, "Putaran Fan (rpm)": 2500, "Tegangan Listrik (V)": 220.0, "Arus Listrik (A)": 2.98, "Posisi Pitot Y (cm)": 3, "Kondisi Katup": "Terbuka"},
        {"No": 17, "Suhu Udara (°C)": 27.9, "Tekanan Statis Ps4 (kPa)": 0.4062, "Beda Tekanan Pitot ΔP (kPa)": 0.1158, "Putaran Fan (rpm)": 2500, "Tegangan Listrik (V)": 220.0, "Arus Listrik (A)": 2.98, "Posisi Pitot Y (cm)": 4, "Kondisi Katup": "Terbuka"},
        {"No": 18, "Suhu Udara (°C)": 27.9, "Tekanan Statis Ps4 (kPa)": 0.4062, "Beda Tekanan Pitot ΔP (kPa)": 0.0757, "Putaran Fan (rpm)": 2500, "Tegangan Listrik (V)": 220.0, "Arus Listrik (A)": 2.98, "Posisi Pitot Y (cm)": 5, "Kondisi Katup": "Terbuka"},
        {"No": 19, "Suhu Udara (°C)": 27.9, "Tekanan Statis Ps4 (kPa)": 0.2925, "Beda Tekanan Pitot ΔP (kPa)": 0.2513, "Putaran Fan (rpm)": 2500, "Tegangan Listrik (V)": 220.0, "Arus Listrik (A)": 2.98, "Posisi Pitot Y (cm)": 0, "Kondisi Katup": "No Valve"},
        {"No": 20, "Suhu Udara (°C)": 27.9, "Tekanan Statis Ps4 (kPa)": 0.2925, "Beda Tekanan Pitot ΔP (kPa)": 0.2463, "Putaran Fan (rpm)": 2500, "Tegangan Listrik (V)": 220.0, "Arus Listrik (A)": 2.98, "Posisi Pitot Y (cm)": 1, "Kondisi Katup": "No Valve"},
        {"No": 21, "Suhu Udara (°C)": 27.9, "Tekanan Statis Ps4 (kPa)": 0.2925, "Beda Tekanan Pitot ΔP (kPa)": 0.2263, "Putaran Fan (rpm)": 2500, "Tegangan Listrik (V)": 220.0, "Arus Listrik (A)": 2.98, "Posisi Pitot Y (cm)": 2, "Kondisi Katup": "No Valve"},
        {"No": 22, "Suhu Udara (°C)": 27.9, "Tekanan Statis Ps4 (kPa)": 0.2925, "Beda Tekanan Pitot ΔP (kPa)": 0.1957, "Putaran Fan (rpm)": 2500, "Tegangan Listrik (V)": 220.0, "Arus Listrik (A)": 2.98, "Posisi Pitot Y (cm)": 3, "Kondisi Katup": "No Valve"},
        {"No": 23, "Suhu Udara (°C)": 27.9, "Tekanan Statis Ps4 (kPa)": 0.2925, "Beda Tekanan Pitot ΔP (kPa)": 0.1562, "Putaran Fan (rpm)": 2500, "Tegangan Listrik (V)": 220.0, "Arus Listrik (A)": 2.98, "Posisi Pitot Y (cm)": 4, "Kondisi Katup": "No Valve"},
        {"No": 24, "Suhu Udara (°C)": 27.9, "Tekanan Statis Ps4 (kPa)": 0.2925, "Beda Tekanan Pitot ΔP (kPa)": 0.1032, "Putaran Fan (rpm)": 2500, "Tegangan Listrik (V)": 220.0, "Arus Listrik (A)": 2.98, "Posisi Pitot Y (cm)": 5, "Kondisi Katup": "No Valve"},
    ],
    "MF4 Saluran Terbuka": [
        {"No": 1, "Jenis Bendung": "Persegi", "Lebar Bendung B (m)": 0.05, "Setengah Sudut α (°)": 0, "Tinggi Muka Air H (m)": 0.015, "Volume Tangki (L)": 15, "Waktu Pengisian (s)": 89.13},
        {"No": 2, "Jenis Bendung": "Persegi", "Lebar Bendung B (m)": 0.05, "Setengah Sudut α (°)": 0, "Tinggi Muka Air H (m)": 0.022, "Volume Tangki (L)": 15, "Waktu Pengisian (s)": 50.33},
        {"No": 3, "Jenis Bendung": "Persegi", "Lebar Bendung B (m)": 0.05, "Setengah Sudut α (°)": 0, "Tinggi Muka Air H (m)": 0.030, "Volume Tangki (L)": 15, "Waktu Pengisian (s)": 32.03},
        {"No": 4, "Jenis Bendung": "Persegi", "Lebar Bendung B (m)": 0.05, "Setengah Sudut α (°)": 0, "Tinggi Muka Air H (m)": 0.038, "Volume Tangki (L)": 15, "Waktu Pengisian (s)": 22.40},
        {"No": 5, "Jenis Bendung": "Persegi", "Lebar Bendung B (m)": 0.05, "Setengah Sudut α (°)": 0, "Tinggi Muka Air H (m)": 0.046, "Volume Tangki (L)": 15, "Waktu Pengisian (s)": 16.86},
        {"No": 6, "Jenis Bendung": "Segitiga V", "Lebar Bendung B (m)": 0.00, "Setengah Sudut α (°)": 30, "Tinggi Muka Air H (m)": 0.025, "Volume Tangki (L)": 10, "Waktu Pengisian (s)": 125.17},
        {"No": 7, "Jenis Bendung": "Segitiga V", "Lebar Bendung B (m)": 0.00, "Setengah Sudut α (°)": 30, "Tinggi Muka Air H (m)": 0.035, "Volume Tangki (L)": 10, "Waktu Pengisian (s)": 54.57},
        {"No": 8, "Jenis Bendung": "Segitiga V", "Lebar Bendung B (m)": 0.00, "Setengah Sudut α (°)": 30, "Tinggi Muka Air H (m)": 0.045, "Volume Tangki (L)": 10, "Waktu Pengisian (s)": 28.92},
        {"No": 9, "Jenis Bendung": "Segitiga V", "Lebar Bendung B (m)": 0.00, "Setengah Sudut α (°)": 30, "Tinggi Muka Air H (m)": 0.055, "Volume Tangki (L)": 10, "Waktu Pengisian (s)": 17.28},
        {"No": 10, "Jenis Bendung": "Segitiga V", "Lebar Bendung B (m)": 0.00, "Setengah Sudut α (°)": 30, "Tinggi Muka Air H (m)": 0.065, "Volume Tangki (L)": 10, "Waktu Pengisian (s)": 11.64},
    ],
    "PP1 Konduksi": [
        {"No": 1, "Waktu (menit)": 0, "Suhu T1 (°C)": 28.3, "Suhu T2 (°C)": 27.5, "Tegangan Listrik (V)": 84.9, "Arus Listrik (A)": 0.412},
        {"No": 2, "Waktu (menit)": 1, "Suhu T1 (°C)": 36.8, "Suhu T2 (°C)": 30.5, "Tegangan Listrik (V)": 85.1, "Arus Listrik (A)": 0.420},
        {"No": 3, "Waktu (menit)": 2, "Suhu T1 (°C)": 43.8, "Suhu T2 (°C)": 32.9, "Tegangan Listrik (V)": 85.0, "Arus Listrik (A)": 0.415},
        {"No": 4, "Waktu (menit)": 3, "Suhu T1 (°C)": 49.3, "Suhu T2 (°C)": 35.2, "Tegangan Listrik (V)": 84.6, "Arus Listrik (A)": 0.422},
        {"No": 5, "Waktu (menit)": 4, "Suhu T1 (°C)": 54.0, "Suhu T2 (°C)": 37.0, "Tegangan Listrik (V)": 85.3, "Arus Listrik (A)": 0.415},
        {"No": 6, "Waktu (menit)": 5, "Suhu T1 (°C)": 57.3, "Suhu T2 (°C)": 38.4, "Tegangan Listrik (V)": 85.2, "Arus Listrik (A)": 0.428},
        {"No": 7, "Waktu (menit)": 6, "Suhu T1 (°C)": 59.8, "Suhu T2 (°C)": 39.8, "Tegangan Listrik (V)": 85.2, "Arus Listrik (A)": 0.416},
        {"No": 8, "Waktu (menit)": 7, "Suhu T1 (°C)": 62.2, "Suhu T2 (°C)": 40.9, "Tegangan Listrik (V)": 84.7, "Arus Listrik (A)": 0.418},
        {"No": 9, "Waktu (menit)": 8, "Suhu T1 (°C)": 63.8, "Suhu T2 (°C)": 42.0, "Tegangan Listrik (V)": 85.4, "Arus Listrik (A)": 0.424},
        {"No": 10, "Waktu (menit)": 9, "Suhu T1 (°C)": 65.3, "Suhu T2 (°C)": 42.4, "Tegangan Listrik (V)": 84.6, "Arus Listrik (A)": 0.414},
        {"No": 11, "Waktu (menit)": 10, "Suhu T1 (°C)": 66.0, "Suhu T2 (°C)": 43.0, "Tegangan Listrik (V)": 85.2, "Arus Listrik (A)": 0.421},
        {"No": 12, "Waktu (menit)": 11, "Suhu T1 (°C)": 66.9, "Suhu T2 (°C)": 43.5, "Tegangan Listrik (V)": 85.7, "Arus Listrik (A)": 0.427},
        {"No": 13, "Waktu (menit)": 12, "Suhu T1 (°C)": 67.5, "Suhu T2 (°C)": 43.6, "Tegangan Listrik (V)": 84.7, "Arus Listrik (A)": 0.412},
        {"No": 14, "Waktu (menit)": 13, "Suhu T1 (°C)": 67.8, "Suhu T2 (°C)": 44.3, "Tegangan Listrik (V)": 84.8, "Arus Listrik (A)": 0.421},
        {"No": 15, "Waktu (menit)": 14, "Suhu T1 (°C)": 68.6, "Suhu T2 (°C)": 44.6, "Tegangan Listrik (V)": 85.0, "Arus Listrik (A)": 0.421},
        {"No": 16, "Waktu (menit)": 15, "Suhu T1 (°C)": 68.9, "Suhu T2 (°C)": 45.2, "Tegangan Listrik (V)": 84.8, "Arus Listrik (A)": 0.424},
    ],
    "PP2 Konveksi HE": [
        {"No": 1, "Fluida Panas": "Air", "Suhu Dinding Dalam (°C)": 66.8, "Suhu Dinding Anulus (°C)": 34.2, "Suhu Masuk Panas Th1 (°C)": 78.5, "Suhu Keluar Panas Th2 (°C)": 64.2, "Debit Fluida Panas (GPM)": 1.2, "Suhu Masuk Dingin Tc1 (°C)": 26.4, "Suhu Keluar Dingin Tc2 (°C)": 35.6, "Debit Fluida Dingin (GPM)": 1.8},
        {"No": 2, "Fluida Panas": "Air", "Suhu Dinding Dalam (°C)": 65.6, "Suhu Dinding Anulus (°C)": 34.3, "Suhu Masuk Panas Th1 (°C)": 76.8, "Suhu Keluar Panas Th2 (°C)": 63.5, "Debit Fluida Panas (GPM)": 1.2, "Suhu Masuk Dingin Tc1 (°C)": 26.8, "Suhu Keluar Dingin Tc2 (°C)": 35.4, "Debit Fluida Dingin (GPM)": 1.8},
        {"No": 3, "Fluida Panas": "Air", "Suhu Dinding Dalam (°C)": 64.6, "Suhu Dinding Anulus (°C)": 34.4, "Suhu Masuk Panas Th1 (°C)": 75.2, "Suhu Keluar Panas Th2 (°C)": 62.9, "Debit Fluida Panas (GPM)": 1.2, "Suhu Masuk Dingin Tc1 (°C)": 27.3, "Suhu Keluar Dingin Tc2 (°C)": 35.2, "Debit Fluida Dingin (GPM)": 1.8},
        {"No": 4, "Fluida Panas": "Air", "Suhu Dinding Dalam (°C)": 63.7, "Suhu Dinding Anulus (°C)": 34.7, "Suhu Masuk Panas Th1 (°C)": 73.9, "Suhu Keluar Panas Th2 (°C)": 62.5, "Debit Fluida Panas (GPM)": 1.2, "Suhu Masuk Dingin Tc1 (°C)": 27.8, "Suhu Keluar Dingin Tc2 (°C)": 35.1, "Debit Fluida Dingin (GPM)": 1.8},
        {"No": 5, "Fluida Panas": "Air", "Suhu Dinding Dalam (°C)": 63.0, "Suhu Dinding Anulus (°C)": 34.8, "Suhu Masuk Panas Th1 (°C)": 72.8, "Suhu Keluar Panas Th2 (°C)": 62.2, "Debit Fluida Panas (GPM)": 1.2, "Suhu Masuk Dingin Tc1 (°C)": 28.2, "Suhu Keluar Dingin Tc2 (°C)": 35.0, "Debit Fluida Dingin (GPM)": 1.8},
        {"No": 6, "Fluida Panas": "Air", "Suhu Dinding Dalam (°C)": 62.5, "Suhu Dinding Anulus (°C)": 34.9, "Suhu Masuk Panas Th1 (°C)": 72.0, "Suhu Keluar Panas Th2 (°C)": 62.0, "Debit Fluida Panas (GPM)": 1.2, "Suhu Masuk Dingin Tc1 (°C)": 28.5, "Suhu Keluar Dingin Tc2 (°C)": 34.9, "Debit Fluida Dingin (GPM)": 1.8},
        {"No": 7, "Fluida Panas": "Air", "Suhu Dinding Dalam (°C)": 62.2, "Suhu Dinding Anulus (°C)": 35.0, "Suhu Masuk Panas Th1 (°C)": 71.5, "Suhu Keluar Panas Th2 (°C)": 61.8, "Debit Fluida Panas (GPM)": 1.2, "Suhu Masuk Dingin Tc1 (°C)": 28.7, "Suhu Keluar Dingin Tc2 (°C)": 34.9, "Debit Fluida Dingin (GPM)": 1.8},
        {"No": 8, "Fluida Panas": "Air", "Suhu Dinding Dalam (°C)": 62.0, "Suhu Dinding Anulus (°C)": 35.0, "Suhu Masuk Panas Th1 (°C)": 71.2, "Suhu Keluar Panas Th2 (°C)": 61.7, "Debit Fluida Panas (GPM)": 1.2, "Suhu Masuk Dingin Tc1 (°C)": 28.8, "Suhu Keluar Dingin Tc2 (°C)": 34.8, "Debit Fluida Dingin (GPM)": 1.8},
    ],
    "PP3 Radiasi Intensitas": [
        {"No": 1, "Titik Lokasi": "Titik 1 (Lapangan Terbuka)", "Waktu Pengamatan": "10:00:00", "Intensitas Radiasi (W/m²)": 850.1, "Suhu Lingkungan (°C)": 32.4},
        {"No": 2, "Titik Lokasi": "Titik 2 (Atap Gedung)", "Waktu Pengamatan": "10:00:00", "Intensitas Radiasi (W/m²)": 904.4, "Suhu Lingkungan (°C)": 32.6},
        {"No": 3, "Titik Lokasi": "Titik 3 (Halaman Parkir)", "Waktu Pengamatan": "10:00:00", "Intensitas Radiasi (W/m²)": 824.2, "Suhu Lingkungan (°C)": 32.3},
        {"No": 4, "Titik Lokasi": "Titik 4 (Koridor Semi-Terbuka)", "Waktu Pengamatan": "10:00:00", "Intensitas Radiasi (W/m²)": 412.4, "Suhu Lingkungan (°C)": 30.6},
        {"No": 5, "Titik Lokasi": "Titik 5 (Bawah Pohon)", "Waktu Pengamatan": "10:00:00", "Intensitas Radiasi (W/m²)": 247.0, "Suhu Lingkungan (°C)": 30.0},
        {"No": 6, "Titik Lokasi": "Titik 6 (Teras Lab)", "Waktu Pengamatan": "10:00:00", "Intensitas Radiasi (W/m²)": 532.8, "Suhu Lingkungan (°C)": 31.1},
        {"No": 7, "Titik Lokasi": "Titik 1 (Lapangan Terbuka)", "Waktu Pengamatan": "10:05:00", "Intensitas Radiasi (W/m²)": 876.1, "Suhu Lingkungan (°C)": 32.7},
        {"No": 8, "Titik Lokasi": "Titik 2 (Atap Gedung)", "Waktu Pengamatan": "10:05:00", "Intensitas Radiasi (W/m²)": 939.7, "Suhu Lingkungan (°C)": 32.9},
        {"No": 9, "Titik Lokasi": "Titik 3 (Halaman Parkir)", "Waktu Pengamatan": "10:05:00", "Intensitas Radiasi (W/m²)": 842.8, "Suhu Lingkungan (°C)": 32.5},
        {"No": 10, "Titik Lokasi": "Titik 4 (Koridor Semi-Terbuka)", "Waktu Pengamatan": "10:05:00", "Intensitas Radiasi (W/m²)": 414.5, "Suhu Lingkungan (°C)": 30.8},
        {"No": 11, "Titik Lokasi": "Titik 5 (Bawah Pohon)", "Waktu Pengamatan": "10:05:00", "Intensitas Radiasi (W/m²)": 266.1, "Suhu Lingkungan (°C)": 30.2},
        {"No": 12, "Titik Lokasi": "Titik 6 (Teras Lab)", "Waktu Pengamatan": "10:05:00", "Intensitas Radiasi (W/m²)": 547.0, "Suhu Lingkungan (°C)": 31.3},
        {"No": 13, "Titik Lokasi": "Titik 1 (Lapangan Terbuka)", "Waktu Pengamatan": "10:10:00", "Intensitas Radiasi (W/m²)": 893.5, "Suhu Lingkungan (°C)": 32.9},
        {"No": 14, "Titik Lokasi": "Titik 2 (Atap Gedung)", "Waktu Pengamatan": "10:10:00", "Intensitas Radiasi (W/m²)": 966.0, "Suhu Lingkungan (°C)": 33.2},
        {"No": 15, "Titik Lokasi": "Titik 3 (Halaman Parkir)", "Waktu Pengamatan": "10:10:00", "Intensitas Radiasi (W/m²)": 853.2, "Suhu Lingkungan (°C)": 32.7},
        {"No": 16, "Titik Lokasi": "Titik 4 (Koridor Semi-Terbuka)", "Waktu Pengamatan": "10:10:00", "Intensitas Radiasi (W/m²)": 436.8, "Suhu Lingkungan (°C)": 31.0},
        {"No": 17, "Titik Lokasi": "Titik 5 (Bawah Pohon)", "Waktu Pengamatan": "10:10:00", "Intensitas Radiasi (W/m²)": 266.5, "Suhu Lingkungan (°C)": 30.4},
        {"No": 18, "Titik Lokasi": "Titik 6 (Teras Lab)", "Waktu Pengamatan": "10:10:00", "Intensitas Radiasi (W/m²)": 549.9, "Suhu Lingkungan (°C)": 31.5},
        {"No": 19, "Titik Lokasi": "Titik 1 (Lapangan Terbuka)", "Waktu Pengamatan": "10:15:00", "Intensitas Radiasi (W/m²)": 932.2, "Suhu Lingkungan (°C)": 33.2},
        {"No": 20, "Titik Lokasi": "Titik 2 (Atap Gedung)", "Waktu Pengamatan": "10:15:00", "Intensitas Radiasi (W/m²)": 986.9, "Suhu Lingkungan (°C)": 33.4},
        {"No": 21, "Titik Lokasi": "Titik 3 (Halaman Parkir)", "Waktu Pengamatan": "10:15:00", "Intensitas Radiasi (W/m²)": 888.1, "Suhu Lingkungan (°C)": 33.0},
        {"No": 22, "Titik Lokasi": "Titik 4 (Koridor Semi-Terbuka)", "Waktu Pengamatan": "10:15:00", "Intensitas Radiasi (W/m²)": 455.9, "Suhu Lingkungan (°C)": 31.3},
        {"No": 23, "Titik Lokasi": "Titik 5 (Bawah Pohon)", "Waktu Pengamatan": "10:15:00", "Intensitas Radiasi (W/m²)": 261.4, "Suhu Lingkungan (°C)": 30.5},
        {"No": 24, "Titik Lokasi": "Titik 6 (Teras Lab)", "Waktu Pengamatan": "10:15:00", "Intensitas Radiasi (W/m²)": 563.7, "Suhu Lingkungan (°C)": 31.7},
    ],
    "PP3 Radiasi Benda Hitam": [
        {"No": 1, "Nama Benda": "Pelat Besi Hitam", "Waktu Pengamatan": "0 menit", "Intensitas Radiasi (W/m²)": 840, "Suhu Benda (°C)": 30.0, "Suhu Lingkungan (°C)": 30.2},
        {"No": 2, "Nama Benda": "Pelat Aluminium Hitam", "Waktu Pengamatan": "0 menit", "Intensitas Radiasi (W/m²)": 840, "Suhu Benda (°C)": 30.0, "Suhu Lingkungan (°C)": 30.2},
        {"No": 3, "Nama Benda": "Pelat Tembaga Hitam", "Waktu Pengamatan": "0 menit", "Intensitas Radiasi (W/m²)": 840, "Suhu Benda (°C)": 30.2, "Suhu Lingkungan (°C)": 30.2},
        {"No": 4, "Nama Benda": "Pelat Akrilik Hitam", "Waktu Pengamatan": "0 menit", "Intensitas Radiasi (W/m²)": 840, "Suhu Benda (°C)": 30.3, "Suhu Lingkungan (°C)": 30.2},
        {"No": 5, "Nama Benda": "Pelat Kayu Hitam", "Waktu Pengamatan": "0 menit", "Intensitas Radiasi (W/m²)": 840, "Suhu Benda (°C)": 30.3, "Suhu Lingkungan (°C)": 30.2},
        {"No": 6, "Nama Benda": "Pelat Besi Hitam", "Waktu Pengamatan": "10 menit", "Intensitas Radiasi (W/m²)": 865, "Suhu Benda (°C)": 37.5, "Suhu Lingkungan (°C)": 30.6},
        {"No": 7, "Nama Benda": "Pelat Aluminium Hitam", "Waktu Pengamatan": "10 menit", "Intensitas Radiasi (W/m²)": 865, "Suhu Benda (°C)": 38.5, "Suhu Lingkungan (°C)": 30.6},
        {"No": 8, "Nama Benda": "Pelat Tembaga Hitam", "Waktu Pengamatan": "10 menit", "Intensitas Radiasi (W/m²)": 865, "Suhu Benda (°C)": 39.3, "Suhu Lingkungan (°C)": 30.6},
        {"No": 9, "Nama Benda": "Pelat Akrilik Hitam", "Waktu Pengamatan": "10 menit", "Intensitas Radiasi (W/m²)": 865, "Suhu Benda (°C)": 36.0, "Suhu Lingkungan (°C)": 30.6},
        {"No": 10, "Nama Benda": "Pelat Kayu Hitam", "Waktu Pengamatan": "10 menit", "Intensitas Radiasi (W/m²)": 865, "Suhu Benda (°C)": 35.8, "Suhu Lingkungan (°C)": 30.6},
        {"No": 11, "Nama Benda": "Pelat Besi Hitam", "Waktu Pengamatan": "20 menit", "Intensitas Radiasi (W/m²)": 890, "Suhu Benda (°C)": 41.3, "Suhu Lingkungan (°C)": 31.0},
        {"No": 12, "Nama Benda": "Pelat Aluminium Hitam", "Waktu Pengamatan": "20 menit", "Intensitas Radiasi (W/m²)": 890, "Suhu Benda (°C)": 42.8, "Suhu Lingkungan (°C)": 31.0},
        {"No": 13, "Nama Benda": "Pelat Tembaga Hitam", "Waktu Pengamatan": "20 menit", "Intensitas Radiasi (W/m²)": 890, "Suhu Benda (°C)": 43.5, "Suhu Lingkungan (°C)": 31.0},
        {"No": 14, "Nama Benda": "Pelat Akrilik Hitam", "Waktu Pengamatan": "20 menit", "Intensitas Radiasi (W/m²)": 890, "Suhu Benda (°C)": 39.5, "Suhu Lingkungan (°C)": 31.0},
        {"No": 15, "Nama Benda": "Pelat Kayu Hitam", "Waktu Pengamatan": "20 menit", "Intensitas Radiasi (W/m²)": 890, "Suhu Benda (°C)": 37.9, "Suhu Lingkungan (°C)": 31.0},
        {"No": 16, "Nama Benda": "Pelat Besi Hitam", "Waktu Pengamatan": "30 menit", "Intensitas Radiasi (W/m²)": 905, "Suhu Benda (°C)": 43.6, "Suhu Lingkungan (°C)": 31.4},
        {"No": 17, "Nama Benda": "Pelat Aluminium Hitam", "Waktu Pengamatan": "30 menit", "Intensitas Radiasi (W/m²)": 905, "Suhu Benda (°C)": 45.7, "Suhu Lingkungan (°C)": 31.4},
        {"No": 18, "Nama Benda": "Pelat Tembaga Hitam", "Waktu Pengamatan": "30 menit", "Intensitas Radiasi (W/m²)": 905, "Suhu Benda (°C)": 46.4, "Suhu Lingkungan (°C)": 31.4},
        {"No": 19, "Nama Benda": "Pelat Akrilik Hitam", "Waktu Pengamatan": "30 menit", "Intensitas Radiasi (W/m²)": 905, "Suhu Benda (°C)": 41.1, "Suhu Lingkungan (°C)": 31.4},
        {"No": 20, "Nama Benda": "Pelat Kayu Hitam", "Waktu Pengamatan": "30 menit", "Intensitas Radiasi (W/m²)": 905, "Suhu Benda (°C)": 39.2, "Suhu Lingkungan (°C)": 31.4},
        {"No": 21, "Nama Benda": "Pelat Besi Hitam", "Waktu Pengamatan": "40 menit", "Intensitas Radiasi (W/m²)": 895, "Suhu Benda (°C)": 44.6, "Suhu Lingkungan (°C)": 31.8},
        {"No": 22, "Nama Benda": "Pelat Aluminium Hitam", "Waktu Pengamatan": "40 menit", "Intensitas Radiasi (W/m²)": 895, "Suhu Benda (°C)": 47.3, "Suhu Lingkungan (°C)": 31.8},
        {"No": 23, "Nama Benda": "Pelat Tembaga Hitam", "Waktu Pengamatan": "40 menit", "Intensitas Radiasi (W/m²)": 895, "Suhu Benda (°C)": 48.1, "Suhu Lingkungan (°C)": 31.8},
        {"No": 24, "Nama Benda": "Pelat Akrilik Hitam", "Waktu Pengamatan": "40 menit", "Intensitas Radiasi (W/m²)": 895, "Suhu Benda (°C)": 42.1, "Suhu Lingkungan (°C)": 31.8},
        {"No": 25, "Nama Benda": "Pelat Kayu Hitam", "Waktu Pengamatan": "40 menit", "Intensitas Radiasi (W/m²)": 895, "Suhu Benda (°C)": 40.6, "Suhu Lingkungan (°C)": 31.8},
    ],
    "PP3 Radiasi Solar PV": [
        {"No": 1, "Waktu Pengamatan": "09:30:00", "Suhu Lingkungan (°C)": 28.5, "Suhu Panel (°C)": 43.9, "Iradiasi Surya (W/m²)": 640, "Tegangan Output (V)": 20.13, "Arus Output (A)": 2.06},
        {"No": 2, "Waktu Pengamatan": "09:45:00", "Suhu Lingkungan (°C)": 29.1, "Suhu Panel (°C)": 46.1, "Iradiasi Surya (W/m²)": 710, "Tegangan Output (V)": 19.92, "Arus Output (A)": 2.23},
        {"No": 3, "Waktu Pengamatan": "10:00:00", "Suhu Lingkungan (°C)": 29.8, "Suhu Panel (°C)": 48.6, "Iradiasi Surya (W/m²)": 785, "Tegangan Output (V)": 19.80, "Arus Output (A)": 2.48},
        {"No": 4, "Waktu Pengamatan": "10:15:00", "Suhu Lingkungan (°C)": 30.4, "Suhu Panel (°C)": 50.7, "Iradiasi Surya (W/m²)": 845, "Tegangan Output (V)": 19.66, "Arus Output (A)": 2.71},
        {"No": 5, "Waktu Pengamatan": "10:30:00", "Suhu Lingkungan (°C)": 31.0, "Suhu Panel (°C)": 52.8, "Iradiasi Surya (W/m²)": 910, "Tegangan Output (V)": 19.45, "Arus Output (A)": 2.92},
        {"No": 6, "Waktu Pengamatan": "10:45:00", "Suhu Lingkungan (°C)": 31.6, "Suhu Panel (°C)": 54.5, "Iradiasi Surya (W/m²)": 955, "Tegangan Output (V)": 19.41, "Arus Output (A)": 3.06},
        {"No": 7, "Waktu Pengamatan": "11:00:00", "Suhu Lingkungan (°C)": 32.1, "Suhu Panel (°C)": 55.6, "Iradiasi Surya (W/m²)": 980, "Tegangan Output (V)": 19.35, "Arus Output (A)": 3.21},
        {"No": 8, "Waktu Pengamatan": "11:15:00", "Suhu Lingkungan (°C)": 32.0, "Suhu Panel (°C)": 54.6, "Iradiasi Surya (W/m²)": 940, "Tegangan Output (V)": 19.44, "Arus Output (A)": 3.02},
    ],
}


# ---------------------------------------------------------------------------
# GAYA ANTARMUKA: PRECISION LABORATORY INSTRUMENTATION (ZERO AI SLOP)
# ---------------------------------------------------------------------------
def inject_instrumentation_css() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');

        :root {
            --bg-canvas: #F5F7FA;
            --bg-surface: #FFFFFF;
            --bg-subtle: #EEF2F6;
            --border-hairline: #D5DCE4;
            --border-strong: #94A3B8;
            --text-primary: #0F172A;
            --text-secondary: #475569;
            --text-muted: #64748B;
            --accent-primary: #1E3A8A;
            --accent-hover: #1D4ED8;
            --accent-tint: #EFF6FF;
            --status-ok: #0F766E;
            --status-ok-bg: #F0FDFA;
            --status-warn: #B45309;
            --status-warn-bg: #FFFBEB;
        }

        html, body, [class*="css"] {
            font-family: 'IBM Plex Sans', -apple-system, BlinkMacSystemFont, sans-serif;
            color: var(--text-primary);
        }

        .stApp {
            background-color: var(--bg-canvas);
        }

        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
            max-width: 1400px;
        }

        /* Sidebar */
        section[data-testid="stSidebar"] {
            background-color: var(--bg-surface);
            border-right: 1px solid var(--border-hairline);
        }

        /* Header Workstation */
        .lab-header {
            background: var(--bg-surface);
            border: 1px solid var(--border-hairline);
            border-left: 4px solid var(--accent-primary);
            border-radius: 4px;
            padding: 1.1rem 1.4rem;
            margin-bottom: 1rem;
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            flex-wrap: wrap;
            gap: 1rem;
        }

        .lab-kicker {
            font-family: 'IBM Plex Mono', monospace;
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: var(--accent-primary);
            margin-bottom: 0.25rem;
        }

        .lab-title {
            font-size: 1.45rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: var(--text-primary);
            line-height: 1.2;
            margin: 0;
        }

        .lab-meta {
            font-size: 0.82rem;
            color: var(--text-secondary);
            margin-top: 0.3rem;
        }

        .status-pill {
            font-family: 'IBM Plex Mono', monospace;
            font-size: 0.74rem;
            font-weight: 500;
            padding: 0.32rem 0.65rem;
            border-radius: 3px;
            border: 1px solid var(--border-hairline);
            background: var(--bg-subtle);
            color: var(--text-primary);
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
        }

        .status-dot {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background-color: var(--status-ok);
            display: inline-block;
        }

        /* Channel Cards */
        .channel-card {
            background: var(--bg-surface);
            border: 1px solid var(--border-hairline);
            border-radius: 4px;
            padding: 0.85rem 0.95rem;
            margin-bottom: 0.45rem;
            transition: border-color 0.15s ease;
        }

        .channel-card.active {
            border-color: var(--accent-primary);
            border-top: 3px solid var(--accent-primary);
            background: var(--accent-tint);
        }

        .channel-code {
            font-family: 'IBM Plex Mono', monospace;
            font-size: 0.70rem;
            font-weight: 600;
            color: var(--text-muted);
            letter-spacing: 0.05em;
        }

        .channel-card.active .channel-code {
            color: var(--accent-primary);
        }

        .channel-name {
            font-size: 0.95rem;
            font-weight: 700;
            color: var(--text-primary);
            margin: 0.15rem 0;
        }

        .channel-unit {
            font-family: 'IBM Plex Mono', monospace;
            font-size: 0.82rem;
            color: var(--text-secondary);
        }

        /* Panel Seksi */
        .section-banner {
            border-bottom: 1px solid var(--border-hairline);
            padding-bottom: 0.45rem;
            margin: 1.1rem 0 0.85rem 0;
            display: flex;
            justify-content: space-between;
            align-items: baseline;
        }

        .section-banner h3 {
            font-size: 1.02rem;
            font-weight: 700;
            letter-spacing: -0.01em;
            margin: 0;
            color: var(--text-primary);
        }

        .section-tag {
            font-family: 'IBM Plex Mono', monospace;
            font-size: 0.72rem;
            color: var(--text-muted);
        }

        /* Formula Box */
        .formula-strip {
            background: var(--bg-surface);
            border: 1px solid var(--border-hairline);
            border-left: 3px solid var(--border-strong);
            border-radius: 3px;
            padding: 0.65rem 0.9rem;
            font-family: 'IBM Plex Mono', monospace;
            font-size: 0.80rem;
            color: var(--text-secondary);
            margin-bottom: 0.85rem;
        }

        /* Metric Readouts */
        div[data-testid="stMetric"] {
            background: var(--bg-surface);
            border: 1px solid var(--border-hairline);
            border-radius: 4px;
            padding: 0.75rem 0.9rem;
        }

        div[data-testid="stMetric"] label {
            font-size: 0.76rem !important;
            font-weight: 600 !important;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: var(--text-muted) !important;
        }

        div[data-testid="stMetricValue"] {
            font-family: 'IBM Plex Mono', monospace !important;
            font-variant-numeric: tabular-nums;
            font-size: 1.32rem !important;
            font-weight: 600 !important;
            color: var(--text-primary) !important;
        }

        /* Buttons */
        .stButton > button {
            border-radius: 4px;
            font-weight: 600;
            font-size: 0.84rem;
            letter-spacing: 0.01em;
        }

        /* Footer */
        .lab-footer {
            border-top: 1px solid var(--border-hairline);
            margin-top: 2rem;
            padding-top: 0.85rem;
            display: flex;
            justify-content: space-between;
            flex-wrap: wrap;
            font-size: 0.78rem;
            color: var(--text-muted);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# UTILITAS PARSING & SINKRONISASI BASIS DATA (13 LEMBAR KERJA)
# ---------------------------------------------------------------------------
def normalize_numeric_columns(df: pd.DataFrame, exclude_cols: list[str]) -> pd.DataFrame:
    cleaned = df.copy()
    for col in cleaned.columns:
        if col in exclude_cols:
            continue
        if cleaned[col].dtype == object:
            s = cleaned[col].astype(str).str.strip().str.replace(",", ".", regex=False)
            num = pd.to_numeric(s, errors="coerce")
            if num.notna().sum() >= max(1, int(len(cleaned) * 0.6)):
                cleaned[col] = num
    return cleaned


def build_konversi_from_pengukuran(df_pengukuran: pd.DataFrame) -> pd.DataFrame:
    df = df_pengukuran.copy()
    out = pd.DataFrame()
    out["No"] = df["No"]
    out["Waktu Aktual"] = df["Waktu Aktual"]
    out["Interval Waktu (detik)"] = df["Interval Waktu (detik)"]
    out["Suhu (°C)"] = df["Suhu (°C)"]
    out["Suhu (°F)"] = (df["Suhu (°C)"] * 9.0 / 5.0 + 32.0).round(3)
    out["Suhu (K)"] = (df["Suhu (°C)"] + 273.15).round(2)
    out["Tekanan (Pa)"] = df["Tekanan (Pa)"]
    out["Tekanan (kPa)"] = (df["Tekanan (Pa)"] / 1000.0).round(5)
    out["Tekanan (bar)"] = (df["Tekanan (Pa)"] / 100000.0).round(5)
    out["Arus Listrik (A)"] = df["Arus Listrik (A)"]
    out["Arus Listrik (mA)"] = (df["Arus Listrik (A)"] * 1000.0).round(1)
    out["Tegangan Listrik (V)"] = df["Tegangan Listrik (V)"]
    out["Tegangan Listrik (mV)"] = (df["Tegangan Listrik (V)"] * 1000.0).round(1)
    out["Daya Listrik (W)"] = df["Daya Listrik (W)"]
    out["Daya Listrik (kW)"] = (df["Daya Listrik (W)"] / 1000.0).round(5)
    return out


@st.cache_data(ttl=120, show_spinner=False)
def fetch_google_sheet_tab(spreadsheet_id: str, sheet_name: str) -> pd.DataFrame:
    encoded_sheet = quote(sheet_name)
    url = f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/gviz/tq?tqx=out:csv&sheet={encoded_sheet}"
    df = pd.read_csv(url)
    df.columns = [str(c).strip() for c in df.columns]
    return df


def load_all_sheets(source_mode: str, uploaded_file=None) -> tuple[dict[str, pd.DataFrame], str]:
    datasets: dict[str, pd.DataFrame] = {}
    status_label = ""

    if source_mode == "Berkas Lokal (Unggahan .xlsx / .csv)" and uploaded_file is not None:
        fname = uploaded_file.name.lower()
        if fname.endswith(".xlsx") or fname.endswith(".xls"):
            xls = pd.ExcelFile(uploaded_file)
            for sheet_name in SHEET_REGISTRY:
                if sheet_name in xls.sheet_names:
                    datasets[sheet_name] = pd.read_excel(xls, sheet_name=sheet_name)
            status_label = f"BERKAS EXCEL: {uploaded_file.name}"
        elif fname.endswith(".csv"):
            df_csv = pd.read_csv(uploaded_file)
            matched = False
            for sheet_name, default_csv in SHEET_REGISTRY.items():
                if sheet_name.lower().replace(" ", "_") in fname or sheet_name.lower() in fname:
                    datasets[sheet_name] = df_csv
                    matched = True
                    break
            if not matched:
                datasets["Data Pengukuran"] = df_csv
            status_label = f"BERKAS CSV: {uploaded_file.name}"

    elif source_mode == "Google Spreadsheet Live":
        success_count = 0
        for sheet_name in SHEET_REGISTRY:
            try:
                df_tab = fetch_google_sheet_tab(SPREADSHEET_ID, sheet_name)
                if not df_tab.empty:
                    datasets[sheet_name] = df_tab
                    success_count += 1
            except Exception:
                pass
        if success_count == len(SHEET_REGISTRY):
            status_label = "GOOGLE SPREADSHEET LIVE · 13 TAB TERSINKRON"
        elif success_count > 0:
            status_label = f"GOOGLE SPREADSHEET PARSIAL · {success_count}/13 TAB"

    # Lengkapi tab yang belum terisi dari CSV direktori kerja atau data cadangan bawaan
    local_hits = 0
    for sheet_name, local_csv in SHEET_REGISTRY.items():
        if sheet_name not in datasets:
            try:
                datasets[sheet_name] = pd.read_csv(local_csv)
                local_hits += 1
            except Exception:
                if sheet_name == "Konversi Satuan":
                    base_df = datasets.get("Data Pengukuran", pd.DataFrame(EMBEDDED_FALLBACK["Data Pengukuran"]))
                    datasets[sheet_name] = build_konversi_from_pengukuran(base_df)
                else:
                    datasets[sheet_name] = pd.DataFrame(EMBEDDED_FALLBACK[sheet_name])

    if not status_label:
        status_label = (
            "BASIS DATA LOKAL · 13 TAB TERVERIFIKASI"
            if local_hits == len(SHEET_REGISTRY)
            else "BASIS DATA BAWAAN · 13 TAB TERSTRUKTUR"
        )

    # Normalisasi tipe numerik untuk seluruh 13 sheet
    text_columns = ["Waktu Aktual", "Jenis Pipa", "Kondisi Katup", "Jenis Bendung", "Fluida Panas", "Titik Lokasi", "Waktu Pengamatan", "Nama Benda"]
    for sheet_name in datasets:
        df = datasets[sheet_name].copy()
        df.columns = [str(c).strip() for c in df.columns]
        datasets[sheet_name] = normalize_numeric_columns(df, exclude_cols=text_columns)

    return datasets, status_label


# ---------------------------------------------------------------------------
# FUNGSI KONVERSI & SIMULASI SENSOR
# ---------------------------------------------------------------------------
def convert_unit(value: float, variable: str, target_unit: str) -> float:
    source = CHANNEL_CONFIG[variable]["source_unit"]
    if source == target_unit:
        return float(value)
    rules = {
        ("Suhu", "°C", "°F"): lambda x: x * 9.0 / 5.0 + 32.0,
        ("Suhu", "°C", "K"): lambda x: x + 273.15,
        ("Tekanan", "Pa", "kPa"): lambda x: x / 1000.0,
        ("Tekanan", "Pa", "bar"): lambda x: x / 100000.0,
        ("Arus Listrik", "A", "mA"): lambda x: x * 1000.0,
        ("Tegangan Listrik", "V", "mV"): lambda x: x * 1000.0,
        ("Daya Listrik", "W", "kW"): lambda x: x / 1000.0,
    }
    return float(rules[(variable, source, target_unit)](value))


def simulate_sensor_reading(variable: str, sample_idx: int, sensor_name: str) -> float:
    cfg = CHANNEL_CONFIG[variable]
    noise_limit, resolution, _ = SENSOR_OPTIONS[variable][sensor_name]
    trend = (sample_idx - 1) * cfg["variation"] * 0.08
    noise = random.uniform(-noise_limit, noise_limit)
    val = max(cfg["min"], min(cfg["max"], cfg["base"] + trend + noise))
    return round(round(val / resolution) * resolution, 6)


def style_plotly_figure(fig: go.Figure, title: str, x_title: str, y_title: str, height: int = 380) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        title=dict(text=title, font=dict(family="IBM Plex Sans", size=14, color="#0F172A"), x=0.01),
        xaxis=dict(
            title=dict(text=x_title, font=dict(size=12, color="#334155")),
            showgrid=True,
            gridcolor="#E2E8F0",
            linecolor="#94A3B8",
            tickfont=dict(family="IBM Plex Mono", size=11, color="#334155"),
        ),
        yaxis=dict(
            title=dict(text=y_title, font=dict(size=12, color="#334155")),
            showgrid=True,
            gridcolor="#E2E8F0",
            linecolor="#94A3B8",
            tickfont=dict(family="IBM Plex Mono", size=11, color="#334155"),
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            font=dict(size=11, color="#334155"),
        ),
        hovermode="x unified",
        height=height,
        margin=dict(l=20, r=20, t=55, b=25),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
    )
    return fig


def section_header(title: str, tag: str) -> None:
    st.markdown(
        f'<div class="section-banner"><h3>{title}</h3><span class="section-tag">{tag}</span></div>',
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# INISIALISASI STATE & SIDEBAR KONTROL SUMBER DATA
# ---------------------------------------------------------------------------
inject_instrumentation_css()

with st.sidebar:
    st.markdown("**KONFIGURASI BASIS DATA**")
    data_source = st.radio(
        "Sumber Data Aktif",
        [
            "Google Spreadsheet Live",
            "Basis Data Terpadu (Lokal)",
            "Berkas Lokal (Unggahan .xlsx / .csv)",
        ],
        index=0,
    )
    uploaded_db = None
    if data_source == "Berkas Lokal (Unggahan .xlsx / .csv)":
        uploaded_db = st.file_uploader("Pilih berkas .xlsx atau .csv", type=["xlsx", "xls", "csv"])

    if st.button("Segarkan Sinkronisasi Data", use_container_width=True):
        st.cache_data.clear()
        st.session_state.pop("active_datasets", None)
        st.rerun()

    st.markdown("---")
    st.markdown("**STRUKTUR 13 LEMBAR KERJA**")
    st.caption(
        "Terhubung dengan skema tab terbaru: Data Pengukuran, Konversi Satuan, MF1 Venturi, "
        "MF2 Rugi Pipa Material, MF2 Rugi Pipa Katup, MF3 Fan Venturi, MF3 Fan Pitot, "
        "MF4 Saluran Terbuka, PP1 Konduksi, PP2 Konveksi HE, PP3 Radiasi Intensitas, "
        "PP3 Radiasi Benda Hitam, dan PP3 Radiasi Solar PV."
    )

if "active_datasets" not in st.session_state or st.session_state.get("last_source_mode") != data_source or uploaded_db is not None:
    loaded_data, db_status = load_all_sheets(data_source, uploaded_db)
    st.session_state.active_datasets = loaded_data
    st.session_state.db_status = db_status
    st.session_state.last_source_mode = data_source

datasets: dict[str, pd.DataFrame] = st.session_state.active_datasets
db_status: str = st.session_state.db_status

# ---------------------------------------------------------------------------
# HEADER WORKSTATION UTAMA
# ---------------------------------------------------------------------------
st.markdown(
    f"""
    <div class="lab-header">
        <div>
            <div class="lab-kicker">LABORATORIUM TEKNIK KONVERSI ENERGI · POLITEKNIK NEGERI BANDUNG</div>
            <h1 class="lab-title">Smart Measurement System</h1>
            <div class="lab-meta">Sistem Akuisisi Data, Konversi Satuan Teknik, dan Analisis Pengujian Mekanika Fluida &amp; Perpindahan Panas · Tim Penyusun: Althaaf Ar Rachman &amp; Muhammad Bima At-Taki</div>
        </div>
        <div>
            <div class="status-pill"><span class="status-dot"></span>{db_status}</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

nav_mode = st.radio(
    "Navigasi Modul",
    [
        "1. Akuisisi & Konversi Satuan",
        "2. Mekanika Fluida (MF1–MF4)",
        "3. Perpindahan Panas (PP1–PP3)",
        "4. Inspeksi & Editor Basis Data",
    ],
    horizontal=True,
    label_visibility="collapsed",
)

# ===========================================================================
# MODUL 1: AKUISISI & KONVERSI SATUAN (Data Pengukuran & Konversi Satuan)
# ===========================================================================
if nav_mode == "1. Akuisisi & Konversi Satuan":
    section_header("Seleksi Kanal Pengukuran", "TAB: DATA PENGUKURAN · KONVERSI SATUAN")

    if "selected_channel" not in st.session_state:
        st.session_state.selected_channel = "Suhu"

    df_ukur = datasets["Data Pengukuran"]
    df_konv = datasets["Konversi Satuan"]

    ch_cols = st.columns(5)
    for col, (ch_name, ch_meta) in zip(ch_cols, CHANNEL_CONFIG.items()):
        is_active = st.session_state.selected_channel == ch_name
        latest_val = df_ukur[ch_meta["col"]].iloc[-1] if ch_meta["col"] in df_ukur.columns and not df_ukur.empty else ch_meta["base"]
        with col:
            st.markdown(
                f"""
                <div class="channel-card {'active' if is_active else ''}">
                    <div class="channel-code">{ch_meta['code']}</div>
                    <div class="channel-name">{ch_name}</div>
                    <div class="channel-unit">{latest_val:.3f} {ch_meta['source_unit']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button(f"Aktifkan {ch_name}", key=f"btn_ch_{ch_name}", use_container_width=True):
                st.session_state.selected_channel = ch_name
                st.rerun()

    variable = st.session_state.selected_channel
    cfg = CHANNEL_CONFIG[variable]

    left_col, right_col = st.columns([1.05, 2.15], gap="large")

    with left_col:
        section_header("Parameter Akuisisi", cfg["code"])
        acq_mode = st.radio(
            "Sumber Pembacaan",
            ["Data Rekaman Basis Data", "Simulator Sensor Terkalibrasi"],
            key="acq_mode_radio",
        )
        sensor_name = st.selectbox(
            "Model Transduser / Sensor",
            list(SENSOR_OPTIONS[variable].keys()),
            key=f"sensor_sel_{variable}",
        )
        noise_lim, res_val, sensor_desc = SENSOR_OPTIONS[variable][sensor_name]
        st.caption(f"{sensor_desc} | Noise: ±{noise_lim} {cfg['source_unit']} | Resolusi: {res_val} {cfg['source_unit']}")

        target_unit = st.selectbox("Satuan Keluaran Konversi", cfg["units"], key=f"unit_sel_{variable}")

        if acq_mode == "Simulator Sensor Terkalibrasi":
            sample_count = st.number_input("Jumlah Sampel", min_value=5, max_value=300, value=15, step=1)
            interval_sec = st.number_input("Interval Cuplik (detik)", min_value=0.5, max_value=600.0, value=5.0, step=0.5)
            realtime_sim = st.checkbox("Eksekusi sesuai jeda waktu nyata", value=False)
            c_run, c_rst = st.columns(2)
            run_sim = c_run.button("Mulai Akuisisi", type="primary", use_container_width=True)
            rst_sim = c_rst.button("Reset Simulasi", use_container_width=True)

            if rst_sim:
                st.session_state.pop("sim_df", None)
                st.rerun()

            if run_sim:
                rows = []
                prog = st.progress(0, text="Mengambil cuplikan kanal...")
                for idx in range(1, int(sample_count) + 1):
                    if realtime_sim and idx > 1:
                        time.sleep(float(interval_sec))
                    raw_v = simulate_sensor_reading(variable, idx, sensor_name)
                    conv_v = convert_unit(raw_v, variable, target_unit)
                    rows.append({
                        "No": idx,
                        "Waktu (detik)": round((idx - 1) * float(interval_sec), 2),
                        "Variabel": variable,
                        "Sensor": sensor_name,
                        f"Nilai Asli ({cfg['source_unit']})": raw_v,
                        f"Nilai Konversi ({target_unit})": round(conv_v, 6),
                    })
                    prog.progress(idx / int(sample_count), text=f"Sampel {idx}/{int(sample_count)} terekam")
                st.session_state.sim_df = pd.DataFrame(rows)
                st.session_state.sim_var = variable
                st.session_state.sim_unit = target_unit

    with right_col:
        section_header(f"Telemetri & Kurva {variable} ({target_unit})", f"SATUAN SUMBER: {cfg['source_unit']}")

        if acq_mode == "Data Rekaman Basis Data":
            raw_series = df_ukur[cfg["col"]]
            conv_col_name = cfg["conv_cols"][target_unit]
            if conv_col_name in df_konv.columns:
                converted_series = df_konv[conv_col_name]
            else:
                converted_series = raw_series.apply(lambda v: convert_unit(v, variable, target_unit))

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Jumlah Rekaman", f"{len(converted_series)} titik")
            m2.metric("Nilai Minimum", f"{converted_series.min():.4f} {target_unit}")
            m3.metric("Nilai Maksimum", f"{converted_series.max():.4f} {target_unit}")
            m4.metric("Nilai Rata-Rata", f"{converted_series.mean():.4f} {target_unit}")

            plot_df = pd.DataFrame({
                "Waktu Aktual": df_ukur["Waktu Aktual"],
                f"{variable} ({target_unit})": converted_series,
            })
            fig = px.line(
                plot_df,
                x="Waktu Aktual",
                y=f"{variable} ({target_unit})",
                markers=True,
            )
            fig.update_traces(line=dict(color="#1E3A8A", width=2.2), marker=dict(size=6, color="#1D4ED8"))
            style_plotly_figure(fig, f"Profil Waktu {variable} — Basis Data Terkini", "Waktu Aktual", f"{variable} ({target_unit})")
            st.plotly_chart(fig, use_container_width=True)

            # Tabel ringkas konversi multi-satuan untuk kanal aktif
            available_conv_cols = ["No", "Waktu Aktual", "Interval Waktu (detik)"] + [
                c for c in cfg["conv_cols"].values() if c in df_konv.columns
            ]
            st.dataframe(df_konv[available_conv_cols], use_container_width=True, hide_index=True)

        else:
            sim_df = st.session_state.get("sim_df")
            if sim_df is not None and not sim_df.empty:
                val_col = [c for c in sim_df.columns if c.startswith("Nilai Konversi")][0]
                u_lbl = st.session_state.get("sim_unit", target_unit)
                s_vals = sim_df[val_col]

                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Sampel Valid", f"{len(sim_df)} titik")
                m2.metric("Minimum", f"{s_vals.min():.4f} {u_lbl}")
                m3.metric("Maksimum", f"{s_vals.max():.4f} {u_lbl}")
                m4.metric("Rata-Rata", f"{s_vals.mean():.4f} {u_lbl}")

                fig = px.line(sim_df, x="Waktu (detik)", y=val_col, markers=True)
                fig.update_traces(line=dict(color="#0F766E", width=2.2), marker=dict(size=6, color="#0F766E"))
                style_plotly_figure(fig, f"Respons Simulasi Sensor {sensor_name}", "Waktu (detik)", val_col)
                st.plotly_chart(fig, use_container_width=True)
                st.dataframe(sim_df, use_container_width=True, hide_index=True)
            else:
                st.info("Pilih model sensor dan tekan 'Mulai Akuisisi' pada panel kiri untuk menjalankan simulasi cuplikan.")


# ===========================================================================
# MODUL 2: PRAKTIKUM MEKANIKA FLUIDA (MF1 – MF4)
# ===========================================================================
elif nav_mode == "2. Mekanika Fluida (MF1–MF4)":
    mf_tab = st.tabs([
        "MF1 · Venturi Meter",
        "MF2 · Rugi Aliran Pipa",
        "MF3 · Karakteristik Mesin Fan",
        "MF4 · Saluran Terbuka",
    ])

    # --- MF1 VENTURI ---
    with mf_tab[0]:
        section_header("Pengukuran Laju Aliran dengan Venturi Meter", "TAB: MF1 VENTURI")
        st.markdown(
            '<div class="formula-strip">Persamaan Kontinuitas &amp; Bernoulli: Q_teori = A₁·A₂ · √(2·g·Δh / (A₁² − A₂²)) &nbsp;|&nbsp; Koefisien Debit: C_d = Q_orifice / Q_teori</div>',
            unsafe_allow_html=True,
        )

        p1, p2, p3 = st.columns(3)
        d1_mm = p1.number_input("Diameter Masuk Venturi D₁ (mm)", min_value=10.0, max_value=150.0, value=38.0, step=0.5)
        d2_mm = p2.number_input("Diameter Leher Venturi D₂ (mm)", min_value=5.0, max_value=100.0, value=24.0, step=0.5)
        g_acc = p3.number_input("Percepatan Gravitasi g (m/s²)", min_value=9.70, max_value=9.90, value=9.81, step=0.01)

        df_mf1 = datasets["MF1 Venturi"].copy()
        d1_m, d2_m = d1_mm / 1000.0, d2_mm / 1000.0
        a1 = math.pi * (d1_m ** 2) / 4.0
        a2 = math.pi * (d2_m ** 2) / 4.0

        df_mf1["Debit Teori (m³/s)"] = (
            a1 * a2 * np.sqrt((2.0 * g_acc * df_mf1["Beda Tinggi Venturi (m)"]) / max(1e-12, (a1 ** 2 - a2 ** 2)))
        ).round(6)
        df_mf1["Koefisien Debit Cd"] = (df_mf1["Debit Orifice (m³/s)"] / df_mf1["Debit Teori (m³/s)"]).round(4)
        df_mf1["Kecepatan Pipa v₁ (m/s)"] = (df_mf1["Debit Orifice (m³/s)"] / a1).round(4)
        # Viskositas kinematik air terhadap suhu (°C) menggunakan korelasi empiris
        nu_air = 1.787e-6 / (1.0 + 0.0337 * df_mf1["Suhu Air (°C)"] + 0.000221 * (df_mf1["Suhu Air (°C)"] ** 2))
        df_mf1["Bilangan Reynolds Re"] = ((df_mf1["Kecepatan Pipa v₁ (m/s)"] * d1_m) / nu_air).round(0)

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Debit Maksimum (Orifice)", f"{df_mf1['Debit Orifice (m³/s)'].max():.6f} m³/s")
        k2.metric("Beda Tinggi Δh Maksimum", f"{df_mf1['Beda Tinggi Venturi (m)'].max():.3f} m")
        k3.metric("Rata-Rata Koefisien Cd", f"{df_mf1['Koefisien Debit Cd'].mean():.4f}")
        k4.metric("Rentang Reynolds Re", f"{int(df_mf1['Bilangan Reynolds Re'].min()):,} – {int(df_mf1['Bilangan Reynolds Re'].max()):,}")

        c_left, c_right = st.columns(2)
        with c_left:
            fig_q = go.Figure()
            fig_q.add_trace(go.Scatter(
                x=df_mf1["Beda Tinggi Venturi (m)"],
                y=df_mf1["Debit Orifice (m³/s)"],
                mode="lines+markers",
                name="Debit Aktual Orifice (m³/s)",
                line=dict(color="#1E3A8A", width=2.2),
            ))
            fig_q.add_trace(go.Scatter(
                x=df_mf1["Beda Tinggi Venturi (m)"],
                y=df_mf1["Debit Teori (m³/s)"],
                mode="lines+markers",
                name="Debit Teoretis Venturi (m³/s)",
                line=dict(color="#0F766E", width=2.2, dash="dash"),
            ))
            style_plotly_figure(fig_q, "Kurva Karakteristik Debit Q terhadap Beda Tinggi Δh", "Beda Tinggi Venturi Δh (m)", "Debit Aliran Q (m³/s)")
            st.plotly_chart(fig_q, use_container_width=True)

        with c_right:
            fig_rpm = px.line(
                df_mf1,
                x="Kecepatan Pompa (rpm)",
                y="Koefisien Debit Cd",
                markers=True,
            )
            fig_rpm.update_traces(line=dict(color="#B45309", width=2.2), marker=dict(size=7))
            style_plotly_figure(fig_rpm, "Stabilitas Koefisien Debit Cd terhadap Putaran Pompa", "Kecepatan Pompa (rpm)", "Koefisien Debit Cd")
            st.plotly_chart(fig_rpm, use_container_width=True)

        st.dataframe(df_mf1, use_container_width=True, hide_index=True)

    # --- MF2 RUGI PIPA MATERIAL & KATUP ---
    with mf_tab[1]:
        section_header("Pengujian Rugi-Rugi Aliran pada Pipa", "TAB: MF2 RUGI PIPA MATERIAL · MF2 RUGI PIPA KATUP")
        st.markdown(
            '<div class="formula-strip">Head Loss Mayor (Darcy-Weisbach): h_f = ΔP / (ρ·g) = f · (L / D) · (v² / 2g) &nbsp;|&nbsp; Rugi Minor Katup: h_L = K_L · (v² / 2g)</div>',
            unsafe_allow_html=True,
        )

        sub_mf2 = st.radio(
            "Variasi Pengujian Pipa",
            ["Variasi Material Pipa (Mayor)", "Variasi Bukaan Katup (Minor)"],
            horizontal=True,
        )
        rho_air = 997.0
        g_val = 9.81

        if sub_mf2 == "Variasi Material Pipa (Mayor)":
            df_mat = datasets["MF2 Rugi Pipa Material"].copy()
            df_mat["Beda Tekanan ΔP (Pa)"] = ((df_mat["Tekanan Masuk P1 (bar)"] - df_mat["Tekanan Keluar P2 (bar)"]) * 100000.0).round(1)
            df_mat["Head Loss hf (m)"] = (df_mat["Beda Tekanan ΔP (Pa)"] / (rho_air * g_val)).round(4)
            luas_pipa = np.pi * (df_mat["Diameter Dalam (m)"] ** 2) / 4.0
            df_mat["Kecepatan Aliran v (m/s)"] = (df_mat["Debit Aliran (m³/s)"] / luas_pipa).round(4)
            df_mat["Faktor Gesekan f"] = (
                (2.0 * g_val * df_mat["Diameter Dalam (m)"] * df_mat["Head Loss hf (m)"])
                / (df_mat["Panjang Pipa (m)"] * (df_mat["Kecepatan Aliran v (m/s)"] ** 2))
            ).round(5)

            fig_mat = px.line(
                df_mat,
                x="Debit Aliran (m³/s)",
                y="Head Loss hf (m)",
                color="Jenis Pipa",
                markers=True,
                color_discrete_sequence=["#1E3A8A", "#0F766E", "#B45309", "#4338CA"],
            )
            style_plotly_figure(fig_mat, "Perbandingan Head Loss Mayor terhadap Debit pada Empat Material Pipa", "Debit Aliran (m³/s)", "Head Loss hf (m)")
            st.plotly_chart(fig_mat, use_container_width=True)
            st.dataframe(df_mat, use_container_width=True, hide_index=True)

        else:
            df_kat = datasets["MF2 Rugi Pipa Katup"].copy()
            d_katup_m = st.number_input("Diameter Dalam Pipa Uji Katup (mm)", min_value=10.0, max_value=100.0, value=25.4, step=0.2) / 1000.0
            a_katup = math.pi * (d_katup_m ** 2) / 4.0
            df_kat["Beda Tekanan ΔP (Pa)"] = ((df_kat["Tekanan Masuk P1 (bar)"] - df_kat["Tekanan Keluar P2 (bar)"]) * 100000.0).round(1)
            df_kat["Head Loss Katup hL (m)"] = (df_kat["Beda Tekanan ΔP (Pa)"] / (rho_air * g_val)).round(4)
            df_kat["Kecepatan Aliran v (m/s)"] = (df_kat["Debit Aliran (m³/s)"] / a_katup).round(4)
            df_kat["Koefisien Rugi Katup KL"] = (
                (2.0 * g_val * df_kat["Head Loss Katup hL (m)"]) / (df_kat["Kecepatan Aliran v (m/s)"] ** 2)
            ).round(3)

            fig_kat = px.line(
                df_kat,
                x="Bukaan Katup (°)",
                y="Koefisien Rugi Katup KL",
                color="Jenis Pipa",
                markers=True,
                color_discrete_sequence=["#1E3A8A", "#B45309"],
            )
            style_plotly_figure(fig_kat, "Koefisien Rugi Minor KL terhadap Sudut Bukaan Katup (°)", "Bukaan Katup (°)", "Koefisien Rugi Katup KL")
            st.plotly_chart(fig_kat, use_container_width=True)
            st.dataframe(df_kat, use_container_width=True, hide_index=True)

    # --- MF3 KARAKTERISTIK MESIN FAN ---
    with mf_tab[2]:
        section_header("Karakteristik Aerodinamika Mesin Fan", "TAB: MF3 FAN VENTURI · MF3 FAN PITOT")
        st.markdown(
            '<div class="formula-strip">Debit Nozzle Venturi: Q = 0,01 · αε · √(ΔP_venturi / ρ_udara) &nbsp;|&nbsp; Kecepatan Pitot Tube: v = √(2 · ΔP_pitot / ρ_udara)</div>',
            unsafe_allow_html=True,
        )

        sub_mf3 = st.radio(
            "Metode Pengujian Fan",
            ["Nozzle Venturi Outlet", "Profil Kecepatan Pitot Tube"],
            horizontal=True,
        )

        if sub_mf3 == "Nozzle Venturi Outlet":
            alpha_eps = st.number_input("Koefisien Nozzle αε (berdasarkan grafik β = 0,65)", min_value=0.50, max_value=1.20, value=0.985, step=0.005, format="%.3f")
            df_fv = datasets["MF3 Fan Venturi"].copy()
            t_kelvin = df_fv["Suhu Udara (°C)"] + 273.15
            df_fv["Massa Jenis Udara ρ (kg/m³)"] = (101325.0 / (287.05 * t_kelvin)).round(4)
            dp_vent_pa = df_fv["Beda Tekanan Venturi ΔP (kPa)"] * 1000.0
            df_fv["Debit Udara Q (m³/s)"] = (0.01 * alpha_eps * np.sqrt(dp_vent_pa / df_fv["Massa Jenis Udara ρ (kg/m³)"])).round(5)
            df_fv["Daya Listrik Input (W)"] = (df_fv["Tegangan Listrik (V)"] * df_fv["Arus Listrik (A)"]).round(2)
            df_fv["Putaran Fan Label"] = df_fv["Putaran Fan (rpm)"].astype(str) + " rpm"

            fig_fv = px.line(
                df_fv,
                x="Debit Udara Q (m³/s)",
                y="Beda Tekanan Statis ΔP (kPa)",
                color="Putaran Fan Label",
                markers=True,
                color_discrete_sequence=["#64748B", "#0F766E", "#1E3A8A", "#4338CA", "#B45309"],
            )
            style_plotly_figure(fig_fv, "Kurva Karakteristik Fan: Tekanan Statis terhadap Debit Udara", "Debit Udara Q (m³/s)", "Beda Tekanan Statis ΔP (kPa)")
            st.plotly_chart(fig_fv, use_container_width=True)
            st.dataframe(df_fv.drop(columns=["Putaran Fan Label"]), use_container_width=True, hide_index=True)

        else:
            df_fp = datasets["MF3 Fan Pitot"].copy()
            t_kelvin_p = df_fp["Suhu Udara (°C)"] + 273.15
            rho_p = 101325.0 / (287.05 * t_kelvin_p)
            dp_pitot_pa = df_fp["Beda Tekanan Pitot ΔP (kPa)"] * 1000.0
            df_fp["Kecepatan Udara v (m/s)"] = np.sqrt((2.0 * dp_pitot_pa) / rho_p).round(3)
            df_fp["Konfigurasi Uji"] = df_fp["Putaran Fan (rpm)"].astype(str) + " rpm · " + df_fp["Kondisi Katup"]

            fig_fp = px.line(
                df_fp,
                x="Posisi Pitot Y (cm)",
                y="Kecepatan Udara v (m/s)",
                color="Konfigurasi Uji",
                markers=True,
                color_discrete_sequence=["#64748B", "#0F766E", "#1E3A8A", "#B45309"],
            )
            style_plotly_figure(fig_fp, "Profil Distribusi Kecepatan Aliran Udara dari Pusat ke Dinding Pipa", "Posisi Pitot Y (cm)", "Kecepatan Udara v (m/s)")
            st.plotly_chart(fig_fp, use_container_width=True)
            st.dataframe(df_fp.drop(columns=["Konfigurasi Uji"]), use_container_width=True, hide_index=True)

    # --- MF4 SALURAN TERBUKA ---
    with mf_tab[3]:
        section_header("Pengukuran Aliran Tunak pada Saluran Terbuka", "TAB: MF4 SALURAN TERBUKA")
        st.markdown(
            '<div class="formula-strip">Bendung Persegi: Q_teori = (2/3)·B·√(2g)·H^(3/2) &nbsp;|&nbsp; Bendung Segitiga V: Q_teori = (8/15)·tan(α)·√(2g)·H^(5/2)</div>',
            unsafe_allow_html=True,
        )

        df_mf4 = datasets["MF4 Saluran Terbuka"].copy()
        df_mf4["Debit Aktual (m³/s)"] = ((df_mf4["Volume Tangki (L)"] / 1000.0) / df_mf4["Waktu Pengisian (s)"]).round(6)

        q_teori_list = []
        for _, row in df_mf4.iterrows():
            h_m = float(row["Tinggi Muka Air H (m)"])
            if str(row["Jenis Bendung"]).strip().lower() == "persegi":
                b_m = float(row["Lebar Bendung B (m)"])
                qt = (2.0 / 3.0) * b_m * math.sqrt(2.0 * 9.81) * (h_m ** 1.5)
            else:
                alpha_rad = math.radians(float(row["Setengah Sudut α (°)"]))
                qt = (8.0 / 15.0) * math.tan(alpha_rad) * math.sqrt(2.0 * 9.81) * (h_m ** 2.5)
            q_teori_list.append(round(qt, 6))

        df_mf4["Debit Teori (m³/s)"] = q_teori_list
        df_mf4["Koefisien Debit Cd"] = (df_mf4["Debit Aktual (m³/s)"] / df_mf4["Debit Teori (m³/s)"]).round(4)

        m1, m2, m3 = st.columns(3)
        cd_persegi = df_mf4[df_mf4["Jenis Bendung"] == "Persegi"]["Koefisien Debit Cd"].mean()
        cd_segitiga = df_mf4[df_mf4["Jenis Bendung"] == "Segitiga V"]["Koefisien Debit Cd"].mean()
        m1.metric("Rata-Rata Cd Bendung Persegi", f"{cd_persegi:.4f}")
        m2.metric("Rata-Rata Cd Bendung Segitiga V", f"{cd_segitiga:.4f}")
        m3.metric("Debit Aktual Maksimum", f"{df_mf4['Debit Aktual (m³/s)'].max():.6f} m³/s")

        fig_mf4 = px.line(
            df_mf4,
            x="Tinggi Muka Air H (m)",
            y="Debit Aktual (m³/s)",
            color="Jenis Bendung",
            markers=True,
            color_discrete_sequence=["#1E3A8A", "#0F766E"],
        )
        style_plotly_figure(fig_mf4, "Kurva Kalibrasi Debit Aktual terhadap Tinggi Muka Air H", "Tinggi Muka Air H (m)", "Debit Aktual (m³/s)")
        st.plotly_chart(fig_mf4, use_container_width=True)
        st.dataframe(df_mf4, use_container_width=True, hide_index=True)


# ===========================================================================
# MODUL 3: PRAKTIKUM PERPINDAHAN PANAS (PP1 – PP3)
# ===========================================================================
elif nav_mode == "3. Perpindahan Panas (PP1–PP3)":
    pp_tab = st.tabs([
        "PP1 · Konduksi 1D",
        "PP2 · Konveksi Heat Exchanger",
        "PP3 · Radiasi Termal & Solar PV",
    ])

    # --- PP1 KONDUKSI ---
    with pp_tab[0]:
        section_header("Perpindahan Panas Konduksi Satu Dimensi", "TAB: PP1 KONDUKSI")
        st.markdown(
            '<div class="formula-strip">Hukum Fourier: k = (q_kond · dx) / (A · (T₁ − T₂)) &nbsp;|&nbsp; Daya Pemanas Listrik: P_in = V · I</div>',
            unsafe_allow_html=True,
        )

        g1, g2, g3, g4 = st.columns(4)
        panjang_cm = g1.number_input("Panjang Pelat Akrilik (cm)", min_value=1.0, max_value=100.0, value=15.0, step=0.5)
        lebar_cm = g2.number_input("Lebar Pelat Akrilik (cm)", min_value=1.0, max_value=100.0, value=15.0, step=0.5)
        tebal_mm = g3.number_input("Tebal Pelat dx (mm)", min_value=1.0, max_value=50.0, value=10.0, step=0.5)
        eff_heater = g4.number_input("Faktor Transfer Efektif Pemanas (%)", min_value=10.0, max_value=100.0, value=25.0, step=1.0)

        luas_m2 = (panjang_cm / 100.0) * (lebar_cm / 100.0)
        dx_m = tebal_mm / 1000.0

        df_pp1 = datasets["PP1 Konduksi"].copy()
        df_pp1["Beda Suhu ΔT (°C)"] = (df_pp1["Suhu T1 (°C)"] - df_pp1["Suhu T2 (°C)"]).round(2)
        df_pp1["Daya Listrik (W)"] = (df_pp1["Tegangan Listrik (V)"] * df_pp1["Arus Listrik (A)"]).round(2)
        q_efektif = df_pp1["Daya Listrik (W)"] * (eff_heater / 100.0)
        df_pp1["Konduktivitas Termal k (W/m·K)"] = np.where(
            df_pp1["Beda Suhu ΔT (°C)"] > 0,
            (q_efektif * dx_m) / (luas_m2 * df_pp1["Beda Suhu ΔT (°C)"]),
            np.nan,
        ).round(4)

        steady_k = df_pp1["Konduktivitas Termal k (W/m·K)"].iloc[-3:].mean()
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Suhu Puncak Sisi Panas T₁", f"{df_pp1['Suhu T1 (°C)'].max():.1f} °C")
        k2.metric("Suhu Puncak Sisi Dingin T₂", f"{df_pp1['Suhu T2 (°C)'].max():.1f} °C")
        k3.metric("Gradien ΔT Kondisi Tunak", f"{df_pp1['Beda Suhu ΔT (°C)'].iloc[-1]:.1f} °C")
        k4.metric("Konduktivitas k Rata-Rata (Tunak)", f"{steady_k:.4f} W/m·K")

        fig_pp1 = go.Figure()
        fig_pp1.add_trace(go.Scatter(x=df_pp1["Waktu (menit)"], y=df_pp1["Suhu T1 (°C)"], mode="lines+markers", name="Suhu T₁ (°C)", line=dict(color="#B45309", width=2.2)))
        fig_pp1.add_trace(go.Scatter(x=df_pp1["Waktu (menit)"], y=df_pp1["Suhu T2 (°C)"], mode="lines+markers", name="Suhu T₂ (°C)", line=dict(color="#1E3A8A", width=2.2)))
        style_plotly_figure(fig_pp1, "Profil Transien Temperatur Pelat terhadap Waktu Pemanasan", "Waktu (menit)", "Temperatur (°C)")
        st.plotly_chart(fig_pp1, use_container_width=True)
        st.dataframe(df_pp1, use_container_width=True, hide_index=True)

    # --- PP2 KONVEKSI HEAT EXCHANGER ---
    with pp_tab[1]:
        section_header("Perpindahan Panas Konveksi pada Double-Pipe Heat Exchanger", "TAB: PP2 KONVEKSI HE")
        st.markdown(
            '<div class="formula-strip">Kalor Fluida Panas: q_h = ṁ_h · c_p · (T_h1 − T_h2) &nbsp;|&nbsp; Kalor Fluida Dingin: q_c = ṁ_c · c_p · (T_c2 − T_c1) &nbsp;|&nbsp; ΔT_LMTD = ((T_h1 − T_c2) − (T_h2 − T_c1)) / ln((T_h1 − T_c2)/(T_h2 − T_c1))</div>',
            unsafe_allow_html=True,
        )

        df_pp2 = datasets["PP2 Konveksi HE"].copy()
        # 1 GPM = 6.30902e-5 m³/s, cp air ~ 4184 J/kg·K, rho air ~ 985 kg/m³
        m_dot_h = df_pp2["Debit Fluida Panas (GPM)"] * 6.30902e-5 * 980.0
        m_dot_c = df_pp2["Debit Fluida Dingin (GPM)"] * 6.30902e-5 * 995.0
        cp_air = 4184.0

        df_pp2["Kalor Dilepas qh (W)"] = (m_dot_h * cp_air * (df_pp2["Suhu Masuk Panas Th1 (°C)"] - df_pp2["Suhu Keluar Panas Th2 (°C)"])).round(1)
        df_pp2["Kalor Diserap qc (W)"] = (m_dot_c * cp_air * (df_pp2["Suhu Keluar Dingin Tc2 (°C)"] - df_pp2["Suhu Masuk Dingin Tc1 (°C)"])).round(1)

        dt1 = df_pp2["Suhu Masuk Panas Th1 (°C)"] - df_pp2["Suhu Keluar Dingin Tc2 (°C)"]
        dt2 = df_pp2["Suhu Keluar Panas Th2 (°C)"] - df_pp2["Suhu Masuk Dingin Tc1 (°C)"]
        df_pp2["ΔT LMTD (°C)"] = ((dt1 - dt2) / np.log(dt1 / dt2)).round(2)

        c1, c2, c3 = st.columns(3)
        c1.metric("Rata-Rata Kalor Dilepas qh", f"{df_pp2['Kalor Dilepas qh (W)'].mean():.1f} W")
        c2.metric("Rata-Rata Kalor Diserap qc", f"{df_pp2['Kalor Diserap qc (W)'].mean():.1f} W")
        c3.metric("Rata-Rata ΔT LMTD", f"{df_pp2['ΔT LMTD (°C)'].mean():.2f} °C")

        fig_pp2 = go.Figure()
        fig_pp2.add_trace(go.Scatter(x=df_pp2["No"], y=df_pp2["Suhu Masuk Panas Th1 (°C)"], mode="lines+markers", name="Masuk Panas Th1 (°C)", line=dict(color="#B45309", width=2.2)))
        fig_pp2.add_trace(go.Scatter(x=df_pp2["No"], y=df_pp2["Suhu Keluar Panas Th2 (°C)"], mode="lines+markers", name="Keluar Panas Th2 (°C)", line=dict(color="#D97706", width=2.0, dash="dot")))
        fig_pp2.add_trace(go.Scatter(x=df_pp2["No"], y=df_pp2["Suhu Keluar Dingin Tc2 (°C)"], mode="lines+markers", name="Keluar Dingin Tc2 (°C)", line=dict(color="#0F766E", width=2.2)))
        fig_pp2.add_trace(go.Scatter(x=df_pp2["No"], y=df_pp2["Suhu Masuk Dingin Tc1 (°C)"], mode="lines+markers", name="Masuk Dingin Tc1 (°C)", line=dict(color="#1E3A8A", width=2.0, dash="dot")))
        style_plotly_figure(fig_pp2, "Profil Temperatur Inlet & Outlet Penukar Kalor", "Urutan Pengambilan Data (No)", "Temperatur (°C)")
        st.plotly_chart(fig_pp2, use_container_width=True)
        st.dataframe(df_pp2, use_container_width=True, hide_index=True)

    # --- PP3 RADIASI ---
    with pp_tab[2]:
        section_header("Pengujian Radiasi Surya, Benda Hitam, dan Panel Surya PV", "TAB: PP3 RADIASI INTENSITAS · BENDA HITAM · SOLAR PV")
        sub_pp3 = st.radio(
            "Sub-Modul Praktikum Radiasi",
            ["Intensitas Radiasi Lokasi", "Emisi & Serapan Benda Hitam", "Performa Solar PV"],
            horizontal=True,
        )

        if sub_pp3 == "Intensitas Radiasi Lokasi":
            df_ri = datasets["PP3 Radiasi Intensitas"].copy()
            fig_ri = px.line(
                df_ri,
                x="Waktu Pengamatan",
                y="Intensitas Radiasi (W/m²)",
                color="Titik Lokasi",
                markers=True,
                color_discrete_sequence=["#1E3A8A", "#B45309", "#0F766E", "#4338CA", "#64748B", "#BE123C"],
            )
            style_plotly_figure(fig_ri, "Distribusi Intensitas Radiasi Matahari pada 6 Titik Pengamatan", "Waktu Pengamatan", "Intensitas Radiasi (W/m²)")
            st.plotly_chart(fig_ri, use_container_width=True)
            st.dataframe(df_ri, use_container_width=True, hide_index=True)

        elif sub_pp3 == "Emisi & Serapan Benda Hitam":
            emisivitas = st.slider("Asumsi Emisivitas Permukaan Cat Hitam (ε)", min_value=0.80, max_value=1.00, value=0.95, step=0.01)
            sigma_sb = 5.67e-8
            df_bh = datasets["PP3 Radiasi Benda Hitam"].copy()
            t_benda_k = df_bh["Suhu Benda (°C)"] + 273.15
            df_bh["Daya Emisi Termal Eb (W/m²)"] = (emisivitas * sigma_sb * (t_benda_k ** 4)).round(2)
            df_bh["Panjang Gelombang Puncak λmaks (μm)"] = (2897.8 / t_benda_k).round(3)

            fig_bh = px.line(
                df_bh,
                x="Waktu Pengamatan",
                y="Suhu Benda (°C)",
                color="Nama Benda",
                markers=True,
                color_discrete_sequence=["#1E3A8A", "#0F766E", "#B45309", "#4338CA", "#64748B"],
            )
            style_plotly_figure(fig_bh, "Kenaikan Temperatur 5 Pelat Material Benda Hitam terhadap Waktu", "Waktu Pengamatan", "Suhu Benda (°C)")
            st.plotly_chart(fig_bh, use_container_width=True)
            st.dataframe(df_bh, use_container_width=True, hide_index=True)

        else:
            luas_pv = st.number_input("Luas Permukaan Modul Solar PV (m²)", min_value=0.05, max_value=5.0, value=0.35, step=0.01)
            df_pv = datasets["PP3 Radiasi Solar PV"].copy()
            df_pv["Daya Output Po (W)"] = (df_pv["Tegangan Output (V)"] * df_pv["Arus Output (A)"]).round(2)
            df_pv["Daya Input Radiasi Pi (W)"] = (df_pv["Iradiasi Surya (W/m²)"] * luas_pv).round(2)
            df_pv["Efisiensi Konversi η (%)"] = ((df_pv["Daya Output Po (W)"] / df_pv["Daya Input Radiasi Pi (W)"]) * 100.0).round(2)

            p1, p2, p3 = st.columns(3)
            p1.metric("Daya Output Puncak Po", f"{df_pv['Daya Output Po (W)'].max():.2f} W")
            p2.metric("Iradiasi Surya Puncak", f"{df_pv['Iradiasi Surya (W/m²)'].max():.0f} W/m²")
            p3.metric("Efisiensi Rata-Rata η", f"{df_pv['Efisiensi Konversi η (%)'].mean():.2f} %")

            fig_pv = go.Figure()
            fig_pv.add_trace(go.Scatter(x=df_pv["Waktu Pengamatan"], y=df_pv["Daya Output Po (W)"], mode="lines+markers", name="Daya Output Po (W)", line=dict(color="#1E3A8A", width=2.2)))
            fig_pv.add_trace(go.Scatter(x=df_pv["Waktu Pengamatan"], y=df_pv["Suhu Panel (°C)"], mode="lines+markers", name="Suhu Panel (°C)", line=dict(color="#B45309", width=2.0, dash="dash")))
            style_plotly_figure(fig_pv, "Daya Output Listrik & Temperatur Panel Solar PV", "Waktu Pengamatan", "Nilai Terukur (W / °C)")
            st.plotly_chart(fig_pv, use_container_width=True)
            st.dataframe(df_pv, use_container_width=True, hide_index=True)


# ===========================================================================
# MODUL 4: INSPEKSI & EDITOR BASIS DATA (SELURUH 13 LEMBAR KERJA)
# ===========================================================================
elif nav_mode == "4. Inspeksi & Editor Basis Data":
    section_header("Inspeksi, Penyuntingan, dan Ekspor Basis Data", "13 LEMBAR KERJA TERINTEGRASI")

    chosen_sheet = st.selectbox("Pilih Lembar Kerja (Sheet)", list(SHEET_REGISTRY.keys()))
    current_df = datasets[chosen_sheet]

    st.caption(f"Menampilkan {len(current_df)} baris dan {len(current_df.columns)} kolom dari lembar kerja '{chosen_sheet}'. Perubahan pada tabel di bawah langsung memperbarui analisis di seluruh modul.")
    edited_df = st.data_editor(
        current_df,
        num_rows="dynamic",
        use_container_width=True,
        key=f"editor_{chosen_sheet}",
    )
    st.session_state.active_datasets[chosen_sheet] = edited_df

    dl1, dl2 = st.columns(2)
    csv_bytes = edited_df.to_csv(index=False).encode("utf-8-sig")
    dl1.download_button(
        label=f"Unduh Lembar '{chosen_sheet}' (.csv)",
        data=csv_bytes,
        file_name=f"Database Smart Measurement System - {chosen_sheet}.csv",
        mime="text/csv",
        use_container_width=True,
    )

    xlsx_buffer = io.BytesIO()
    with pd.ExcelWriter(xlsx_buffer, engine="openpyxl") as writer:
        for s_name, s_df in st.session_state.active_datasets.items():
            s_df.to_excel(writer, sheet_name=s_name[:31], index=False)
    dl2.download_button(
        label="Unduh Seluruh Buku Kerja (13 Sheet .xlsx)",
        data=xlsx_buffer.getvalue(),
        file_name="Database Smart Measurement System.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

# ---------------------------------------------------------------------------
# FOOTER WORKSTATION
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div class="lab-footer">
        <div>Smart Measurement System · Jurusan Teknik Konversi Energi, Politeknik Negeri Bandung</div>
        <div>Althaaf Ar Rachman &amp; Muhammad Bima At-Taki</div>
    </div>
    """,
    unsafe_allow_html=True,
)