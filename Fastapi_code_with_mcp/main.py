
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from datetime import date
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

# Categories file path
CATEGORIES_PATH = os.path.join(
    os.path.dirname(__file__),
    "categories.json"
)

# Initialize FastAPI
app = FastAPI(
    title="Expense Tracker API",
    description="API to manage personal expenses using PostgreSQL",
    version="1.0.0"
)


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


# Initialize database when FastAPI starts
@app.on_event("startup")
def startup_event():
    init_db()


# Request model for adding expense
class ExpenseCreate(BaseModel):
    date: date
    amount: float
    category: str
    subcategory: str = ""
    note: str = ""


# Request model for updating expense
class ExpenseUpdate(BaseModel):
    date: Optional[date] = None
    amount: Optional[float] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    note: Optional[str] = None


# 1. Add Expense
@app.post("/expenses")
def add_expense(expense: ExpenseCreate):

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO expenses
                (date, amount, category, subcategory, note)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    expense.date,
                    expense.amount,
                    expense.category,
                    expense.subcategory,
                    expense.note
                )
            )

            expense_id = cur.fetchone()[0]

    return {
        "status": "success",
        "message": "Expense added successfully",
        "id": expense_id
    }


# 2. List Expenses
@app.get("/expenses")
def list_expenses(
    start_date: date = Query(...),
    end_date: date = Query(...)
):

    if start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="Start date cannot be after end date"
        )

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

    result = []

    for row in rows:
        expense = dict(row)
        expense["date"] = expense["date"].isoformat()
        expense["amount"] = float(expense["amount"])
        result.append(expense)

    return result


# 3. Summarize Expenses
@app.get("/expenses/summary")
def summarize_expenses(
    start_date: date = Query(...),
    end_date: date = Query(...),
    category: Optional[str] = None
):

    if start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="Start date cannot be after end date"
        )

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
@app.delete("/expenses/{expense_id}")
def delete_expense(expense_id: int):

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
        raise HTTPException(
            status_code=404,
            detail="Expense not found"
        )

    return {
        "status": "success",
        "message": "Expense deleted successfully",
        "deleted_id": deleted[0]
    }


# 5. Update Expense
@app.put("/expenses/{expense_id}")
def update_expense(
    expense_id: int,
    expense: ExpenseUpdate
):

    # Get only the fields provided by the user
    update_data = expense.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="Please provide at least one field to update"
        )

    # Check if expense exists
    with get_db_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:

            cur.execute(
                """
                SELECT id FROM expenses
                WHERE id = %s
                """,
                (expense_id,)
            )

            existing = cur.fetchone()

            if existing is None:
                raise HTTPException(
                    status_code=404,
                    detail="Expense not found"
                )

            # Update only provided fields
            fields = []
            values = []

            for key, value in update_data.items():
                fields.append(f"{key} = %s")
                values.append(value)

            values.append(expense_id)

            query = f"""
                UPDATE expenses
                SET {', '.join(fields)}
                WHERE id = %s
            """

            cur.execute(query, values)

    return {
        "status": "success",
        "message": "Expense updated successfully",
        "expense_id": expense_id
    }


# 6. Expense Categories
@app.get("/categories")
def get_categories():

    try:
        with open(CATEGORIES_PATH, "r", encoding="utf-8") as file:
            categories = json.load(file)

        return categories

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="categories.json file not found"
        )


# Root endpoint
@app.get("/")
def home():
    return {
        "message": "Welcome to Expense Tracker API",
        "docs": "/docs"
    }
