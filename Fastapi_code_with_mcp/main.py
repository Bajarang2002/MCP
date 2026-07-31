from fastapi import FastAPI
import sqlite3
import os
import json
from pydantic import BaseModel

app = FastAPI(title="Expense Tracker API")

DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")
CATEGORIES_PATH = os.path.join(os.path.dirname(__file__), "categories.json")

class ExpenseCreate(BaseModel):
    date: str
    amount: float
    category: str
    subcategory: str = ""
    note: str = ""

def get_connection():
    return sqlite3.connect(DB_PATH)


def init_db():
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS expenses(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            subcategory TEXT DEFAULT '',
            note TEXT DEFAULT ''
        )
    """)
    conn.commit()
    conn.close()


init_db()


# -----------------------------
# Add Expense
# -----------------------------
@app.post("/expense")
def add_expense(expense: ExpenseCreate):
    conn = get_connection()
    cur = conn.execute(
        """
        INSERT INTO expenses
        (date, amount, category, subcategory, note)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            expense.date,
            expense.amount,
            expense.category,
            expense.subcategory,
            expense.note,
        ),
    )

    conn.commit()
    expense_id = cur.lastrowid
    conn.close()

    return {
        "status": "success",
        "id": expense_id
    }


# -----------------------------
# List Expenses
# -----------------------------
@app.get("/expenses")
def list_expenses(start_date: str, end_date: str):

    conn = get_connection()

    cur = conn.execute(
        """
        SELECT id,date,amount,category,subcategory,note
        FROM expenses
        WHERE date BETWEEN ? AND ?
        ORDER BY id
        """,
        (start_date, end_date),
    )

    columns = [c[0] for c in cur.description]

    data = [dict(zip(columns, row)) for row in cur.fetchall()]

    conn.close()

    return data


# -----------------------------
# Summary
# -----------------------------
@app.get("/summary")
def summary(start_date: str, end_date: str, category: str = None):

    conn = get_connection()

    query = """
    SELECT category,
           SUM(amount) as total
    FROM expenses
    WHERE date BETWEEN ? AND ?
    """

    params = [start_date, end_date]

    if category:
        query += " AND category=?"
        params.append(category)

    query += " GROUP BY category"

    cur = conn.execute(query, params)

    columns = [c[0] for c in cur.description]

    result = [dict(zip(columns, row)) for row in cur.fetchall()]

    conn.close()

    return result


# -----------------------------
# Categories
# -----------------------------
@app.get("/categories")
def categories():

    with open(CATEGORIES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)