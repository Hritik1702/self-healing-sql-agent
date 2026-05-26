# Self-Healing Text-to-SQL Agent

A production-grade AI agent that converts natural language questions into SQL queries, executes them, and **automatically fixes itself** when queries fail — no human intervention needed.

Built with **LangGraph**, **Ollama (local LLM)**, and the real **Olist Brazilian E-Commerce dataset** (99K+ orders). Runs 100% locally with zero API costs.

---

## Demo

Ask a question in plain English:
The agent:
1. 📋 Fetches the database schema
2. 🧠 Writes a SQL query using local LLM
3. ⚡ Executes the query
4. 🔄 If it fails → reads the error → fixes itself → retries
5. 💬 Returns a natural language answer

---

## Key Features

- **Self-healing loop** — agent reads SQL errors and rewrites queries automatically (up to 3 retries)
- **LangGraph orchestration** — proper state machine with conditional branching, not just a linear chain
- **100% local** — Ollama runs on your machine, zero cloud costs, zero data privacy concerns
- **GPU accelerated** — runs on NVIDIA RTX 3050, ~5s per query
- **Real dataset** — Olist Brazilian E-Commerce with 99,441 orders across 9 tables
- **Safety guard** — blocks all write operations (DROP, DELETE, UPDATE etc.) — read-only agent
- **Structured output** — Pydantic parsing ensures clean SQL extraction from LLM output
- **90% test pass rate** — verified across 10 queries from simple COUNT to complex multi-table JOINs

---

## Architecture
User Question
↓
fetch_schema → generate_sql → execute_sql
↓
┌── success → generate_answer → Answer
│
├── error + retries < 3 → reflect_and_fix → execute_sql
│
└── error + retries ≥ 3 → graceful_fail → Error message

### LangGraph Nodes

| Node | Responsibility |
|---|---|
| `fetch_schema` | Introspects SQLite DB — returns all tables, columns, FK relationships |
| `generate_sql` | Ollama LLM writes a SQL query from schema + question |
| `execute_sql` | Runs the query safely, catches and formats errors |
| `reflect_and_fix` | **Self-healing** — LLM reads failed SQL + error, rewrites the query |
| `generate_answer` | Converts raw SQL rows into natural language answer |
| `graceful_fail` | Returns helpful message when max retries exceeded |

---

##  Dataset — Olist Brazilian E-Commerce

Real e-commerce data from Kaggle with 9 tables:

| Table | Rows |
|---|---|
| customers | 99,441 |
| orders | 99,441 |
| order_items | 112,650 |
| order_payments | 103,886 |
| order_reviews | 99,224 |
| products | 32,951 |
| sellers | 3,095 |
| geolocation | 1,000,163 |

---

##  Tech Stack

| Layer | Tool | Why |
|---|---|---|
| LLM | Ollama (llama3.2:3b) | Local, free, GPU accelerated |
| Orchestration | LangGraph | State machine for self-healing loop |
| Database | SQLite + SQLAlchemy | Zero setup, file-based |
| Tools | LangChain @tool | Schema inspector + SQL executor |
| Output parsing | Pydantic | Structured SQL extraction |
| UI | Streamlit | Fast, clean chat interface |
| GPU | NVIDIA RTX 3050 | ~5s response time |

---

##  Project Structure
sql_agent/
├── agent/
│   ├── graph.py        # LangGraph state machine — wires all nodes
│   ├── nodes.py        # 6 agent nodes including self-healing logic
│   └── state.py        # Shared AgentState TypedDict
├── db/
│   ├── schema.py       # SQLite connection + table creation
│   └── seed.py         # Faker-based seed data generator
├── tools/
│   ├── schema_tool.py  # LangChain tool — DB introspection
│   └── sql_tool.py     # LangChain tool — safe SQL executor
├── ui/
│   └── app.py          # Streamlit chat interface
├── tests.py            # 10-query test suite with metrics
└── requirements.txt

---

## 🚀 Getting Started

### Prerequisites
- Python 3.12+
- [Ollama](https://ollama.com) installed
- NVIDIA GPU (optional but recommended)
- Olist SQLite dataset from [Kaggle](https://www.kaggle.com/datasets/terencicp/e-commerce-dataset-by-olist-as-an-sqlite-database)

### Installation

```bash
# Clone the repo
git clone https://github.com/Hritik1702/self-healing-sql-agent.git
cd self-healing-sql-agent

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Mac/Linux

# Install dependencies
pip install -r requirements.txt

# Pull the Ollama model
ollama pull llama3.2:3b
```

### Setup Database

```bash
# Option 1: Use Olist real dataset (recommended)
# Download olist.sqlite from Kaggle and place in db/

# Option 2: Generate fake e-commerce data
python -m db.seed
```

### Run the App

```bash
streamlit run ui/app.py
```

Open `http://localhost:8501` in your browser.

### Run Tests

```bash
python tests.py
```

---
