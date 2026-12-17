# Expense Tracker API

![CI](https://github.com/zevitodev/api-controle-gastos/actions/workflows/ci.yml/badge.svg)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-47A248?logo=mongodb&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

API REST de finanças pessoais: cadastro de receitas e despesas com autenticação JWT e relatórios mensais e anuais calculados no próprio MongoDB.

*REST API for personal finances: income and expenses with JWT authentication, plus monthly and yearly reports computed inside MongoDB. [English below](#english).*

![Documentação interativa (Swagger)](docs/swagger.png)

## Funcionalidades

- **Autenticação JWT** (OAuth2 password flow):
  - senhas com hash **Argon2id**;
  - mesma resposta e mesmo tempo de resposta para "e-mail não existe" e "senha errada", para não revelar quais e-mails estão cadastrados;
  - e-mail único garantido por índice no banco.
- **CRUD de transações:**
  - filtros por mês, tipo e categoria, com paginação;
  - cada usuário só enxerga os próprios dados. Um id de outro usuário devolve **404**, nunca 403, para não confirmar que o registro existe.
- **Relatórios:**
  - resumo do mês: receitas, despesas, saldo e gastos por categoria, calculados em uma única agregação (`$facet`);
  - relatório do ano com os 12 meses (meses sem movimento aparecem zerados).
- **Dinheiro exato:** valores guardados em centavos (inteiros) e expostos como decimal em texto (`"12.50"`). Nada de erro de arredondamento de `float`.
- **Validação** de entrada com Pydantic: valor positivo com no máximo 2 casas decimais, mês no formato `YYYY-MM`, e-mail válido.
- **`/health`** confere a conexão com o banco e é usado pelo healthcheck do Docker.

## Stack

| | |
|---|---|
| API | FastAPI, Pydantic v2 |
| Banco | MongoDB 7, com o driver assíncrono oficial (PyMongo Async) |
| Segurança | PyJWT, pwdlib (Argon2id) |
| Testes | pytest e httpx contra um MongoDB real |
| Qualidade | Ruff (lint e formatação) |
| Infra | Docker, Docker Compose, GitHub Actions |

## Como rodar

### Com Docker (recomendado)

```bash
cp .env.example .env
# gere um segredo e cole em JWT_SECRET no .env:
python -c "import secrets; print(secrets.token_urlsafe(48))"
docker compose up -d --build
```

Abra **http://localhost:8000/docs**. Use `POST /auth/register` para criar um usuário, clique em **Authorize** e entre com o e-mail e a senha.

### Sem Docker

Requer Python 3.12+ e um MongoDB rodando em `localhost:27017`.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env             # e preencha JWT_SECRET
uvicorn app.main:app --reload
```

### Testes

Os testes usam um MongoDB de verdade (banco `expense_tracker_test`, apagado antes de cada teste):

```bash
docker run -d -p 27017:27017 --name mongo-test mongo:7
pytest -v
ruff check . && ruff format --check .
```

No GitHub Actions, o MongoDB sobe como serviço do workflow ([`ci.yml`](.github/workflows/ci.yml)).

## Endpoints

| Método | Rota | Descrição |
|---|---|---|
| POST | `/auth/register` | Cria usuário |
| POST | `/auth/login` | Devolve o token JWT |
| GET | `/users/me` | Dados do usuário logado |
| POST | `/transactions` | Cria receita ou despesa |
| GET | `/transactions` | Lista com filtros (`month`, `type`, `category`) e paginação (`limit`, `offset`) |
| GET | `/transactions/{id}` | Detalhe |
| PATCH | `/transactions/{id}` | Altera só os campos enviados |
| DELETE | `/transactions/{id}` | Remove |
| GET | `/reports/summary?month=2026-12` | Resumo do mês e gastos por categoria |
| GET | `/reports/yearly?year=2026` | Totais dos 12 meses |
| GET | `/health` | Saúde da API e do banco |

Exemplo de resposta de `/reports/summary`:

```json
{
  "month": "2026-12",
  "income": "2500.00",
  "expense": "945.40",
  "balance": "1554.60",
  "expenses_by_category": [
    { "category": "aluguel", "total": "899.90", "count": 1 },
    { "category": "mercado", "total": "45.50", "count": 1 }
  ]
}
```

## Estrutura

```
app/
├── main.py            # criação da app, lifespan (conexão e índices), /health
├── config.py          # configurações via variáveis de ambiente
├── database.py        # índices do MongoDB
├── dependencies.py    # injeção de dependências: banco e usuário logado
├── security.py        # hash de senha e JWT
├── schemas.py         # modelos Pydantic de entrada e saída
├── money.py / dates.py
└── routers/           # auth, transactions, reports
tests/                 # 16 testes de integração
```

## Decisões técnicas

- **Centavos em inteiros:** `0.1 + 0.2 != 0.3` em ponto flutuante. Guardar centavos deixa as somas do `$sum` exatas.
- **Agregações no banco:** o relatório é calculado pelo MongoDB em uma consulta, não carregando tudo para o Python.
- **Índice composto** `(user_id, date, created_at)`: atende ao filtro e à ordenação de todas as consultas de transações.
- **Testes de integração com banco real**, em vez de mocks: pegam erros de consulta e agregação que um mock não pegaria.
- **Segredo JWT obrigatório**, com no mínimo 32 caracteres: a API não sobe com um segredo fraco ou padrão.
- **Container sem root**, com healthcheck.

---

## English

REST API for personal finance tracking, built with **FastAPI** and **MongoDB**.

- JWT authentication (OAuth2 password flow) with Argon2id password hashing. Failed logins give the same response whether the e-mail exists or not, so the API does not reveal registered e-mails.
- Transactions CRUD with filters and pagination. Strict per-user isolation: another user's id returns 404.
- Monthly summary (with expenses by category) and yearly report, computed with MongoDB aggregation pipelines.
- Money stored as integer cents for exact sums.
- 16 integration tests against a real MongoDB, Ruff lint and GitHub Actions CI with a MongoDB service container.
- Dockerized (non-root container with a healthcheck) and run with Docker Compose.

Run it with `cp .env.example .env` (set `JWT_SECRET`), then `docker compose up -d --build`, and open `http://localhost:8000/docs`.

---

Desenvolvido por **Victor Ramos** · [LinkedIn](https://www.linkedin.com/in/victor-ramos-255099239/)
