from langchain_core.tools import tool
from db.schema import get_connection


@tool
def get_schema() -> str:
    """
    Returns the full database schema including all tables,
    columns, data types, and foreign key relationships.
    Always call this tool first before generating any SQL query.
    """
    conn = get_connection()
    cursor = conn.cursor()

    tables = cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ).fetchall()

    if not tables:
        return "No tables found in the database."

    schema_parts = []

    for (table_name,) in tables:
        columns = cursor.execute(
            f"PRAGMA table_info({table_name})"
        ).fetchall()

        foreign_keys = cursor.execute(
            f"PRAGMA foreign_key_list({table_name})"
        ).fetchall()

        fk_map = {}
        for fk in foreign_keys:
            fk_map[fk[3]] = f"FK -> {fk[2]}.{fk[4]}"

        col_lines = []
        for col in columns:
            col_name = col[1]
            col_type = col[2]
            is_pk    = " PRIMARY KEY" if col[5] else ""
            not_null = " NOT NULL"    if col[3] else ""
            fk_note  = f"  -- {fk_map[col_name]}" if col_name in fk_map else ""
            col_lines.append(f"    {col_name} {col_type}{is_pk}{not_null}{fk_note}")

        row_count = cursor.execute(
            f"SELECT COUNT(*) FROM {table_name}"
        ).fetchone()[0]

        table_block = (
            f"TABLE: {table_name} ({row_count} rows)\n"
            + "\n".join(col_lines)
        )
        schema_parts.append(table_block)

    conn.close()
    return "\n\n".join(schema_parts)