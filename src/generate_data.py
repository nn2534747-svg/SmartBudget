
import pandas as pd
import numpy as np
from pathlib import Path

# Reproductibilité des données
np.random.seed(42)

# Nombre de transactions
N = 100_000

# Catégories des transactions
categories = [
    "Alimentation",
    "Transport",
    "Shopping",
    "Loyer",
    "Factures",
    "Sante",
    "Loisirs",
    "Education"
]

# Génération des données
data = {
    "transaction_id": range(1, N + 1),
    "date": pd.to_datetime(
        np.random.choice(
            pd.date_range("2025-01-01", "2026-12-31"),
            N
        )
    ),
    "type": np.random.choice(
        ["Depense", "Revenu"],
        N,
        p=[0.85, 0.15]
    ),
    "category": np.random.choice(categories, N),
    "description": [
        f"Transaction {i}" for i in range(1, N + 1)
    ],
    "amount": np.round(
        np.random.uniform(10, 3000, N), 2
    ),
    "payment_method": np.random.choice(
        ["Especes", "Carte bancaire", "Virement"],
        N
    ),
    "user_id": np.random.randint(1, 501, N)
}

# Création du DataFrame
df = pd.DataFrame(data)

# Création du dossier de sortie
output_dir = Path(__file__).resolve().parent.parent / "data" / "raw"
output_dir.mkdir(parents=True, exist_ok=True)

# Export CSV
output_file = output_dir / "transactions.csv"
df.to_csv(output_file, index=False)

print("Generation terminee avec succes !")
print("Nombre de transactions :", len(df))
print("Fichier genere :", output_file)
print("\nApercu des donnees :")
print(df.head())
