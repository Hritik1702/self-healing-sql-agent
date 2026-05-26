"""
agent/nodes.py
--------------
Each function here is one node in the LangGraph state machine.
Nodes read from AgentState, do one job, and return a dict
of only the fields they updated.
"""

from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage
from agent.state import AgentState
from tools.schema_tool import get_schema
from tools.sql_tool import execute_sql

# ── LLM — GPU accelerated (RTX 3050) ──────────────────────────────────
llm = ChatOllama(model="llama3.2:3b", temperature=0, num_gpu=1)

# ── Olist database join paths (injected into every prompt) ─────────────
OLIST_CONTEXT = """
CORRECT JOIN PATHS FOR THIS DATABASE:
- sellers JOIN order_items ON sellers.seller_id = order_items.seller_id
- order_items JOIN orders ON order_items.order_id = orders.order_id
- orders JOIN order_payments ON orders.order_id = order_payments.order_id
- orders JOIN order_reviews ON orders.order_id = order_reviews.order_id
- customers JOIN orders ON customers.customer_id = orders.customer_id

COLUMN REFERENCE:
- sellers: seller_id, seller_zip_code_prefix, seller_city, seller_state
- orders: order_id, customer_id, order_status, order_purchase_timestamp, order_delivered_customer_date
- order_items: order_id, order_item_id, product_id, seller_id, price, freight_value
- order_payments: order_id, payment_sequential, payment_type, payment_installments, payment_value
- order_reviews: review_id, order_id, review_score, review_comment_title, review_comment_message
- customers: customer_id, customer_zip_code_prefix, customer_city, customer_state

EXAMPLE 1 — top sellers by revenue:
SELECT s.seller_id, s.seller_city, s.seller_state,
       SUM(oi.price) AS total_revenue,
       COUNT(DISTINCT oi.order_id) AS num_orders
FROM sellers s
JOIN order_items oi ON s.seller_id = oi.seller_id
GROUP BY s.seller_id
ORDER BY total_revenue DESC
LIMIT 10

EXAMPLE 2 — average review score:
SELECT AVG(review_score) AS avg_score FROM order_reviews

EXAMPLE 3 — orders by status:
SELECT order_status, COUNT(*) AS total
FROM orders
GROUP BY order_status
ORDER BY total DESC

EXAMPLE 4 — total revenue by seller city:
SELECT s.seller_city, SUM(oi.price) AS total_revenue
FROM sellers s
JOIN order_items oi ON s.seller_id = oi.seller_id
GROUP BY s.seller_city
ORDER BY total_revenue DESC
LIMIT 10

EXAMPLE 5 — delivery time in days:
SELECT ROUND(AVG(JULIANDAY(order_delivered_customer_date) - JULIANDAY(order_purchase_timestamp)), 1) AS avg_delivery_days
FROM orders
WHERE order_delivered_customer_date IS NOT NULL
"""


# ── node 1: fetch_schema ───────────────────────────────────────────────
def fetch_schema(state: AgentState) -> dict:
    print("\n[node] fetch_schema")
    schema = get_schema.invoke({})
    return {"schema": schema}


# ── node 2: generate_sql ───────────────────────────────────────────────
def generate_sql(state: AgentState) -> dict:
    print("[node] generate_sql")

    system_prompt = f"""You are an expert SQL writer for SQLite databases.
You will be given a database schema and a question.
Your job is to write a single valid SQLite SELECT query that answers the question.

DATABASE SCHEMA:
{state['schema']}

{OLIST_CONTEXT}

STRICT RULES:
- Write only a single SQL SELECT statement
- Do not use markdown, backticks, or explanation
- Output only the raw SQL query and nothing else
- Use ONLY column names listed in COLUMN REFERENCE above
- Use ONLY join paths listed in CORRECT JOIN PATHS above
- SQLite does NOT have DATEDIFF or JULIANDIFF — use JULIANDAY(date1) - JULIANDAY(date2)
- For string comparisons use LIKE with % wildcards
- Always use table aliases for clarity in JOINs
- If a column might be NULL add WHERE column IS NOT NULL
"""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"Question: {state['question']}"),
    ]

    response = llm.invoke(messages)
    sql = response.content.strip()
    sql = sql.replace("```sql", "").replace("```", "").strip()

    print(f"[sql generated] {sql}")

    attempts = state.get("attempts", [])
    attempts.append({
        "attempt": len(attempts) + 1,
        "sql": sql,
        "status": "pending"
    })

    return {"sql_query": sql, "attempts": attempts}


