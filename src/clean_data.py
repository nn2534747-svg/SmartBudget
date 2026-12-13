
import pandas as pd
from pathlib import Path

# Chemins des fichiers
project_dir = Path(__file__).resolve().parent.parent

input_file = project_dir / "data" / "raw" / "transactions.csv"
output_dir = project_dir / "data" / "clean"
output_file = output_dir / "transactions_clean.csv"

# Lecture des données brutes
print("Lecture des données...")
df = pd.read_csv(input_file)

print("Nombre de lignes avant nettoyage :", len(df))

# 1. Suppression des doublons
df = df.drop_duplicates(subset=["transaction_id"])

# 2. Conversion des types de données
df["date"] = pd.to_datetime(df["date"], errors="coerce")
df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
df["user_id"] = pd.to_numeric(df["user_id"], errors="coerce")

# 3. Suppression des valeurs essentielles manquantes
df = df.dropna(subset=[
    "transaction_id",
    "date",
    "type",
    "amount",
    "user_id"
])

# 4. Suppression des montants invalides
df = df[df["amount"] > 0]

# 5. Nettoyage des colonnes textuelles
text_columns = [
    "type",
    "category",
    "description",
    "payment_method"
]

for column in text_columns:
    df[column] = df[column].fillna("Non specifie")
    df[column] = df[column].astype(str).str.strip()

# 6. Standardisation du type de transaction
df["type"] = df["type"].str.capitalize()

# 7. Tri par date
df = df.sort_values(by="date")

# 8. Création du dossier de sortie
output_dir.mkdir(parents=True, exist_ok=True)

# 9. Enregistrement des données nettoyées
df.to_csv(output_file, index=False)

# Résultat
print("\nNettoyage termine avec succes !")
print("Nombre de lignes apres nettoyage :", len(df))
print("Nombre de doublons restants :", df["transaction_id"].duplicated().sum())
print("Valeurs manquantes restantes :", df.isnull().sum().sum())
print("Fichier sauvegarde :", output_file)

print("\nApercu des donnees nettoyees :")
print(df.head())
