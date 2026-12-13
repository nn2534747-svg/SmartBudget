import pandas as pd
from pathlib import Path

print("SmartBudget - Test Python")

# تحديد المسار الرئيسي للمشروع
BASE_DIR = Path(__file__).resolve().parent.parent

# تحديد مسارات ملفات Hive
CATEGORY_FILE = BASE_DIR / "data" / "analytics" / "expenses_by_category.csv"
MONTH_FILE = BASE_DIR / "data" / "analytics" / "expenses_by_month.csv"


def prepare_category_data():
    """Lire et préparer les dépenses par catégorie."""

    df = pd.read_csv(
        CATEGORY_FILE,
        header=None,
        names=["category", "total_depenses"]
    )

    df["total_depenses"] = pd.to_numeric(
        df["total_depenses"], errors="coerce"
    )

    df["total_depenses"] = df["total_depenses"].round(2)

    df = df.dropna()

    return df


def prepare_month_data():
    """Lire et préparer les dépenses par mois."""

    df = pd.read_csv(
        MONTH_FILE,
        header=None,
        names=["mois", "total_depenses"]
    )

    df["total_depenses"] = pd.to_numeric(
        df["total_depenses"], errors="coerce"
    )

    df["total_depenses"] = df["total_depenses"].round(2)

    df = df.dropna()

    return df


if __name__ == "__main__":

    categories = prepare_category_data()
    months = prepare_month_data()

    print("\n===== DEPENSES PAR CATEGORIE =====")
    print(categories.to_string(index=False))

    print("\n===== DEPENSES PAR MOIS =====")
    print(months.head().to_string(index=False))

    print("\nNombre de catégories :", len(categories))
    print("Nombre de mois :", len(months))

    print("\nPreparation terminee avec succes !")