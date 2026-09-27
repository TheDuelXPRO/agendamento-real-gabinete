"""
Sistema de Agendamento de Visitas Guiadas - Real Gabinete Português de Leitura
Projeto Supervisionado de Extensão - Engenharia de Software (Infnet)
"""

from flask import Flask, render_template, request, redirect, url_for, flash
from datetime import datetime
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "real-gabinete-2026"

DB = os.path.join(os.path.dirname(__file__), "database.db")


def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS horarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,
            hora TEXT NOT NULL,
            capacidade INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS agendamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            horario_id INTEGER NOT NULL,
            nome TEXT NOT NULL,
            email TEXT NOT NULL,
            qtd_pessoas INTEGER NOT NULL,
            criado_em TEXT NOT NULL,
            FOREIGN KEY (horario_id) REFERENCES horarios (id)
        );
    """)
    # Cria alguns horários de exemplo se a tabela estiver vazia
    if conn.execute("SELECT COUNT(*) FROM horarios").fetchone()[0] == 0:
        exemplos = [
            ("2026-10-06", "10:30", 20),
            ("2026-10-08", "15:00", 20),
            ("2026-10-13", "10:30", 20),
            ("2026-10-15", "15:00", 20),
        ]
        conn.executemany(
            "INSERT INTO horarios (data, hora, capacidade) VALUES (?, ?, ?)", exemplos
        )
    conn.commit()
    conn.close()


def vagas_restantes(conn, horario):
    ocupadas = conn.execute(
        "SELECT COALESCE(SUM(qtd_pessoas), 0) FROM agendamentos WHERE horario_id = ?",
        (horario["id"],),
    ).fetchone()[0]
    return horario["capacidade"] - ocupadas


@app.route("/")
def index():
    conn = get_db()
    horarios = conn.execute(
        "SELECT * FROM horarios ORDER BY data, hora"
    ).fetchall()
    lista = [dict(h, vagas=vagas_restantes(conn, h)) for h in horarios]
    conn.close()
    return render_template("index.html", horarios=lista)


@app.route("/agendar/<int:horario_id>", methods=["GET", "POST"])
def agendar(horario_id):
    conn = get_db()
    horario = conn.execute(
        "SELECT * FROM horarios WHERE id = ?", (horario_id,)
    ).fetchone()

    if horario is None:
        conn.close()
        flash("Horário não encontrado.")
        return redirect(url_for("index"))

    if request.method == "POST":
        nome = request.form["nome"].strip()
        email = request.form["email"].strip()
        qtd = int(request.form["qtd_pessoas"])

        restantes = vagas_restantes(conn, horario)
        if qtd > restantes:
            flash(f"Não há vagas suficientes. Restam {restantes}.")
            conn.close()
            return redirect(url_for("agendar", horario_id=horario_id))

        conn.execute(
            """INSERT INTO agendamentos (horario_id, nome, email, qtd_pessoas, criado_em)
               VALUES (?, ?, ?, ?, ?)""",
            (horario_id, nome, email, qtd, datetime.now().strftime("%Y-%m-%d %H:%M")),
        )
        conn.commit()
        conn.close()
        flash("Visita agendada com sucesso!")
        return redirect(url_for("index"))

    vagas = vagas_restantes(conn, horario)
    conn.close()
    return render_template("agendar.html", horario=horario, vagas=vagas)


@app.route("/admin")
def admin():
    conn = get_db()
    agendamentos = conn.execute("""
        SELECT a.*, h.data, h.hora
        FROM agendamentos a
        JOIN horarios h ON a.horario_id = h.id
        ORDER BY h.data, h.hora
    """).fetchall()
    conn.close()
    return render_template("admin.html", agendamentos=agendamentos)


@app.route("/admin/horario", methods=["POST"])
def novo_horario():
    conn = get_db()
    conn.execute(
        "INSERT INTO horarios (data, hora, capacidade) VALUES (?, ?, ?)",
        (request.form["data"], request.form["hora"], int(request.form["capacidade"])),
    )
    conn.commit()
    conn.close()
    flash("Horário cadastrado.")
    return redirect(url_for("admin"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
