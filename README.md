# Agendamento de Visitas Guiadas — Real Gabinete Português de Leitura

Sistema web para agendamento de visitas guiadas ao Real Gabinete Português de Leitura,
desenvolvido como **Projeto Supervisionado de Extensão** do curso de Engenharia de Software (Infnet).

## Sobre

O sistema permite que o visitante consulte os horários disponíveis, escolha uma data
e efetue o agendamento informando nome, e-mail e número de pessoas. A instituição
conta com um painel administrativo para cadastrar horários, definir a capacidade de
cada visita e visualizar os agendamentos recebidos — sem depender de plataformas
externas de venda de ingressos.

## Tecnologias

- **Python 3** com **Flask** (back-end)
- **SQLite** (banco de dados)
- **HTML5 / CSS3** (front-end)

## Como executar

```bash
# 1. Criar e ativar um ambiente virtual (opcional, recomendado)
python -m venv venv
source venv/bin/activate      # Linux/Mac
venv\Scripts\activate         # Windows

# 2. Instalar dependências
pip install -r requirements.txt

# 3. Rodar a aplicação
python app.py
```

Acesse `http://127.0.0.1:5000` no navegador.
O banco de dados e alguns horários de exemplo são criados automaticamente na primeira execução.

## Estrutura

```
agendamento-real-gabinete/
├── app.py               # aplicação Flask e rotas
├── requirements.txt
├── templates/           # páginas HTML (Jinja2)
│   ├── base.html
│   ├── index.html       # lista de horários / agendamento
│   ├── agendar.html     # formulário de agendamento
│   └── admin.html       # painel administrativo
└── static/
    └── style.css
```

## Rotas principais

| Rota | Descrição |
|------|-----------|
| `/` | Lista os horários disponíveis |
| `/agendar/<id>` | Formulário de agendamento de um horário |
| `/admin` | Painel: cadastro de horários e lista de agendamentos |

## Próximos passos

- Autenticação para o painel administrativo
- Envio de e-mail de confirmação ao visitante
- Cancelamento de agendamento
