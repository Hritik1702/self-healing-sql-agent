"""
ui/app.py
---------
Streamlit chat interface for the Self-Healing Text-to-SQL Agent.
Run with: streamlit run ui/app.py
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
from agent.graph import run_agent

# ── page config ────────────────────────────────────────────────────────
st.set_page_config(
    page_title="SQL Agent — Olist Analytics",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── custom CSS ─────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

.hero {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    border-radius: 16px;
    padding: 36px 40px;
    margin-bottom: 24px;
    border: 1px solid #0f3460;
}
.hero h1 {
    color: #e2e8f0;
    font-size: 2rem;
    font-weight: 600;
    margin: 0 0 8px 0;
}
.hero p {
    color: #94a3b8;
    font-size: 0.95rem;
    margin: 0;
    line-height: 1.6;
}
.hero .badge {
    display: inline-block;
    background: #0f3460;
    color: #60a5fa;
    font-size: 11px;
    font-weight: 500;
    padding: 3px 10px;
    border-radius: 20px;
    margin: 12px 4px 0 0;
    border: 1px solid #1e40af;
}

.stat-card {
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 16px 20px;
    text-align: center;
}
.stat-card .value {
    color: #60a5fa;
    font-size: 1.6rem;
    font-weight: 600;
}
.stat-card .label {
    color: #64748b;
    font-size: 0.75rem;
    margin-top: 4px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

.section-title {
    color: #94a3b8;
    font-size: 0.75rem;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-bottom: 10px;
}

.example-hint {
    background: #0f172a;
    border: 1px solid #1e293b;
    border-radius: 10px;
    padding: 14px 16px;
    font-size: 13px;
    color: #64748b;
    margin-bottom: 20px;
}

.attempt-box {
    background: #1a0a0a;
    border-left: 3px solid #ef4444;
    padding: 12px 16px;
    border-radius: 0 8px 8px 0;
    margin: 8px 0;
    font-family: 'Courier New', monospace;
    font-size: 12px;
    color: #fca5a5;
    line-height: 1.6;
}
.success-box {
    background: #0a1a0f;
    border-left: 3px solid #22c55e;
    padding: 12px 16px;
    border-radius: 0 8px 8px 0;
    margin: 8px 0;
    font-family: 'Courier New', monospace;
    font-size: 12px;
    color: #86efac;
    line-height: 1.6;
}
.answer-box {
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 18px 22px;
    font-size: 15px;
    color: #e2e8f0;
    line-height: 1.7;
    margin-top: 8px;
}
.heal-badge {
    display: inline-block;
    background: #451a03;
    color: #fb923c;
    font-size: 12px;
    font-weight: 500;
    padding: 4px 12px;
    border-radius: 20px;
    border: 1px solid #92400e;
    margin-top: 8px;
}
.success-badge {
    display: inline-block;
    background: #052e16;
    color: #4ade80;
    font-size: 12px;
    font-weight: 500;
    padding: 4px 12px;
    border-radius: 20px;
    border: 1px solid #166534;
    margin-top: 8px;
}
</style>
""", unsafe_allow_html=True)

# ── sidebar ────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🤖 SQL Agent")
    st.markdown("---")

    st.markdown("### How it works")
    st.markdown("""
1. **You ask** a question in plain English
2. **Agent fetches** the database schema
3. **Ollama LLM** writes a SQL query
4. **Agent executes** the query
5. If it **fails** → agent reads the error and **fixes itself**
6. Result is converted to a **natural language answer**
    """)

    st.markdown("---")
    st.markdown("### Dataset")
    st.markdown("""
**Olist Brazilian E-Commerce**
- 📦 99,441 orders
- 👥 99,441 customers
- 🏪 3,095 sellers
- 📝 99,224 reviews
- 💳 103,886 payments
    """)

    st.markdown("---")
    st.markdown("### Tech Stack")
    st.markdown("""
- 🧠 **LangGraph** — agent orchestration
- 🦙 **Ollama** (llama3.2:3b) — local LLM
- 🗃️ **SQLite** — database
- ⚡ **RTX 3050** — GPU acceleration
- 🎈 **Streamlit** — UI
    """)

    st.markdown("---")
    if st.button("🗑️ Clear chat history"):
        st.session_state.messages = []
        st.rerun()

