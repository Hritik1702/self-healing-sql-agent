import sqlite3
from langchain_core.tools import tool
from db.schema import get_connection

BLOCKED_KEYWORDS = [
    "DROP", "DELETE", "UPDATE", "ALTER",
    "INSERT", "TRUNCATE", "REPLACE", "CREATE"
]


def is_safe_query(sql: str) -> tuple:
    sql_upper = sql.upper().strip()
    if not sql_upper.startswith("SELECT"):
        return False, "Only SELECT queries are allowed."
    for keyword in BLOCKED_KEYWORDS:
        if keyword in sql_upper:
            return False, f"Blocked keyword detected: {keyword}."
    return True, ""


@tool
def execute_sql(sql: str) -> str:
    """
    Executes a SQL SELECT query against the e-commerce database.
    Returns results as a formatted string.
    If the query fails, returns a detailed error message so you
    can understand what went wrong and write a corrected query.
    Only SELECT statements are permitted.
    """
    safe, reason = is_safe_query(sql)
    if not safe:
        return f"SAFETY_ERROR: {reason}"

    # ── auto-fix common SQLite mistakes ─────────────────────────
    import re
    sql = re.sub(r'DATEDIFF\(([^,]+),\s*([^)]+)\)',
                 r'(JULIANDAY(\1) - JULIANDAY(\2))', sql, flags=re.IGNORECASE)
    sql = re.sub(r'JULIANDIFF\(([^,]+),\s*([^)]+)\)',
                 r'(JULIANDAY(\1) - JULIANDAY(\2))', sql, flags=re.IGNORECASE)
    sql = re.sub(r'DATEADD\([^)]+\)', '', sql, flags=re.IGNORECASE)

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(sql)
        rows = cursor.fetchall()

        if not rows:
            return "Query executed successfully but returned no results."

        columns = [description[0] for description in cursor.description]
        result_lines = [", ".join(columns)]
        result_lines.append("-" * 60)

        for row in rows:
            values = []
            for val in row:
                if val is None:
                    values.append("NULL")
                elif isinstance(val, float):
                    values.append(f"{val:.2f}")
                else:
                    values.append(str(val))
            result_lines.append(", ".join(values))

        result_lines.append(f"\n({len(rows)} row(s) returned)")
        return "\n".join(result_lines)

    except sqlite3.OperationalError as e:
        return (
            f"SQL_ERROR: OperationalError\n"
            f"Query: {sql}\n"
            f"Error: {str(e)}\n"
            f"Hint: Check table names, column names, and JOIN conditions."
        )

    except sqlite3.Error as e:
        return (
            f"SQL_ERROR: {type(e).__name__}\n"
            f"Query: {sql}\n"
            f"Error: {str(e)}"
        )

    finally:
        if conn:
            conn.close()