import psutil
import requests
import socket
import time
import json
import os
import sqlite3
import platform
import subprocess
from datetime import datetime

BASE = os.path.dirname(__file__)

# =========================
# CONFIG
# =========================
with open(os.path.join(BASE, "config.json")) as f:
    CFG = json.load(f)

API_URL = CFG["api_url"]
TOKEN = CFG["token"]
EMPRESA = CFG.get("empresa", "DEFAULT")
AMBIENTE = CFG.get("ambiente", "DEFAULT")
INTERVALO = CFG.get("intervalo", 5)
PROXY = CFG.get("proxy")

HOSTNAME = socket.gethostname()
SO = platform.system()

# =========================
# LOG
# =========================
def log(msg):
    with open(os.path.join(BASE, "agente.log"), "a", encoding="utf-8") as f:
        f.write(f"{datetime.now()} - {msg}\n")

# =========================
# BUFFER OFFLINE
# =========================
def init_buffer():
    conn = sqlite3.connect(os.path.join(BASE, "buffer.db"))
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS fila (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        payload TEXT
    )
    """)
    conn.commit()
    conn.close()

def salvar_buffer(payload):
    conn = sqlite3.connect(os.path.join(BASE, "buffer.db"))
    c = conn.cursor()
    c.execute("INSERT INTO fila(payload) VALUES (?)", (json.dumps(payload),))
    conn.commit()
    conn.close()

def enviar_buffer():
    conn = sqlite3.connect(os.path.join(BASE, "buffer.db"))
    c = conn.cursor()
    rows = c.execute("SELECT id,payload FROM fila ORDER BY id LIMIT 50").fetchall()

    for rid, payload in rows:
        try:
            requests.post(
                API_URL,
                json=json.loads(payload),
                headers={"Authorization": TOKEN},
                timeout=5,
                proxies=PROXY
            )
            c.execute("DELETE FROM fila WHERE id=?", (rid,))
            conn.commit()
        except:
            break

    conn.close()

# =========================
# 🌐 PING (CROSS PLATFORM)
# =========================
def ping():
    try:
        if platform.system().lower() == "windows":
            cmd = ["ping", "-n", "1", "8.8.8.8"]
        else:
            cmd = ["ping", "-c", "1", "8.8.8.8"]

        out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL).decode()

        if "time=" in out:
            tempo = out.split("time=")[-1].split("ms")[0]
            return float(tempo)
        return 0
    except:
        return 0

# =========================
# 💾 DISCO (AGREGADO)
# =========================
def disco_geral():
    try:
        total = 0
        usado = 0

        for d in psutil.disk_partitions():
            try:
                uso = psutil.disk_usage(d.mountpoint)
                total += uso.total
                usado += uso.used
            except:
                continue

        percent = (usado / total) * 100 if total > 0 else 0

        return round(percent, 2), round(total / (1024**3), 2)
    except:
        return 0, 0

# =========================
# 📊 COLETA
# =========================
def coletar():

    memoria = psutil.virtual_memory()
    disco_percent, disco_total = disco_geral()

    return {
        "empresa": EMPRESA,
        "ambiente": AMBIENTE,
        "host": HOSTNAME,
        "so": SO,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "cpu": psutil.cpu_percent(interval=1),
        "memoria_percent": memoria.percent,
        "memoria_total": round(memoria.total/(1024**3), 2),
        "disco_percent": disco_percent,
        "disco_total": disco_total,
        "ping": ping()
    }

# =========================
# 🚀 LOOP PRINCIPAL
# =========================
init_buffer()

log("Agente iniciado")

while True:

    payload = coletar()

    try:
        # envia buffer antigo primeiro
        enviar_buffer()

        # envio atual
        requests.post(
            API_URL,
            json=payload,
            headers={"Authorization": TOKEN},
            timeout=5,
            proxies=PROXY
        )

        log("✔ enviado")

    except Exception as e:
        log(f"❌ falha envio: {e}")
        salvar_buffer(payload)

    time.sleep(INTERVALO)