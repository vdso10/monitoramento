import streamlit as st
import pandas as pd
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
import requests
import os

st.set_page_config(layout="wide")

# =========================
# 🌐 API
# =========================
API_URL = os.getenv("API_URL", "http://localhost:8000/dados")

# =========================
# 📥 DADOS VIA API
# =========================
@st.cache_data(ttl=3)
def carregar_dados():
    try:
        r = requests.get(API_URL, timeout=5)

        if r.status_code == 200:
            df = pd.DataFrame(r.json())
            if not df.empty:
                df["timestamp"] = pd.to_datetime(df["timestamp"])
            return df

        return pd.DataFrame()

    except Exception as e:
        print("Erro API:", e)
        return pd.DataFrame()

df = carregar_dados()

if df.empty:
    st.warning("Sem dados da API...")
    st.stop()

# =========================
# 🎯 MÁQUINA
# =========================
maquina = st.session_state.get("maquina")

if not maquina:
    st.warning("Nenhuma máquina selecionada")
    st.stop()

df_m = df[df["host"] == maquina].sort_values("timestamp")

if df_m.empty:
    st.warning("Máquina sem dados")
    st.stop()

ultimo = df_m.iloc[-1]

# =========================
# 📊 CÁLCULOS
# =========================
mem_total = float(ultimo["memoria_total"])
mem_percent = float(ultimo["memoria_percent"])
mem_usado = mem_total * (mem_percent / 100)
mem_livre = mem_total - mem_usado

disk_total = float(ultimo["disco_total"])
disk_percent = float(ultimo["disco_percent"])
disk_usado = disk_total * (disk_percent / 100)
disk_livre = disk_total - disk_usado

# =========================
# 🎨 ALERTA VISUAL
# =========================
def cor_alerta(valor):
    if valor < 70:
        return "🟢"
    elif valor < 90:
        return "🟡"
    return "🔴"

# =========================
# 🔊 ALERTA SONORO
# =========================
def alerta_sonoro():
    st.markdown("""
    <audio autoplay>
        <source src="https://www.soundjay.com/buttons/sounds/beep-02.mp3" type="audio/mpeg">
    </audio>
    """, unsafe_allow_html=True)

# =========================
# 📩 EMAIL
# =========================
def enviar_email(maquina, tipo, valor):
    try:
        remetente = "SEU_EMAIL@gmail.com"
        senha = "SUA_SENHA_APP"
        destinatario = "DESTINO@gmail.com"

        msg = MIMEText(f"""
🚨 ALERTA CRÍTICO

Máquina: {maquina}
Recurso: {tipo}
Uso: {valor:.1f}%
""")

        msg["Subject"] = "🚨 Alerta Monitoramento"
        msg["From"] = remetente
        msg["To"] = destinatario

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(remetente, senha)
            server.send_message(msg)

    except Exception as e:
        st.warning(f"Erro email: {e}")

# =========================
# 📱 WHATSAPP
# =========================
def enviar_whatsapp(msg):
    try:
        numero = "5599999999999"
        apikey = "SUA_API_KEY"
        url = f"https://api.callmebot.com/whatsapp.php?phone={numero}&text={msg}&apikey={apikey}"
        requests.get(url)
    except:
        st.warning("Erro WhatsApp")

# =========================
# 🏠 HEADER
# =========================
st.title(f"🖥️ Detalhes - {maquina}")

# =========================
# 🧠 MEMÓRIA
# =========================
st.subheader("🧠 Memória")

st.progress(mem_percent / 100, text=f"{mem_percent:.1f}%")

st.write(f"{cor_alerta(mem_percent)} Uso: **{mem_percent:.1f}%**")

if mem_percent >= 90:
    st.error("🚨 Memória crítica!")
    alerta_sonoro()
    enviar_email(maquina, "Memória", mem_percent)

col1, col2, col3 = st.columns(3)
col1.metric("Total (GB)", f"{mem_total:.2f}")
col2.metric("Usado (GB)", f"{mem_usado:.2f}")
col3.metric("Livre (GB)", f"{mem_livre:.2f}")

# =========================
# 💾 DISCO
# =========================
st.subheader("💾 Disco")

st.progress(disk_percent / 100, text=f"{disk_percent:.1f}%")

st.write(f"{cor_alerta(disk_percent)} Uso: **{disk_percent:.1f}%**")

if disk_percent >= 90:
    st.error("🚨 Disco crítico!")
    alerta_sonoro()
    enviar_email(maquina, "Disco", disk_percent)

col1, col2, col3 = st.columns(3)
col1.metric("Total (GB)", f"{disk_total:.2f}")
col2.metric("Usado (GB)", f"{disk_usado:.2f}")
col3.metric("Livre (GB)", f"{disk_livre:.2f}")

st.divider()

# =========================
# 📊 HISTÓRICO
# =========================
st.subheader("📊 Histórico")

st.line_chart(
    df_m.set_index("timestamp")[[
        "cpu",
        "memoria_percent",
        "disco_percent"
    ]]
)

# =========================
# 📋 LOG
# =========================
st.subheader("📋 Últimos registros")

st.dataframe(df_m.tail(20), use_container_width=True)