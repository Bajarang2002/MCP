
from fastmcp import FastMCP
import os
import json
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# PostgreSQL configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": os.getenv("DB_PORT", "5432"),
    "database": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD")
}

CATEGORIES_PATH = os.path.join(
    os.path.dirname(__file__),
    "categories.json"
)

# Initialize MCP server
mcp = FastMCP("ExpenseTracker")


# PostgreSQL connection
def get_db_connection():
    return psycopg2.connect(**DB_CONFIG)


# Initialize database table
def init_db():
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS expenses (
                    id BIGSERIAL PRIMARY KEY,
                    date DATE NOT NULL,
                    amount NUMERIC(12, 2) NOT NULL,
                    category VARCHAR(100) NOT NULL,
                    subcategory VARCHAR(100) DEFAULT '',
                    note TEXT DEFAULT ''
                )
            """)

    print("PostgreSQL database initialized successfully!")


# Initialize database when server starts
init_db()


# 1. Add Expense
@mcp.tool()
def add_expense(
    date: str,
    amount: float,
    category: str,
    subcategory: str = "",
    note: str = ""
):
    """Add a new expense entry to PostgreSQL."""

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO expenses
                (date, amount, category, subcategory, note)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (date, amount, category, subcategory, note)
            )

            expense_id = cur.fetchone()[0]

    return {
        "status": "success",
        "message": "Expense added successfully",
        "id": expense_id
    }


# 2. List Expenses
@mcp.tool()
def list_expenses(start_date: str, end_date: str):
    """List expenses within an inclusive date range."""

    with get_db_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT
                    id,
                    date,
                    amount,
                    category,
                    subcategory,
                    note
                FROM expenses
                WHERE date BETWEEN %s AND %s
                ORDER BY id ASC
                """,
                (start_date, end_date)
            )

            rows = cur.fetchall()

    # Convert PostgreSQL values into JSON-friendly values
    result = []

    for row in rows:
        expense = dict(row)
        expense["date"] = expense["date"].isoformat()
        expense["amount"] = float(expense["amount"])
        result.append(expense)

    return result


# 3. Summarize Expenses
@mcp.tool()
def summarize(
    start_date: str,
    end_date: str,
    category: str = None
):
    """Summarize expenses by category within an inclusive date range."""

    with get_db_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:

            query = """
                SELECT
                    category,
                    SUM(amount) AS total_amount
                FROM expenses
                WHERE date BETWEEN %s AND %s
            """

            params = [start_date, end_date]

            if category:
                query += " AND category = %s"
                params.append(category)

            query += """
                GROUP BY category
                ORDER BY category ASC
            """

            cur.execute(query, params)
            rows = cur.fetchall()

    return [
        {
            "category": row["category"],
            "total_amount": float(row["total_amount"])
        }
        for row in rows
    ]


# 4. Delete Expense
@mcp.tool()
def delete_expense(expense_id: int):
    """Delete an expense using its ID."""

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                DELETE FROM expenses
                WHERE id = %s
                RETURNING id
                """,
                (expense_id,)
            )

            deleted = cur.fetchone()

    if deleted is None:
        return {
            "status": "error",
            "message": f"Expense with ID {expense_id} not found"
        }

    return {
        "status": "success",
        "message": "Expense deleted successfully",
        "deleted_id": deleted[0]
    }

# 5. Update Expense
@mcp.tool()
def update_expense(
    expense_id: int,
    date: str = None,
    amount: float = None,
    category: str = None,
    subcategory: str = None,
    note: str = None
):
    """Update an existing expense using its ID."""

    with get_db_connection() as conn:
        with conn.cursor() as cur:

            cur.execute(
                """
                SELECT id FROM expenses
                WHERE id = %s
                """,
                (expense_id,)
            )

            expense = cur.fetchone()

            if expense is None:
                return {
                    "status": "error",
                    "message": "Expense not found"
                }

            cur.execute(
                """
                UPDATE expenses
                SET
                    date = COALESCE(%s, date),
                    amount = COALESCE(%s, amount),
                    category = COALESCE(%s, category),
                    subcategory = COALESCE(%s, subcategory),
                    note = COALESCE(%s, note)
                WHERE id = %s
                """,
                (date, amount, category, subcategory, note, expense_id)
            )

    return {
        "status": "success",
        "message": "Expense updated successfully",
        "expense_id": expense_id
        
    }
    
# 4. Expense Categories Resource
@mcp.resource(
    "expense://categories",
    mime_type="application/json"
)
def categories():
    """Read expense categories from categories.json."""

    with open(CATEGORIES_PATH, "r", encoding="utf-8") as file:
        return file.read()


# Run MCP server
if __name__ == "__main__":
    print("Starting Expense Tracker MCP Server...")
    mcp.run()
