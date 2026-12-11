"""
Sistema de Agendamento de Visitas Guiadas - Real Gabinete Português de Leitura
Projeto Supervisionado de Extensão - Engenharia de Software (Infnet)
"""

from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file
from functools import wraps
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
import io
import smtplib
from email.message import EmailMessage

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "real-gabinete-2026")

DB = os.path.join(os.path.dirname(__file__), "database.db")

# Credenciais do painel administrativo.
# Em produção, defina ADMIN_USUARIO e ADMIN_SENHA como variáveis de ambiente.
ADMIN_USUARIO = os.environ.get("ADMIN_USUARIO", "admin")
ADMIN_SENHA_HASH = generate_password_hash(os.environ.get("ADMIN_SENHA", "gabinete123"))

# Configuração de e-mail (opcional). Se as variáveis não estiverem definidas,
# o sistema funciona normalmente, apenas sem enviar o e-mail de confirmação.
SMTP_HOST = os.environ.get("SMTP_HOST")
SMTP_PORT = int(os.environ.get("SMTP_PORT", 587))
SMTP_USER = os.environ.get("SMTP_USER")
SMTP_SENHA = os.environ.get("SMTP_SENHA")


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
    if conn.execute("SELECT COUNT(*) FROM horarios").fetchone()[0] == 0:
        exemplos = [
            ("2026-12-15", "10:30", 20),
            ("2026-12-17", "15:00", 20),
            ("2026-12-22", "10:30", 20),
            ("2027-01-06", "15:00", 20),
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


def enviar_confirmacao(destino, nome, data, hora, qtd):
    """Envia e-mail de confirmação. Silencioso se o SMTP não estiver configurado."""
    if not (SMTP_HOST and SMTP_USER and SMTP_SENHA):
        return False
    try:
        msg = EmailMessage()
        msg["Subject"] = "Confirmação de visita guiada - Real Gabinete"
        msg["From"] = SMTP_USER
        msg["To"] = destino
        msg.set_content(
            f"Olá, {nome}!\n\n"
            f"Sua visita guiada ao Real Gabinete Português de Leitura está confirmada.\n\n"
            f"Data: {data}\nHorário: {hora}\nPessoas: {qtd}\n\n"
            f"Endereço: Rua Luís de Camões, 30 - Centro, Rio de Janeiro.\n"
            f"Recomendamos chegar com 10 minutos de antecedência.\n\n"
            f"Até breve!"
        )
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as servidor:
            servidor.starttls()
            servidor.login(SMTP_USER, SMTP_SENHA)
            servidor.send_message(msg)
        return True
    except Exception:
        # Não interrompe o agendamento se o e-mail falhar.
        return False


def login_obrigatorio(f):
    """Protege rotas que exigem administrador autenticado."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            flash("Faça login para acessar o painel administrativo.")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


@app.route("/")
def index():
    conn = get_db()
    horarios = conn.execute("SELECT * FROM horarios ORDER BY data, hora").fetchall()
    lista = [dict(h, vagas=vagas_restantes(conn, h)) for h in horarios]
    conn.close()
    return render_template("index.html", horarios=lista)


@app.route("/agendar/<int:horario_id>", methods=["GET", "POST"])
def agendar(horario_id):
    conn = get_db()
    horario = conn.execute("SELECT * FROM horarios WHERE id = ?", (horario_id,)).fetchone()

    if horario is None:
        conn.close()
        flash("Horário não encontrado.")
        return redirect(url_for("index"))

    if request.method == "POST":
        nome = request.form["nome"].strip()
        email = request.form["email"].strip()
        qtd = int(request.form["qtd_pessoas"])

        # Validação de data no passado
        try:
            data_visita = datetime.strptime(horario["data"], "%Y-%m-%d").date()
            if data_visita < datetime.now().date():
                flash("Esta data já passou e não aceita novos agendamentos.")
                conn.close()
                return redirect(url_for("index"))
        except ValueError:
            pass

        restantes = vagas_restantes(conn, horario)
        if qtd < 1:
            flash("Informe pelo menos 1 pessoa.")
            conn.close()
            return redirect(url_for("agendar", horario_id=horario_id))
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

        enviar_confirmacao(email, nome, horario["data"], horario["hora"], qtd)
        flash("Visita agendada com sucesso!")
        return redirect(url_for("index"))

    vagas = vagas_restantes(conn, horario)
    conn.close()
    return render_template("agendar.html", horario=horario, vagas=vagas)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usuario = request.form["usuario"].strip()
        senha = request.form["senha"]
        if usuario == ADMIN_USUARIO and check_password_hash(ADMIN_SENHA_HASH, senha):
            session["admin"] = True
            flash("Login efetuado com sucesso.")
            return redirect(url_for("admin"))
        flash("Usuário ou senha inválidos.")
        return redirect(url_for("login"))
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.pop("admin", None)
    flash("Sessão encerrada.")
    return redirect(url_for("index"))


@app.route("/admin")
@login_obrigatorio
def admin():
    conn = get_db()
    agendamentos = conn.execute("""
        SELECT a.*, h.data, h.hora
        FROM agendamentos a
        JOIN horarios h ON a.horario_id = h.id
        ORDER BY h.data, h.hora
    """).fetchall()
    total_visitantes = sum(a["qtd_pessoas"] for a in agendamentos)
    conn.close()
    return render_template("admin.html", agendamentos=agendamentos,
                           total_visitantes=total_visitantes)


@app.route("/admin/horario", methods=["POST"])
@login_obrigatorio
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


@app.route("/admin/cancelar/<int:agendamento_id>", methods=["POST"])
@login_obrigatorio
def cancelar(agendamento_id):
    conn = get_db()
    conn.execute("DELETE FROM agendamentos WHERE id = ?", (agendamento_id,))
    conn.commit()
    conn.close()
    flash("Agendamento cancelado.")
    return redirect(url_for("admin"))


@app.route("/admin/relatorio.pdf")
@login_obrigatorio
def relatorio_pdf():
    """Gera um PDF com a lista de agendamentos para a equipe do Real Gabinete."""
    conn = get_db()
    agendamentos = conn.execute("""
        SELECT a.*, h.data, h.hora
        FROM agendamentos a
        JOIN horarios h ON a.horario_id = h.id
        ORDER BY h.data, h.hora
    """).fetchall()
    total_visitantes = sum(a["qtd_pessoas"] for a in agendamentos)
    conn.close()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=2*cm, bottomMargin=2*cm,
                            leftMargin=2*cm, rightMargin=2*cm,
                            title="Relatório de Agendamentos")
    styles = getSampleStyleSheet()
    tinta = colors.HexColor("#1c2a3a")
    story = []

    story.append(Paragraph("Real Gabinete Português de Leitura", styles["Title"]))
    story.append(Paragraph("Relatório de Agendamentos de Visitas Guiadas", styles["Heading2"]))
    story.append(Paragraph(
        "Emitido em " + datetime.now().strftime("%d/%m/%Y %H:%M"), styles["Normal"]))
    story.append(Spacer(1, 12))
    story.append(Paragraph(
        f"Total de agendamentos: {len(agendamentos)} &nbsp;·&nbsp; "
        f"Visitantes previstos: {total_visitantes}", styles["Normal"]))
    story.append(Spacer(1, 12))

    dados = [["Data", "Hora", "Nome", "E-mail", "Pessoas"]]
    for a in agendamentos:
        dados.append([a["data"], a["hora"], a["nome"], a["email"], str(a["qtd_pessoas"])])

    if len(dados) == 1:
        dados.append(["—", "—", "Nenhum agendamento registrado", "—", "—"])

    tabela = Table(dados, colWidths=[2.5*cm, 1.8*cm, 4.5*cm, 5.5*cm, 1.7*cm])
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), tinta),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e3ddd0")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7f4ee")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(tabela)
    doc.build(story)
    buffer.seek(0)

    return send_file(buffer, mimetype="application/pdf", as_attachment=True,
                     download_name="relatorio_agendamentos.pdf")


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