# ── node 3: execute_sql ────────────────────────────────────────────────
def run_sql(state: AgentState) -> dict:
    print("[node] run_sql")

    result = execute_sql.invoke({"sql": state["sql_query"]})
    attempts = state.get("attempts", [])

    if result.startswith("SQL_ERROR") or result.startswith("SAFETY_ERROR"):
        print(f"[sql failed] {result}")
        if attempts:
            attempts[-1]["status"] = "failed"
            attempts[-1]["error"] = result
        return {
            "sql_result": "",
            "error_message": result,
            "attempts": attempts
        }
    else:
        print(f"[sql success] {result[:80]}...")
        if attempts:
            attempts[-1]["status"] = "success"
        return {
            "sql_result": result,
            "error_message": "",
            "attempts": attempts
        }


# ── node 4: reflect_and_fix ────────────────────────────────────────────
def reflect_and_fix(state: AgentState) -> dict:
    retry_count = state.get("retry_count", 0) + 1
    print(f"[node] reflect_and_fix — attempt {retry_count}")

    system_prompt = f"""You are an expert SQL debugger for SQLite databases.
A SQL query failed with an error. Your job is to fix it.

DATABASE SCHEMA:
{state['schema']}

{OLIST_CONTEXT}

STRICT RULES:
- Output only the corrected raw SQL query, nothing else
- No markdown, no backticks, no explanation
- Use ONLY column names listed in COLUMN REFERENCE above
- Use ONLY join paths listed in CORRECT JOIN PATHS above
- Fix the exact error mentioned, do not change unrelated parts
- SQLite does NOT have DATEDIFF or JULIANDIFF — use JULIANDAY(date1) - JULIANDAY(date2)
- Always wrap date calculations in ROUND(..., 1)
- If a column might be NULL add WHERE column IS NOT NULL
"""

    human_prompt = f"""Original question: {state['question']}

Failed SQL query:
{state['sql_query']}

Error message:
{state['error_message']}

Write the corrected SQL query:"""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=human_prompt),
    ]

    response = llm.invoke(messages)
    fixed_sql = response.content.strip()
    fixed_sql = fixed_sql.replace("```sql", "").replace("```", "").strip()

    print(f"[fixed sql] {fixed_sql}")

    attempts = state.get("attempts", [])
    attempts.append({
        "attempt": len(attempts) + 1,
        "sql": fixed_sql,
        "status": "pending",
        "is_retry": True
    })

    return {
        "sql_query": fixed_sql,
        "retry_count": retry_count,
        "attempts": attempts
    }


# ── node 5: generate_answer ────────────────────────────────────────────
def generate_answer(state: AgentState) -> dict:
    print("[node] generate_answer")

    system_prompt = """You are a helpful data analyst.
You will be given a question and the raw results of a SQL query.
Write a clear, concise natural language answer based on the results.
Be specific — include actual numbers, names, and values from the results.
Do not mention SQL or databases in your answer.
"""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"Question: {state['question']}\n\nSQL Results:\n{state['sql_result']}\n\nWrite a natural language answer:"),
    ]

    response = llm.invoke(messages)
    answer = response.content.strip()

    print(f"[answer] {answer}")
    return {"final_answer": answer}


# ── node 6: graceful_fail ──────────────────────────────────────────────
def graceful_fail(state: AgentState) -> dict:
    print("[node] graceful_fail")
    answer = (
        f"I was unable to answer your question after {state.get('retry_count', 3)} attempts.\n\n"
        f"Last error: {state.get('error_message', 'Unknown error')}\n\n"
        f"Try rephrasing your question or check that the data exists."
    )
    return {"final_answer": answer}