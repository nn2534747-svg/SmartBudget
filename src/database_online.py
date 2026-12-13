
import pandas as pd
import streamlit as st
from supabase import create_client


TABLE_NAME = "transactions"

COLUMNS = [
    "transaction_id",
    "date",
    "type",
    "category",
    "description",
    "amount",
    "payment_method",
    "user_id",
]


@st.cache_resource
def get_supabase_client():
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)


def initialize_database():
    """Verify that the Supabase connection is available."""
    try:
        client = get_supabase_client()
        client.table(TABLE_NAME).select(
            "transaction_id"
        ).limit(1).execute()
    except Exception as e:
        raise RuntimeError(
            f"Erreur de connexion à Supabase : {e}"
        ) from e


def get_transactions():
    client = get_supabase_client()

    all_rows = []
    page_size = 1000
    start = 0

    while True:
        response = (
            client.table(TABLE_NAME)
            .select("*")
            .order("date", desc=True)
            .order("transaction_id", desc=True)
            .range(start, start + page_size - 1)
            .execute()
        )

        rows = response.data or []
        all_rows.extend(rows)

        if len(rows) < page_size:
            break

        start += page_size

    df = pd.DataFrame(all_rows, columns=COLUMNS)

    if not df.empty:
        df["date"] = pd.to_datetime(df["date"])
        df["amount"] = pd.to_numeric(df["amount"])
        df["user_id"] = pd.to_numeric(df["user_id"])

    return df


def add_transaction(
    date, type_, category, description,
    amount, payment_method, user_id
):
    client = get_supabase_client()

    response = (
        client.table(TABLE_NAME)
        .select("transaction_id")
        .order("transaction_id", desc=True)
        .limit(1)
        .execute()
    )

    next_id = (
        int(response.data[0]["transaction_id"]) + 1
        if response.data else 1
    )

    record = {
        "transaction_id": next_id,
        "date": str(date),
        "type": type_,
        "category": category,
        "description": description or "",
        "amount": float(amount),
        "payment_method": payment_method or "",
        "user_id": int(user_id),
    }

    client.table(TABLE_NAME).insert(record).execute()

    return next_id


def update_transaction(
    transaction_id, date, type_, category,
    description, amount, payment_method, user_id
):
    client = get_supabase_client()

    record = {
        "date": str(date),
        "type": type_,
        "category": category,
        "description": description or "",
        "amount": float(amount),
        "payment_method": payment_method or "",
        "user_id": int(user_id),
    }

    response = (
        client.table(TABLE_NAME)
        .update(record)
        .eq("transaction_id", int(transaction_id))
        .select("transaction_id")
        .execute()
    )

    return len(response.data)


def delete_transaction(transaction_id):
    client = get_supabase_client()

    response = (
        client.table(TABLE_NAME)
        .delete()
        .eq("transaction_id", int(transaction_id))
        .select("transaction_id")
        .execute()
    )

    return len(response.data)
