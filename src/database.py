from pathlib import Path
import sqlite3
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "clean" / "transactions_clean.csv"
DB_FILE = BASE_DIR / "data" / "smartbudget.db"


def get_connection():
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():
    """Create SQLite storage and import the cleaned CSV only if the table is empty."""
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                transaction_id INTEGER PRIMARY KEY,
                date TEXT NOT NULL,
                type TEXT NOT NULL CHECK(type IN ('Depense', 'Revenu')),
                category TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                amount REAL NOT NULL CHECK(amount > 0),
                payment_method TEXT NOT NULL DEFAULT '',
                user_id INTEGER NOT NULL
            )
        """)

        count = conn.execute(
            "SELECT COUNT(*) FROM transactions"
        ).fetchone()[0]

        if count == 0:
            if not DATA_FILE.exists():
                raise FileNotFoundError(
                    f"Fichier CSV introuvable : {DATA_FILE}"
                )

            df = pd.read_csv(DATA_FILE)

            required = [
                "transaction_id", "date", "type", "category",
                "description", "amount", "payment_method", "user_id"
            ]
            missing = [column for column in required if column not in df.columns]
            if missing:
                raise ValueError(
                    "Colonnes absentes du CSV : " + ", ".join(missing)
                )

            df["transaction_id"] = pd.to_numeric(
                df["transaction_id"], errors="coerce"
            )
            df["date"] = pd.to_datetime(
                df["date"], errors="coerce"
            ).dt.strftime("%Y-%m-%d")
            df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
            df["user_id"] = pd.to_numeric(df["user_id"], errors="coerce")
            df["type"] = df["type"].astype(str).str.strip().str.capitalize()
            df["category"] = df["category"].astype(str).str.strip()
            df["description"] = df["description"].fillna("").astype(str)
            df["payment_method"] = (
                df["payment_method"].fillna("").astype(str)
            )

            df = df.dropna(
                subset=["transaction_id", "date", "amount", "user_id"]
            )
            df = df[
                df["type"].isin(["Depense", "Revenu"])
                & (df["amount"] > 0)
                & (df["category"] != "")
            ].drop_duplicates(subset=["transaction_id"])

            records = [
                (
                    int(row.transaction_id),
                    row.date,
                    row.type,
                    row.category,
                    row.description,
                    float(row.amount),
                    row.payment_method,
                    int(row.user_id),
                )
                for row in df.itertuples(index=False)
            ]

            conn.executemany("""
                INSERT OR IGNORE INTO transactions (
                    transaction_id, date, type, category, description,
                    amount, payment_method, user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, records)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_transactions_date
            ON transactions(date)
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_transactions_category
            ON transactions(category)
        """)


def get_transactions():
    with get_connection() as conn:
        return pd.read_sql_query("""
            SELECT transaction_id, date, type, category, description,
                   amount, payment_method, user_id
            FROM transactions
            ORDER BY date DESC, transaction_id DESC
        """, conn)


def add_transaction(date, type_, category, description,
                    amount, payment_method, user_id):
    with get_connection() as conn:
        next_id = conn.execute(
            "SELECT COALESCE(MAX(transaction_id), 0) + 1 FROM transactions"
        ).fetchone()[0]

        conn.execute("""
            INSERT INTO transactions (
                transaction_id, date, type, category, description,
                amount, payment_method, user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            int(next_id), str(date), type_, category, description,
            float(amount), payment_method, int(user_id)
        ))
    return int(next_id)


def update_transaction(transaction_id, date, type_, category,
                        description, amount, payment_method, user_id):
    with get_connection() as conn:
        cursor = conn.execute("""
            UPDATE transactions
            SET date = ?, type = ?, category = ?, description = ?,
                amount = ?, payment_method = ?, user_id = ?
            WHERE transaction_id = ?
        """, (
            str(date), type_, category, description, float(amount),
            payment_method, int(user_id), int(transaction_id)
        ))
        return cursor.rowcount


def delete_transaction(transaction_id):
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM transactions WHERE transaction_id = ?",
            (int(transaction_id),)
        )
        return cursor.rowcount
