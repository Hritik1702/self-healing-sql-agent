"""
agent/state.py
--------------
Defines the shared state that flows through every node
in the LangGraph agent. Every node reads from and writes
to this single TypedDict.
"""

from typing import TypedDict, Optional


class AgentState(TypedDict):
    # the original natural language question from the user
    question: str

    # full database schema string (set by fetch_schema node)
    schema: str

    # the SQL query the LLM generated
    sql_query: str

    # raw result string from executing the SQL
    sql_result: str

    # error message if SQL execution failed
    error_message: str

    # how many times we have retried after a failure
    retry_count: int

    # the final natural language answer shown to the user
    final_answer: str

    # list of all attempts for display in the UI
    attempts: list