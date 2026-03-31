import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime
from streamlit_autorefresh import st_autorefresh
import time

st.set_page_config(layout="wide")

st_autorefresh(interval=4000, key="refresh")

ROTACAO = 8

# =========================
# INIT SESSION STATE SAFE
# =========================
st.session_state.setdefault("pagina_tv", 0)
st.session_state.setdefault("giro", time.time())

# =========================
# TV ROTATION
# =========================
agora_rot = time.time()

if agora_rot - st.session_state["giro"] > ROTACAO:
    st.session_state["pagina_tv"] += 1
    st.session_state["giro"] = agora_rot

pagina = st.session_state["pagina_tv"] % 4

# =========================
# BANCO
# =========================
@st.cache_data(ttl=3)
def carregar():
    conn = sqlite3.connect("monitoramento.db")
    df = pd.read_sql("SELECT * FROM dados", conn)
    conn.close()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df

df = carregar()

if df.empty:
    st.stop()

# =========================
# STATUS
# =========================
agora = datetime.now()
lista = []

for host in df["host"].unique():

    dados = df[df["host"] == host]
    ultimo = dados.iloc[-1]

    segundos = (agora - ultimo["timestamp"]).total_seconds()
    online = segundos < 15

    max_val = max(
        ultimo["cpu"],
        ultimo["memoria_percent"],
        ultimo["disco_percent"]
    )

    if not online:
        estado = "offline"
        prioridade = 3
    elif max_val >= 90:
        estado = "critico"
        prioridade = 0
    elif max_val >= 70:
        estado = "alerta"
        prioridade = 1
    else:
        estado = "ok"
        prioridade = 2

    lista.append({
        "host": host,
        "estado": estado,
        "cpu": int(ultimo["cpu"]),
        "mem": int(ultimo["memoria_percent"]),
        "prioridade": prioridade
    })

status_df = pd.DataFrame(lista)

status_df = status_df.sort_values(
    ["prioridade","cpu"],
    ascending=[True,False]
)

# =========================
# ⭐ METRICAS GERAIS
# =========================
total_maquinas = len(status_df)
total_critico = (status_df.estado=="critico").sum()
total_alerta = (status_df.estado=="alerta").sum()
total_ok = (status_df.estado=="ok").sum()
total_offline = (status_df.estado=="offline").sum()

m1, m2, m3, m4, m5 = st.columns(5)

m1.metric("💻 Total", total_maquinas)
m2.metric("🚨 Críticos", total_critico)
m3.metric("🟡 Alerta", total_alerta)
m4.metric("🟢 OK", total_ok)
m5.metric("🔴 Offline", total_offline)

st.divider()

# =========================
# FILTRO TELA TV
# =========================
if pagina == 1:
    visivel = status_df[status_df.estado=="critico"]
    st.subheader("🚨 Máquinas Críticas")

elif pagina == 2:
    visivel = status_df[status_df.estado=="offline"]
    st.subheader("🔴 Máquinas Offline")

else:
    visivel = status_df
    st.subheader("🌎 Visão Geral")

# =========================
# ⭐ GRID RESPONSIVO PROFISSIONAL
# =========================
total = len(visivel)

if total <= 12:
    COLS = 4
elif total <= 30:
    COLS = 6
elif total <= 60:
    COLS = 8
elif total <= 120:
    COLS = 10
else:
    COLS = 12

cols = st.columns(COLS)

for i,row in visivel.iterrows():

    emoji = {
        "ok":"🟢",
        "alerta":"🟡",
        "critico":"🚨",
        "offline":"🔴"
    }[row["estado"]]

    with cols[i % COLS]:

        with st.container(border=True):

            st.markdown(f"### {emoji} {row['host']}")

            st.progress(row["cpu"], text=f"CPU {row['cpu']}%")
            st.progress(row["mem"], text=f"MEM {row['mem']}%")

            st.caption(f"Prioridade {row['prioridade']}")
