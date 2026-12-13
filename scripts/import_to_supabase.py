from pathlib import Path
import pandas as pd
import tomllib
from supabase import create_client

BASE_DIR = Path(__file__).resolve().parent.parent

CSV_FILE = BASE_DIR / "data" / "clean" / "transactions_clean.csv"
SECRETS_FILE = BASE_DIR / ".streamlit" / "secrets.toml"

TABLE_NAME = "transactions"
BATCH_SIZE = 500


def main():
    # Lire les identifiants Supabase
    with open(SECRETS_FILE, "rb") as file:
        secrets = tomllib.load(file)

    client = create_client(
        secrets["SUPABASE_URL"],
        secrets["SUPABASE_KEY"]
    )

    # Vérifier que la table est vide
    existing = (
        client.table(TABLE_NAME)
        .select("transaction_id")
        .limit(1)
        .execute()
    )

    if existing.data:
        print("ERREUR : La table n'est pas vide.")
        print("Importation annulée pour éviter les doublons.")
        return

    # Lire le CSV
    df = pd.read_csv(CSV_FILE)

    required = [
        "transaction_id", "date", "type", "category",
        "description", "amount", "payment_method", "user_id"
    ]

    if list(df.columns) != required:
        raise ValueError("Les colonnes du CSV ne correspondent pas.")

    df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
    df["description"] = df["description"].fillna("")
    df["payment_method"] = df["payment_method"].fillna("")

    records = df.to_dict(orient="records")

    total = len(records)
    print(f"Nombre de transactions à importer : {total}")

    # Importer par lots
    for start in range(0, total, BATCH_SIZE):
        batch = records[start:start + BATCH_SIZE]

        client.table(TABLE_NAME).insert(batch).execute()

        print(f"Importées : {min(start + BATCH_SIZE, total)} / {total}")

    print("Importation terminée avec succès !")


if __name__ == "__main__":
    main()