from flask import Flask, request, jsonify
import psycopg2
import os
import time
from datetime import datetime

app = Flask(__name__)

# =========================
# CONFIG
# =========================
TOKEN = os.getenv("API_TOKEN", "meu_token_super_secreto")

DB_HOST = os.getenv("DB_HOST", "postgres")
DB_NAME = os.getenv("DB_NAME", "monitoramento")
DB_USER = os.getenv("DB_USER", "admin")
DB_PASS = os.getenv("DB_PASS", "admin")

# =========================
# CONEXÃO
# =========================
def get_conn():
    return psycopg2.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASS
    )

# =========================
# CRIAR TABELA
# =========================
def criar_tabela():
    for _ in range(10):
        try:
            conn = get_conn()
            cur = conn.cursor()

            cur.execute("""
            CREATE TABLE IF NOT EXISTS dados (
                id SERIAL PRIMARY KEY,
                host TEXT,
                timestamp TIMESTAMP,
                cpu REAL,
                memoria_percent REAL,
                memoria_total REAL,
                disco_percent REAL,
                disco_total REAL
            )
            """)

            conn.commit()
            cur.close()
            conn.close()
            print("✅ Banco pronto")
            return
        except:
            print("⏳ Aguardando banco...")
            time.sleep(3)

# =========================
# POST
# =========================
@app.route("/dados", methods=["POST"])
def receber_dados():
    if request.headers.get("Authorization") != TOKEN:
        return {"erro": "não autorizado"}, 401

    data = request.json

    try:
        conn = get_conn()
        cur = conn.cursor()

        cur.execute("""
        INSERT INTO dados (
            host, timestamp, cpu,
            memoria_percent, memoria_total,
            disco_percent, disco_total
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            data["host"],
            datetime.utcnow(),  # 🔥 CORREÇÃO DEFINITIVA
            data["cpu"],
            data["memoria_percent"],
            data["memoria_total"],
            data["disco_percent"],
            data["disco_total"]
        ))

        conn.commit()
        cur.close()
        conn.close()

        return {"status": "ok"}

    except Exception as e:
        return {"erro": str(e)}, 500

# =========================
# GET
# =========================
@app.route("/dados", methods=["GET"])
def listar():
    try:
        conn = get_conn()
        cur = conn.cursor()

        cur.execute("""
        SELECT host, timestamp, cpu,
               memoria_percent, memoria_total,
               disco_percent, disco_total
        FROM dados
        ORDER BY timestamp DESC
        LIMIT 1000
        """)

        rows = cur.fetchall()

        dados = [
            {
                "host": r[0],
                "timestamp": r[1],
                "cpu": r[2],
                "memoria_percent": r[3],
                "memoria_total": r[4],
                "disco_percent": r[5],
                "disco_total": r[6]
            }
            for r in rows
        ]

        cur.close()
        conn.close()

        return jsonify(dados)

    except Exception as e:
        return {"erro": str(e)}, 500

# =========================
# HEALTH
# =========================
@app.route("/health")
def health():
    return {"status": "ok"}

# =========================
# START
# =========================
if __name__ == "__main__":
    criar_tabela()
    app.run(host="0.0.0.0", port=8000)