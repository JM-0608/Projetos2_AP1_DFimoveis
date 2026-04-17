# 🏠 DB_DFImóveis — Projetos II

Projeto de webscraping, API e dashboard dos imóveis do Distrito Federal usando dados do site **DFImóveis.com.br**.

---

## 🗂️ Estrutura do Projeto

```
dfimoveis/
├── backend/
│   ├── __init__.py
│   ├── database.py      # Conexão SQLAlchemy (SQLite local / PostgreSQL Render)
│   ├── models.py        # Tabelas: Imoveis, TipoOperacao, TipoImovel, Imobiliaria
│   ├── schemas.py       # Schemas Pydantic (validação e serialização)
│   ├── scraper.py       # Webscraping com Selenium/undetected-chromedriver
│   └── main.py          # FastAPI — rotas e endpoints
├── frontend/
│   └── app.py           # Dashboard Streamlit
├── requirements.txt
├── pyproject.toml       # Ambiente UV
├── render.yaml          # Deploy Render.com
└── README.md
```

---

## 🗄️ Banco de Dados (`DB_DFImoveis`)

### Tabelas e Relacionamentos

```
TipoOperacao          TipoImovel
─────────────         ─────────────
PK id                 PK id
   nome_operacao         nome_tipo_imovel
   (ALUGUEL/VENDA)       (APARTAMENTO/CASA...)

Imobiliaria
─────────────
PK id
   creci
   nome_imobiliaria

Imoveis
───────────────────────────────────
PK id
   endereco
   bairro
   cidade
   tamanho_m2
   preco
   quartos
   suites
   vagas
   link
   data_coleta
FK imobiliaria_id    → Imobiliaria.id
FK tipo_operacao_id  → TipoOperacao.id
FK tipo_imovel_id    → TipoImovel.id
```

---

## ⚙️ Configuração do Ambiente (UV)

```bash
# 1. Instalar UV (gerenciador de ambiente Python moderno)
pip install uv

# 2. Criar e ativar ambiente virtual
uv venv
source .venv/bin/activate      # Linux/Mac
.venv\Scripts\activate         # Windows

# 3. Instalar dependências
uv pip install -r requirements.txt
```

---

## 🚀 Rodando Localmente

### Backend (FastAPI)
```bash
uvicorn backend.main:app --reload
# Acesse: http://localhost:8000
# Docs:   http://localhost:8000/docs
```

### Frontend (Streamlit)
```bash
# Em outro terminal
streamlit run frontend/app.py
# Acesse: http://localhost:8501
```

---

## 🤖 Endpoints da API

| Método | Rota | Descrição |
|--------|------|-----------|
| `GET` | `/health` | Health check |
| `POST` | `/scraping/run` | Executa webscraping e salva no banco |
| `GET` | `/imoveis` | Lista imóveis com filtros |
| `GET` | `/imoveis/resumo` | Estatísticas gerais |
| `GET` | `/imoveis/{id}` | Detalhe de um imóvel |
| `GET` | `/imobiliarias` | Lista imobiliárias |

### Exemplo: POST /scraping/run
```json
{
  "tipo_operacao": "ALUGUEL",
  "tipo_imovel": "APARTAMENTO",
  "estado": "DF",
  "cidade": "PLANO PILOTO",
  "bairro": ""
}
```

### Exemplo: GET /imoveis com filtros
```
GET /imoveis?tipo_operacao=ALUGUEL&bairro=ASA+NORTE&preco_max=3000&limit=50
```

---

## ☁️ Deploy no Render.com

1. Faça push do projeto para um repositório GitHub
2. Acesse [render.com](https://render.com) e clique em **New → Blueprint**
3. Conecte o repositório — o Render detectará o `render.yaml` automaticamente
4. Ele criará:
   - **dfimoveis-db** — PostgreSQL (gratuito)
   - **dfimoveis-api** — FastAPI + Chrome instalado
   - **dfimoveis-frontend** — Streamlit apontando para a API
5. Aguarde o build (~5 min) e acesse as URLs geradas

### Variáveis de Ambiente Necessárias
| Variável | Valor |
|----------|-------|
| `DATABASE_URL` | Preenchida automaticamente pelo Render |
| `API_URL` | URL do serviço dfimoveis-api no Render |

---

## 🔄 Scraping Diário (Cron Job)

No Render.com, crie um **Cron Job** (New → Cron Job):
- **Command:** `curl -X POST https://sua-api.onrender.com/scraping/run -H "Content-Type: application/json" -d '{"tipo_operacao":"ALUGUEL","tipo_imovel":"APARTAMENTO","estado":"DF","cidade":"PLANO PILOTO","bairro":""}'`
- **Schedule:** `0 6 * * *` (todo dia às 6h)

---

## 📋 Parâmetros de Busca Disponíveis

| Parâmetro | Opções |
|-----------|--------|
| `tipo_operacao` | ALUGUEL, VENDA |
| `tipo_imovel` | APARTAMENTO, CASA, KITNET, STUDIO, COBERTURA, SOBRADO |
| `estado` | DF |
| `cidade` | PLANO PILOTO, TAGUATINGA, BRASILIA, CEILANDIA, ... |
| `bairro` | Nome do bairro ou vazio para todos |
