"""
agent/graph.py
--------------
Wires all nodes together into a LangGraph state machine.
This is the self-healing loop:

  fetch_schema
      ↓
  generate_sql
      ↓
  run_sql ──── success ──→ generate_answer → END
      |
      └─── error + retries < 3 ──→ reflect_and_fix → run_sql
      |
      └─── error + retries >= 3 ──→ graceful_fail → END
"""

from langgraph.graph import StateGraph, END
from agent.state import AgentState
from agent.nodes import (
    fetch_schema,
    generate_sql,
    run_sql,
    reflect_and_fix,
    generate_answer,
    graceful_fail,
)

MAX_RETRIES = 3


def should_retry(state: AgentState) -> str:
    """
    Conditional edge after run_sql.
    Decides whether to answer, retry, or give up.
    """
    if not state.get("error_message"):
        # SQL succeeded
        return "success"

    if state.get("retry_count", 0) >= MAX_RETRIES:
        # too many failures
        return "give_up"

    # still have retries left
    return "retry"


def build_graph() -> StateGraph:
    """Builds and compiles the LangGraph agent."""

    graph = StateGraph(AgentState)

    # ── register all nodes ─────────────────────────────────────
    graph.add_node("fetch_schema",    fetch_schema)
    graph.add_node("generate_sql",    generate_sql)
    graph.add_node("run_sql",         run_sql)
    graph.add_node("reflect_and_fix", reflect_and_fix)
    graph.add_node("generate_answer", generate_answer)
    graph.add_node("graceful_fail",   graceful_fail)

    # ── entry point ────────────────────────────────────────────
    graph.set_entry_point("fetch_schema")

    # ── linear edges ───────────────────────────────────────────
    graph.add_edge("fetch_schema",    "generate_sql")
    graph.add_edge("generate_sql",    "run_sql")
    graph.add_edge("reflect_and_fix", "run_sql")
    graph.add_edge("generate_answer", END)
    graph.add_edge("graceful_fail",   END)

    # ── conditional edge (the self-healing decision) ───────────
    graph.add_conditional_edges(
        "run_sql",
        should_retry,
        {
            "success":  "generate_answer",
            "retry":    "reflect_and_fix",
            "give_up":  "graceful_fail",
        }
    )

    return graph.compile()


# compile once at import time
agent = build_graph()


def run_agent(question: str) -> dict:
    """
    Public function to run the agent on a question.
    Returns the full final state.
    """
    initial_state = {
        "question":     question,
        "schema":       "",
        "sql_query":    "",
        "sql_result":   "",
        "error_message": "",
        "retry_count":  0,
        "final_answer": "",
        "attempts":     [],
    }

    final_state = agent.invoke(initial_state)
    return final_state