# ── hero section ───────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <h1>🤖 Self-Healing Text-to-SQL Agent</h1>
    <p>
        Ask any question about the Olist e-commerce dataset in plain English.<br>
        The agent writes SQL, executes it, and if something goes wrong —
        it <strong style="color:#60a5fa">reads the error, fixes itself, and retries automatically</strong>.
        No human intervention needed.
    </p>
    <span class="badge">LangGraph</span>
    <span class="badge">Ollama llama3.2:3b</span>
    <span class="badge">RTX 3050 GPU</span>
    <span class="badge">SQLite</span>
    <span class="badge">100% Local</span>
    <span class="badge">Zero Cost</span>
</div>
""", unsafe_allow_html=True)

# ── stats row ──────────────────────────────────────────────────────────
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    st.markdown('<div class="stat-card"><div class="value">99K+</div><div class="label">Orders</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown('<div class="stat-card"><div class="value">3K+</div><div class="label">Sellers</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown('<div class="stat-card"><div class="value">9</div><div class="label">Tables</div></div>', unsafe_allow_html=True)
with c4:
    st.markdown('<div class="stat-card"><div class="value">90%</div><div class="label">Test Pass Rate</div></div>', unsafe_allow_html=True)
with c5:
    st.markdown('<div class="stat-card"><div class="value">~5s</div><div class="label">Avg Response</div></div>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── example queries ────────────────────────────────────────────────────
st.markdown('<div class="section-title">💡 Try an example query</div>', unsafe_allow_html=True)

examples = [
    "How many customers do we have?",
    "Show top 5 sellers by total revenue with city and state",
    "What is the average payment value per order?",
    "How many orders were delivered successfully?",
    "What is the average review score for all orders?",
    "Which payment type is most commonly used?",
]

cols = st.columns(3)
for i, example in enumerate(examples):
    if cols[i % 3].button(example, use_container_width=True):
        st.session_state["pending_question"] = example

st.markdown("<br>", unsafe_allow_html=True)

# ── helper to render attempt details ───────────────────────────────────
def render_attempts(attempts, sql_result):
    for att in attempts:
        status   = att.get("status", "")
        num      = att.get("attempt", "")
        sql      = att.get("sql", "")
        is_retry = att.get("is_retry", False)

        if status == "success":
            st.markdown(
                f'<div class="success-box">'
                f'✅ Attempt {num}{"  ·  self-healed ✨" if is_retry else ""}<br><br>'
                f'<b>SQL:</b> {sql}</div>',
                unsafe_allow_html=True
            )
        elif status == "failed":
            error = att.get("error", "")
            st.markdown(
                f'<div class="attempt-box">'
                f'❌ Attempt {num} failed<br><br>'
                f'<b>SQL:</b> {sql}<br><br>'
                f'<b>Error:</b> {error}</div>',
                unsafe_allow_html=True
            )

    if sql_result:
        st.markdown("**📊 Raw query results:**")
        st.code(sql_result)


# ── chat history ───────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and "details" in msg:
            details  = msg["details"]
            attempts = details.get("attempts", [])
            n        = len(attempts)
            healed   = n > 1 and not details.get("error_message")
            if healed:
                st.markdown(f'<div class="heal-badge">⚡ Self-healed in {n} attempts</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="success-badge">✅ Answered in {n} attempt</div>', unsafe_allow_html=True)
            with st.expander("🔍 See SQL & execution details"):
                render_attempts(attempts, details.get("sql_result", ""))


# ── run agent and display result ───────────────────────────────────────
def handle_question(question):
    st.session_state.messages.append({"role": "user", "content": question})

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("🧠 Agent is thinking..."):
            state = run_agent(question)

        answer   = state.get("final_answer", "No answer generated.")
        attempts = state.get("attempts", [])
        n        = len(attempts)
        healed   = n > 1 and not state.get("error_message")

        st.markdown(f'<div class="answer-box">{answer}</div>', unsafe_allow_html=True)

        if healed:
            st.markdown(f'<div class="heal-badge">⚡ Self-healed in {n} attempts</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="success-badge">✅ Answered in {n} attempt</div>', unsafe_allow_html=True)

        with st.expander("🔍 See SQL & execution details"):
            render_attempts(attempts, state.get("sql_result", ""))

        st.session_state.messages.append({
            "role": "assistant",
            "content": answer,
            "details": state
        })

    st.rerun()


# ── handle example button click ────────────────────────────────────────
if "pending_question" in st.session_state:
    question = st.session_state.pop("pending_question")
    handle_question(question)

# ── chat input ─────────────────────────────────────────────────────────
if question := st.chat_input("Ask anything about the Olist e-commerce data..."):
    handle_question(question)