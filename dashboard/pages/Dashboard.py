import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

st.set_page_config(layout="wide")

# refresh leve
st_autorefresh(interval=5000, key="refresh")

st.title("🖥️ NOC Monitoramento")

# =========================
# 🎨 CSS GLOBAL
# =========================
st.markdown("""
<style>
@keyframes blink {
    50% {opacity: 0.2;}
}
.critico {
    animation: blink 1s infinite;
}
</style>
""", unsafe_allow_html=True)

# =========================
# 📥 CARREGAR DADOS
# =========================
@st.cache_data(ttl=3)
def carregar():
    conn = sqlite3.connect("monitoramento.db")
    df = pd.read_sql("SELECT * FROM dados", conn)
    conn.close()

    if df.empty:
        return df

    df["timestamp"] = pd.to_datetime(df["timestamp"])

    # pega só ultimo registro por host (MUITO MAIS RÁPIDO)
    df = df.sort_values("timestamp").groupby("host").tail(1)

    return df

df = carregar()

if df.empty:
    st.warning("Sem dados")
    st.stop()

# =========================
# 🎯 FILTROS
# =========================
st.sidebar.title("Filtros")

hosts = sorted(df["host"].unique())
host_sel = st.sidebar.multiselect("Máquinas", hosts, default=hosts)

df = df[df["host"].isin(host_sel)]

# =========================
# 📊 STATUS
# =========================
agora = datetime.now()

df["segundos"] = (agora - df["timestamp"]).dt.total_seconds()

df["online"] = df["segundos"] < 15

df["critico_val"] = df[
    ["cpu","memoria_percent","disco_percent"]
].max(axis=1)

def estado(row):
    if not row["online"]:
        return "offline"
    if row["critico_val"] >= 90:
        return "critico"
    if row["critico_val"] >= 70:
        return "alerta"
    return "ok"

df["estado"] = df.apply(estado, axis=1)

prioridade_map = {
    "critico":0,
    "alerta":1,
    "ok":2,
    "offline":3
}

df["prioridade"] = df["estado"].map(prioridade_map)

df = df.sort_values(
    ["prioridade","critico_val"],
    ascending=[True,False]
)

# =========================
# 🔢 CONTADORES
# =========================
c1,c2,c3,c4 = st.columns(4)

c1.metric("🚨 Críticos", (df["estado"]=="critico").sum())
c2.metric("🟡 Alerta", (df["estado"]=="alerta").sum())
c3.metric("🟢 OK", (df["estado"]=="ok").sum())
c4.metric("🔴 Offline", (df["estado"]=="offline").sum())

st.divider()

# =========================
# 📄 PAGINAÇÃO
# =========================
por_pagina = st.sidebar.slider("Máquinas por página", 20, 120, 60)

pagina = st.session_state.get("pagina",0)

total_paginas = int(len(df)/por_pagina) + 1

colp1,colp2,colp3 = st.columns([1,2,1])

with colp1:
    if st.button("⬅️"):
        st.session_state["pagina"] = max(pagina-1,0)

with colp3:
    if st.button("➡️"):
        st.session_state["pagina"] = min(pagina+1,total_paginas)

inicio = pagina * por_pagina
fim = inicio + por_pagina

df = df.iloc[inicio:fim]

# =========================
# 🧠 GRID ESCALÁVEL
# =========================
cols = st.columns(6)

offline_lista = []

for i,row in df.iterrows():

    if row["estado"] == "offline":
        offline_lista.append(row["host"])

    with cols[i % 6]:

        with st.container(border=True):

            emoji = {
                "critico":"🚨",
                "alerta":"🟡",
                "ok":"🟢",
                "offline":"🔴"
            }[row["estado"]]

            classe = "critico" if row["estado"]=="critico" else ""

            st.markdown(
                f"<div class='{classe}'><b>{emoji} {row['host']}</b></div>",
                unsafe_allow_html=True
            )

            st.progress(int(row["cpu"]), text=f"CPU {row['cpu']}%")
            st.progress(int(row["memoria_percent"]), text=f"MEM {row['memoria_percent']}%")

            st.caption(f"{int(row['segundos'])}s")

            if st.button("Detalhes", key=row["host"], use_container_width=True):
                st.session_state["maquina"] = row["host"]
                st.switch_page("pages/1_Detalhes.py")

# =========================
# 🔔 ALERTA
# =========================
if offline_lista:
    st.toast(f"🚨 Offline: {len(offline_lista)}", icon="🚨")
