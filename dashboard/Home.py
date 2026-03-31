import streamlit as st
import pandas as pd
from datetime import datetime
import requests
import os
from streamlit_autorefresh import st_autorefresh

st.set_page_config(layout="wide")
st_autorefresh(interval=5000, key="refresh")

st.title("🏠 Monitoramento de Máquinas")

API_URL = os.getenv("API_URL", "http://localhost:8000/dados")

# =========================
# DADOS
# =========================
@st.cache_data(ttl=3)
def carregar():
    try:
        r = requests.get(API_URL, timeout=5)
        if r.status_code == 200:
            df = pd.DataFrame(r.json())
            if not df.empty:
                df["timestamp"] = pd.to_datetime(df["timestamp"])
            return df
        return pd.DataFrame()
    except:
        return pd.DataFrame()

df = carregar()

if df.empty:
    st.warning("Sem dados da API...")
    st.stop()

# =========================
# FILTROS
# =========================
hosts = sorted(df["host"].unique())
host_sel = st.sidebar.multiselect("Máquinas", hosts, default=hosts)
df = df[df["host"].isin(host_sel)]

# =========================
# STATUS INTELIGENTE
# =========================
def calcular_status(segundos):
    if segundos < 20:
        return "🟢 Online"
    elif segundos < 60:
        return "🟡 Instável"
    else:
        return "🔴 Offline"

if "status_anterior" not in st.session_state:
    st.session_state["status_anterior"] = {}

# =========================
# GRID
# =========================
cols = st.columns(4)

for i, host in enumerate(sorted(df["host"].unique())):

    dados = df[df["host"] == host].sort_values("timestamp")
    ultimo = dados.iloc[-1]

    # 🔥 USANDO UTC
    segundos = abs((datetime.utcnow() - ultimo["timestamp"]).total_seconds())

    status = calcular_status(segundos)

    status_ant = st.session_state["status_anterior"].get(host)

    # ALERTAS
    if status_ant:
        if "Online" in status_ant and "Offline" in status:
            st.toast(f"🚨 {host} caiu!", icon="🚨")

        if "Offline" in status_ant and "Online" in status:
            st.toast(f"🟢 {host} voltou!", icon="✅")

    st.session_state["status_anterior"][host] = status

    # CORES
    cor = "#16a34a" if "Online" in status else "#facc15" if "Instável" in status else "#dc2626"

    with cols[i % 4]:
        with st.container(border=True):

            st.markdown(
                f"<b style='color:{cor}'>🖥️ {host}<br>{status}</b>",
                unsafe_allow_html=True
            )

            st.progress(int(ultimo["cpu"]), text=f"🔥 CPU {ultimo['cpu']}%")
            st.progress(int(ultimo["memoria_percent"]), text=f"🧠 MEM {ultimo['memoria_percent']}%")

            if st.button("Abrir", key=host, use_container_width=True):
                st.session_state["maquina"] = host
                st.switch_page("pages/1_Detalhes.py")