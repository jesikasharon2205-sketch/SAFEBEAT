import streamlit as st
import pandas as pd
import plotly.express as px
import time
import random
import serial
import serial.tools.list_ports
import requests

st.set_page_config(
    page_title="SafeBeat - Hybrid Telemetry & Mobile Suite",
    page_icon="❤️",
    layout="wide"
)

st.title("❤️ SafeBeat — Cardiac Risk Predictor")

# --- Blynk Configuration ---
BLYNK_ENABLED = st.sidebar.checkbox("Enable Blynk Cloud Sync", value=False)
BLYNK_AUTH_TOKEN = st.sidebar.text_input("Blynk Auth Token", value="YOUR_BLYNK_AUTH_TOKEN", type="password")

# --- Auto Detect COM Ports ---
def get_available_ports():
    ports = serial.tools.list_ports.comports()
    return [p.device for p in ports]

available_ports = get_available_ports()

# --- Sidebar Configuration ---
st.sidebar.header("⚙️ System Control")
demo_mode = st.sidebar.checkbox("Enable Demo Simulation Mode", value=True)

if demo_mode:
    st.sidebar.markdown("---")
    st.sidebar.subheader("🎓 Professor Demo Scenarios")
    demo_scenario = st.sidebar.selectbox(
        "Select Clinical Scenario",
        ["Stable Baseline", "Tachycardia Event (High HR)", "Hypoxia Event (Low SpO2)", "Critical Emergency State"]
    )
else:
    if available_ports:
        selected_port = st.sidebar.selectbox("Select Arduino Port", available_ports, index=0)
    else:
        selected_port = st.sidebar.text_input("Manual Port Entry", value="COM3")
    baud_rate = st.sidebar.number_input("Baud Rate", value=9600)

# --- Serial Connection Management ---
@st.cache_resource
def get_serial_connection(port, baud):
    try:
        ser = serial.Serial(port, baud, timeout=1)
        time.sleep(2)
        return ser
    except Exception:
        return None

ser = None
if not demo_mode:
    ser = get_serial_connection(selected_port, baud_rate)

# --- Session State Data Tracking ---
if 'history' not in st.session_state:
    st.session_state.history = pd.DataFrame(columns=['Time', 'HeartRate', 'SpO2', 'RiskScore'])

# --- Data Generation Logic ---
hr, spo2 = 0, 0

if demo_mode:
    if demo_scenario == "Stable Baseline":
        hr = random.randint(72, 78)
        spo2 = random.randint(97, 99)
    elif demo_scenario == "Tachycardia Event (High HR)":
        hr = random.randint(118, 135)
        spo2 = random.randint(95, 98)
    elif demo_scenario == "Hypoxia Event (Low SpO2)":
        hr = random.randint(80, 92)
        spo2 = random.randint(85, 91)
    elif demo_scenario == "Critical Emergency State":
        hr = random.randint(140, 160)
        spo2 = random.randint(82, 88)
else:
    if ser and ser.is_open:
        try:
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                if "," in line:
                    parts = line.split(',')
                    hr = float(parts[0])
                    spo2 = float(parts[1])
        except Exception:
            pass

timestamp = time.strftime("%H:%M:%S")

# Calculate AI Risk Index
risk_score = 0
if hr > 0:
    if hr > 100 or hr < 60: risk_score += 40
    if spo2 < 95: risk_score += 50
    risk_score = min(risk_score + random.randint(0, 10), 100)

# Append to history dataframe
if hr > 0 and spo2 > 0:
    new_entry = pd.DataFrame({'Time': [timestamp], 'HeartRate': [hr], 'SpO2': [spo2], 'RiskScore': [risk_score]})
    st.session_state.history = pd.concat([st.session_state.history, new_entry], ignore_index=True).tail(30)
    
    # Push to Blynk Cloud if enabled (Fixed endpoint URL with /batch/update)
    if BLYNK_ENABLED and BLYNK_AUTH_TOKEN != "YOUR_BLYNK_AUTH_TOKEN":
        try:
            blynk_url = f"https://blynk.cloud/external/api/batch/update?token={BLYNK_AUTH_TOKEN}&v0={int(hr)}&v1={int(spo2)}"
            requests.get(blynk_url, timeout=0.5)
        except Exception:
            pass

# --- Top Metric Cards Grid ---
col1, col2, col3 = st.columns(3)

if hr > 0:
    col1.metric("Heart Rate", f"{int(hr)} BPM", delta="Normal" if 60 <= hr <= 100 else "Abnormal Alert", delta_color="normal" if 60 <= hr <= 100 else "inverse")
    col2.metric("Oxygen Level (SpO2)", f"{int(spo2)}%", delta="Normal" if spo2 >= 95 else "Low Oxygen", delta_color="normal" if spo2 >= 95 else "inverse")
    col3.metric("AI Risk Index", f"{int(risk_score)}%", delta="Stable" if risk_score < 30 else "High Risk", delta_color="normal" if risk_score < 30 else "inverse")
else:
    col1.metric("Heart Rate", "Awaiting Vitals...")
    col2.metric("Oxygen Level (SpO2)", "Awaiting Vitals...")
    col3.metric("AI Risk Index", "Monitoring...")

# --- Alert Banner ---
alert_box = st.empty()
if hr > 100 or (demo_mode and demo_scenario in ["Tachycardia Event (High HR)", "Critical Emergency State"]):
    alert_box.error(f"🚨 **CRITICAL ALERT:** Tachycardia detected ({int(hr)} BPM). Immediate clinical review recommended.")
elif (0 < spo2 < 95) or (demo_mode and demo_scenario in ["Hypoxia Event (Low SpO2)", "Critical Emergency State"]):
    alert_box.error(f"🚨 **CRITICAL ALERT:** Hypoxia detected (SpO2 at {int(spo2)}%). Oxygen therapy required.")
elif hr > 0:
    alert_box.success("✅ **Patient Telemetry Status:** Normal sinus rhythm and stable oxygen saturation.")

# --- Multi-Metric Graphs Grid ---
chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    if not st.session_state.history.empty:
        fig_trend = px.line(
            st.session_state.history,
            x='Time',
            y=['HeartRate', 'SpO2'],
            markers=True,
            title="Real-Time Vitals Trend Stream"
        )
        fig_trend.update_layout(height=350, margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig_trend, use_container_width=True)

with chart_col2:
    x_wave = list(range(30))
    y_wave = [random.choice([0, 1, 2, 8, 15, 5, -2, 0]) + (50 if i % 10 == 0 else 0) for i in x_wave]
    fig_ecg = px.line(
        x=x_wave, 
        y=y_wave, 
        title="Simulated PPG / Pulse Waveform Telemetry",
        labels={'x': 'Sample Index', 'y': 'Amplitude'}
    )
    fig_ecg.update_layout(height=350, margin=dict(l=20, r=20, t=40, b=20))
    st.plotly_chart(fig_ecg, use_container_width=True)

# --- Sidebar Export Option ---
if not st.session_state.history.empty:
    csv_data = st.session_state.history.to_csv(index=False).encode('utf-8')
    st.sidebar.download_button(
        label="📥 Export Clinical Audit Log",
        data=csv_data,
        file_name=f"SafeBeat_Audit_{time.strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/css"
    )

time.sleep(1)
st.rerun()