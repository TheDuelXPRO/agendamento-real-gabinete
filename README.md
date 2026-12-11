# Agendamento de Visitas Guiadas — Real Gabinete Português de Leitura

Sistema web para agendamento de visitas guiadas ao Real Gabinete Português de Leitura,
desenvolvido como **Projeto Supervisionado de Extensão** do curso de Engenharia de Software (Infnet).

## Sobre

O Real Gabinete Português de Leitura, no Centro do Rio de Janeiro, é considerado uma das
bibliotecas mais belas do mundo e oferece visitas guiadas ao público. Este sistema permite
que o visitante consulte os horários disponíveis, escolha uma data e efetue o agendamento
informando nome, e-mail e número de pessoas. A instituição conta com um painel administrativo
protegido por login para cadastrar horários, definir a capacidade de cada visita, visualizar
e cancelar os agendamentos recebidos — sem depender de plataformas externas de venda de ingressos.

## Funcionalidades

- Listagem de horários disponíveis com número de vagas em tempo real
- Agendamento com controle de capacidade por horário
- Validações (data no passado, número de pessoas, vagas esgotadas)
- Painel administrativo protegido por login (senha com hash)
- Cadastro de novos horários pela equipe
- Cancelamento de agendamentos
- Resumo de total de agendamentos e visitantes previstos
- Geração de relatório de agendamentos em PDF pelo painel administrativo
- Envio opcional de e-mail de confirmação ao visitante

## Tecnologias

- **Python 3** com **Flask** (back-end)
- **SQLite** (banco de dados)
- **HTML5 / CSS3** (front-end, templates Jinja2)
- **Werkzeug** (hash de senha)
- **Gunicorn** (servidor para produção)

## Como executar localmente

```bash
# 1. Criar e ativar um ambiente virtual (recomendado)
python -m venv venv
source venv/bin/activate      # Linux/Mac
venv\Scripts\activate         # Windows

# 2. Instalar dependências
pip install -r requirements.txt

# 3. Rodar a aplicação
python app.py
```

Acesse `http://127.0.0.1:5000`. O banco e horários de exemplo são criados automaticamente.

### Acesso ao painel administrativo

- Usuário: `admin`
- Senha: `gabinete123`

> Em produção, defina as variáveis de ambiente `ADMIN_USUARIO`, `ADMIN_SENHA` e `SECRET_KEY`.

### E-mail de confirmação (opcional)

Para ativar o envio de e-mail, defina as variáveis `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`
e `SMTP_SENHA`. Sem elas, o sistema funciona normalmente, apenas sem enviar o e-mail.

## Publicação (deploy)

O projeto inclui `Procfile` e `gunicorn`, prontos para publicação gratuita em serviços
como Render ou Railway. Basta conectar o repositório GitHub e definir o comando de start
`gunicorn app:app`.

## Estrutura

```
agendamento-real-gabinete/
├── app.py               # aplicação Flask e rotas
├── requirements.txt
├── Procfile             # configuração de deploy
├── templates/           # páginas HTML (Jinja2)
│   ├── base.html
│   ├── index.html
│   ├── agendar.html
│   ├── login.html
│   └── admin.html
└── static/
    └── style.css
```

## Rotas principais

| Rota | Descrição |
|------|-----------|
| `/` | Lista os horários disponíveis |
| `/agendar/<id>` | Formulário de agendamento |
| `/login` | Login do administrador |
| `/logout` | Encerra a sessão do administrador |
| `/admin` | Painel administrativo (requer login) |
| `/admin/cancelar/<id>` | Cancela um agendamento (requer login) |

## Autor

Gabriel Rodrigues Consentino — Engenharia de Software, Instituto Infnet.
