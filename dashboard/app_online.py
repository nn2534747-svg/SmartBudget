from pathlib import Path
import sys
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# =========================================================
# CONFIGURATION
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.database_online import (
    initialize_database,
    get_transactions,
    add_transaction,
    update_transaction,
    delete_transaction,
)

DARK = "#211638"
PURPLE = "#8963C7"
PINK = "#C45A91"
PALE_PINK = "#FCEAF3"
WHITE = "#FFFFFF"
GRAY = "#81758F"

CATEGORIES = [
    "Alimentation", "Transport", "Shopping", "Loyer",
    "Factures", "Sante", "Loisirs", "Education"
]
PAYMENT_METHODS = ["Espèces", "Carte bancaire", "Virement"]

st.set_page_config(
    page_title="SmartBudget",
    page_icon="💜",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =========================================================
# STYLE
# =========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp { background: #FBF9FD; }

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #211638 0%, #392454 100%);
}
[data-testid="stSidebar"] * { color: white; }

[data-testid="stSidebar"] div[data-testid="stMetric"] {
    background: rgba(255,255,255,0.10) !important;
    border: 1px solid rgba(255,255,255,0.20) !important;
    border-radius: 14px;
    padding: 13px;
    min-height: 85px;
    box-shadow: none;
}
[data-testid="stSidebar"] div[data-testid="stMetric"] label,
[data-testid="stSidebar"] div[data-testid="stMetric"] label *,
[data-testid="stSidebar"] div[data-testid="stMetric"] [data-testid="stMetricValue"],
[data-testid="stSidebar"] div[data-testid="stMetric"] [data-testid="stMetricValue"] * {
    color: white !important;
}

.main-title {
    color: #211638; font-size: 35px; font-weight: 800; margin-bottom: 0;
}
.subtitle { color: #81758F; font-size: 14px; margin: 4px 0 22px 0; }
.section-title {
    color: #211638; font-size: 21px; font-weight: 750;
    margin-top: 20px; margin-bottom: 14px;
}
div[data-testid="stMetric"] {
    background: white; border: 1px solid #F0E8F5;
    border-radius: 15px; padding: 17px;
    box-shadow: 0 4px 15px rgba(40,20,60,0.04);
}
div[data-testid="stMetricLabel"] { color: #81758F; font-weight: 600; }
div[data-testid="stMetricValue"] {
    color: #211638; font-weight: 800;
    font-size: clamp(17px, 1.6vw, 25px);
    overflow-wrap: anywhere;
}
.hero {
    background: linear-gradient(120deg, #211638, #68438F);
    border-radius: 18px; padding: 25px; color: white; margin-bottom: 22px;
}
.hero h2 { color: white; margin: 0 0 7px 0; font-size: 25px; }
.hero p { color: #E9DFF3; margin: 0; }
.info-card {
    background: white; border: 1px solid #F0E8F5;
    border-left: 5px solid #C45A91; border-radius: 12px;
    padding: 16px; margin-bottom: 11px; color: #392454;
}
.stButton button, .stDownloadButton button {
    border-radius: 10px; font-weight: 600;
}
footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# =========================================================
# DATABASE AND DATA
# =========================================================

try:
    initialize_database()
    df = get_transactions()
except Exception as exc:
    st.error(f"Erreur lors du chargement de la base de données : {exc}")
    st.stop()

if df.empty:
    st.warning("La base de données ne contient aucune transaction.")
    st.stop()

df["date"] = pd.to_datetime(df["date"], errors="coerce")
df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
df["user_id"] = pd.to_numeric(df["user_id"], errors="coerce")
df = df.dropna(subset=["date", "amount", "type", "category"]).copy()
df["mois"] = df["date"].dt.to_period("M").astype(str)

expenses = df[df["type"] == "Depense"].copy()
income = df[df["type"] == "Revenu"].copy()

total_expenses = float(expenses["amount"].sum())
total_income = float(income["amount"].sum())
balance = total_income - total_expenses
transaction_count = len(df)
users_count = int(df["user_id"].nunique())
category_count = int(df["category"].nunique())

# Résultats analytiques exportés depuis Apache Hive.
# Les fichiers Hive sont des agrégations sans ligne d'en-tête :
# catégorie,montant et mois,montant.
CATEGORY_ANALYTICS_FILE = BASE_DIR / "data" / "analytics" / "expenses_by_category.csv"
MONTH_ANALYTICS_FILE = BASE_DIR / "data" / "analytics" / "expenses_by_month.csv"

def load_hive_analytics():
    """Charge les agrégations Hive. Retourne None si un fichier est absent/invalide."""
    try:
        if not CATEGORY_ANALYTICS_FILE.exists() or not MONTH_ANALYTICS_FILE.exists():
            return None, None

        hive_categories = pd.read_csv(
            CATEGORY_ANALYTICS_FILE,
            header=None,
            names=["category", "amount"],
            encoding="utf-8"
        )
        hive_months = pd.read_csv(
            MONTH_ANALYTICS_FILE,
            header=None,
            names=["mois", "amount"],
            encoding="utf-8"
        )

        hive_categories["category"] = hive_categories["category"].astype(str).str.strip()
        hive_categories["amount"] = pd.to_numeric(hive_categories["amount"], errors="coerce")
        hive_months["mois"] = hive_months["mois"].astype(str).str.strip()
        hive_months["amount"] = pd.to_numeric(hive_months["amount"], errors="coerce")

        hive_categories = hive_categories.dropna(subset=["category", "amount"])
        hive_months = hive_months.dropna(subset=["mois", "amount"])

        if hive_categories.empty or hive_months.empty:
            return None, None

        hive_categories = hive_categories.sort_values("amount", ascending=False).reset_index(drop=True)
        hive_months = hive_months.sort_values("mois").reset_index(drop=True)
        return hive_categories, hive_months
    except Exception:
        return None, None

hive_category_data, hive_month_data = load_hive_analytics()
hive_analytics_available = hive_category_data is not None and hive_month_data is not None

# Les visualisations principales utilisent Hive quand les exports sont disponibles.
# Le calcul de référence issu de Supabase reste disponible en solution de secours.
sqlite_category_data = (
    expenses.groupby("category", as_index=False)["amount"]
    .sum().sort_values("amount", ascending=False)
)
sqlite_monthly_expenses = (
    expenses.groupby("mois", as_index=False)["amount"]
    .sum().sort_values("mois")
)
category_data = hive_category_data.copy() if hive_analytics_available else sqlite_category_data.copy()
monthly_expenses = hive_month_data.copy() if hive_analytics_available else sqlite_monthly_expenses.copy()
monthly_income = (
    income.groupby("mois", as_index=False)["amount"]
    .sum().sort_values("mois")
)

# =========================================================
# HELPERS
# =========================================================

def money(value):
    return f"{float(value):,.2f} DH".replace(",", " ")

def money_millions(value):
    return f"{float(value) / 1_000_000:.2f} M DH"

def number(value):
    return f"{int(value):,}".replace(",", " ")

def chart_style(fig, height=380):
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=12, r=12, t=55, b=12),
        font=dict(family="Inter", color=DARK),
        paper_bgcolor=WHITE,
        plot_bgcolor=WHITE,
    )
    return fig

def refresh_data():
    st.rerun()

# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:
    st.markdown("# 💜 SmartBudget")
    st.caption("GESTION INTELLIGENTE DES DÉPENSES")
    st.markdown("---")

    page = st.radio(
        "NAVIGATION",
        [
            "Vue générale",
            "Analyse des dépenses",
            "Transactions",
            "Smart Insights",
            "Architecture Big Data",
        ],
    )

    st.markdown("---")
    st.markdown("### 📊 Données du projet")
    st.metric("Transactions", number(transaction_count))
    st.metric("Utilisateurs", number(users_count))
    st.metric("Catégories", number(category_count))
    st.markdown("---")
    st.caption("SmartBudget • Projet Big Data 2026")

st.markdown('<p class="main-title">SmartBudget 💜</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="subtitle">Plateforme Big Data pour l’analyse intelligente '
    'des dépenses personnelles et l’optimisation du budget.</p>',
    unsafe_allow_html=True,
)

# =========================================================
# PAGE 1: OVERVIEW
# =========================================================

if page == "Vue générale":
    st.markdown("""
    <div class="hero">
        <h2>Bienvenue sur SmartBudget 💜</h2>
        <p>Visualisez vos revenus, maîtrisez vos dépenses et comprenez vos habitudes financières.</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<p class="section-title">Indicateurs clés</p>', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("💸 Total des dépenses", money_millions(total_expenses))
    c2.metric("💰 Total des revenus", money_millions(total_income))
    c3.metric("⚖️ Solde global", money_millions(balance))
    c4.metric("📁 Transactions", number(transaction_count))

    st.markdown('<p class="section-title">Évolution financière</p>', unsafe_allow_html=True)
    if hive_analytics_available:
        st.caption("Dépenses mensuelles : agrégations Apache Hive • Revenus : données Supabase.")
    else:
        st.warning("Exports Hive introuvables ou invalides : les graphiques utilisent temporairement les données Supabase.")
    left, right = st.columns(2)

    with left:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=monthly_expenses["mois"], y=monthly_expenses["amount"],
            name="Dépenses", mode="lines+markers",
            line=dict(color=PINK, width=3),
            fill="tozeroy", fillcolor="rgba(196,90,145,0.10)",
        ))
        fig.add_trace(go.Scatter(
            x=monthly_income["mois"], y=monthly_income["amount"],
            name="Revenus", mode="lines+markers",
            line=dict(color=PURPLE, width=3),
        ))
        fig.update_layout(
            title="Revenus et dépenses par mois",
            hovermode="x unified",
            yaxis_title="Montant (DH)",
            xaxis_title="Mois",
            legend=dict(orientation="h", y=1.12),
        )
        st.plotly_chart(chart_style(fig, 390), width="stretch")

    with right:
        if not category_data.empty:
            fig = px.pie(
                category_data, names="category", values="amount",
                hole=0.58, title="Répartition des dépenses par catégorie",
                color_discrete_sequence=[
                    "#8963C7", "#C45A91", "#B49AD9", "#E7A7C8",
                    "#6D4C91", "#D7C4ED", "#EBCBDD", "#A77DBD",
                ],
            )
            fig.update_traces(textposition="inside", textinfo="percent")
            st.plotly_chart(chart_style(fig, 390), width="stretch")

    st.markdown('<p class="section-title">Dépenses par catégorie</p>', unsafe_allow_html=True)
    if not category_data.empty:
        fig = px.bar(
            category_data.sort_values("amount"),
            x="amount", y="category", orientation="h",
            color="amount", text="amount",
            color_continuous_scale=["#FCEAF3", "#8963C7", "#211638"],
            labels={"amount": "Montant (DH)", "category": "Catégorie"},
        )
        fig.update_traces(
            texttemplate="%{x:,.0f} DH",
            textposition="outside",
            cliponaxis=False,
        )
        fig.update_layout(coloraxis_showscale=False)
        st.plotly_chart(chart_style(fig, 430), width="stretch")

    a, b, c = st.columns(3)
    a.metric("Nombre de dépenses", number(len(expenses)))
    b.metric("Nombre de revenus", number(len(income)))
    c.metric(
        "Dépense moyenne",
        money(expenses["amount"].mean()) if not expenses.empty else "0 DH",
    )

# =========================================================
# PAGE 2: ANALYSIS
# =========================================================

elif page == "Analyse des dépenses":
    st.markdown("## 📈 Analyse détaillée des dépenses")
    st.caption("Explorez les dépenses selon les catégories et les périodes.")
    if hive_analytics_available:
        st.info("Les graphiques de la Vue générale et les indicateurs par catégorie de Smart Insights utilisent les agrégations exportées depuis Apache Hive. Les filtres détaillés ci-dessous sont calculés en direct depuis Supabase.")

    available_categories = sorted(expenses["category"].dropna().unique().tolist())
    available_months = sorted(expenses["mois"].dropna().unique().tolist())

    a, b = st.columns(2)
    with a:
        chosen_categories = st.multiselect(
            "Choisir les catégories", available_categories,
            default=available_categories,
        )
    with b:
        chosen_months = st.multiselect(
            "Choisir les mois", available_months,
            default=available_months,
        )

    filtered = expenses[
        expenses["category"].isin(chosen_categories)
        & expenses["mois"].isin(chosen_months)
    ]

    x, y, z = st.columns(3)
    x.metric("Dépenses filtrées", money(filtered["amount"].sum()))
    y.metric("Transactions", number(len(filtered)))
    z.metric(
        "Moyenne",
        money(filtered["amount"].mean()) if not filtered.empty else "0 DH",
    )

    by_category = (
        filtered.groupby("category", as_index=False)["amount"]
        .sum().sort_values("amount", ascending=False)
    )
    if not by_category.empty:
        fig = px.bar(
            by_category, x="category", y="amount", color="category",
            text="amount", title="Dépenses par catégorie",
            color_discrete_sequence=[PURPLE, PINK, "#B49AD9", "#E7A7C8"],
        )
        fig.update_traces(texttemplate="%{y:,.0f}", textposition="outside")
        fig.update_layout(showlegend=False, xaxis_title="Catégorie", yaxis_title="Montant (DH)")
        st.plotly_chart(chart_style(fig, 410), width="stretch")

    by_month = (
        filtered.groupby("mois", as_index=False)["amount"]
        .sum().sort_values("mois")
    )
    if not by_month.empty:
        fig = px.line(
            by_month, x="mois", y="amount", markers=True,
            title="Évolution des dépenses mensuelles",
        )
        fig.update_traces(line_color=PINK, line_width=3, marker_size=8)
        fig.update_layout(xaxis_title="Mois", yaxis_title="Montant (DH)")
        st.plotly_chart(chart_style(fig, 380), width="stretch")

    st.markdown("### Tableau récapitulatif")
    st.dataframe(by_category, width="stretch", hide_index=True)

# =========================================================
# PAGE 3: TRANSACTIONS CRUD
# =========================================================

elif page == "Transactions":
    st.markdown("## 📁 Gestion des transactions")
    st.caption("Ajoutez, modifiez, supprimez et consultez les transactions. Les changements sont enregistrés dans Supabase.")

    tab_add, tab_edit, tab_view = st.tabs([
        "➕ Ajouter", "✏️ Modifier / Supprimer", "📋 Consulter"
    ])

    # ADD
    with tab_add:
        st.markdown("### Ajouter une transaction")
        with st.form("add_transaction_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            with col1:
                new_date = st.date_input("Date")
                new_type = st.selectbox("Type", ["Depense", "Revenu"])
                new_category = st.selectbox("Catégorie", CATEGORIES)
                new_amount = st.number_input(
                    "Montant (DH)", min_value=0.01, value=100.0, step=10.0
                )
            with col2:
                new_description = st.text_input(
                    "Description", placeholder="Exemple : Achat alimentaire"
                )
                new_payment = st.selectbox("Mode de paiement", PAYMENT_METHODS)
                new_user = st.number_input(
                    "ID utilisateur", min_value=1, value=501, step=1
                )

            submitted = st.form_submit_button(
                "➕ Enregistrer la transaction", width="stretch"
            )

            if submitted:
                if not new_description.strip():
                    st.error("Veuillez saisir une description.")
                else:
                    try:
                        new_id = add_transaction(
                            new_date, new_type, new_category,
                            new_description.strip(), new_amount,
                            new_payment, int(new_user),
                        )
                        st.success(f"Transaction n° {new_id} ajoutée avec succès.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Erreur lors de l'ajout : {exc}")

    # EDIT / DELETE
    with tab_edit:
        st.markdown("### Modifier ou supprimer une transaction")
        edit_data = get_transactions()

        if edit_data.empty:
            st.info("Aucune transaction disponible.")
        else:
            ids = edit_data["transaction_id"].astype(int).tolist()
            selected_id = st.selectbox(
                "Sélectionner une transaction", ids,
                format_func=lambda value: f"ID {value}",
                key="edit_transaction_id",
            )
            row = edit_data.loc[
                edit_data["transaction_id"] == selected_id
            ].iloc[0]

            try:
                current_date = pd.to_datetime(row["date"]).date()
            except Exception:
                current_date = pd.Timestamp.today().date()

            with st.form("edit_transaction_form"):
                col1, col2 = st.columns(2)
                with col1:
                    edit_date = st.date_input("Date", value=current_date)
                    edit_type = st.selectbox(
                        "Type", ["Depense", "Revenu"],
                        index=0 if row["type"] == "Depense" else 1,
                    )
                    edit_category = st.selectbox(
                        "Catégorie", CATEGORIES,
                        index=CATEGORIES.index(row["category"])
                        if row["category"] in CATEGORIES else 0,
                    )
                    edit_amount = st.number_input(
                        "Montant (DH)", min_value=0.01,
                        value=max(0.01, float(row["amount"])), step=10.0,
                    )
                with col2:
                    edit_description = st.text_input(
                        "Description", value=str(row["description"] or "")
                    )
                    edit_payment = st.selectbox(
                        "Mode de paiement", PAYMENT_METHODS,
                        index=PAYMENT_METHODS.index(row["payment_method"])
                        if row["payment_method"] in PAYMENT_METHODS else 0,
                    )
                    current_user = int(row["user_id"]) if pd.notna(row["user_id"]) else 1
                    edit_user = st.number_input(
                        "ID utilisateur", min_value=1,
                        value=max(1, current_user), step=1,
                    )

                save_edit = st.form_submit_button(
                    "💾 Enregistrer les modifications", width="stretch"
                )

                if save_edit:
                    if not edit_description.strip():
                        st.error("La description est obligatoire.")
                    else:
                        try:
                            update_transaction(
                                selected_id, edit_date, edit_type,
                                edit_category, edit_description.strip(),
                                edit_amount, edit_payment, int(edit_user),
                            )
                            st.success("Transaction modifiée avec succès.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Erreur lors de la modification : {exc}")

            st.markdown("---")
            st.markdown("### Supprimer une transaction")
            confirm = st.checkbox(
                f"Je confirme la suppression de la transaction n° {selected_id}",
                key=f"confirm_delete_{selected_id}",
            )
            if st.button(
                "🗑️ Supprimer cette transaction",
                disabled=not confirm,
                type="primary",
            ):
                try:
                    delete_transaction(selected_id)
                    st.success("Transaction supprimée.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Erreur lors de la suppression : {exc}")

    # VIEW
    with tab_view:
        st.markdown("### Consulter les transactions")
        view_data = get_transactions()

        col1, col2, col3 = st.columns(3)
        with col1:
            view_type = st.selectbox(
                "Type", ["Tous", "Depense", "Revenu"], key="view_type"
            )
        with col2:
            view_category = st.selectbox(
                "Catégorie", ["Toutes"] + CATEGORIES, key="view_category"
            )
        with col3:
            user_search = st.text_input(
                "ID utilisateur", key="view_user_search"
            )

        if view_type != "Tous":
            view_data = view_data[view_data["type"] == view_type]
        if view_category != "Toutes":
            view_data = view_data[view_data["category"] == view_category]
        if user_search.strip():
            view_data = view_data[
                view_data["user_id"].astype(str).str.contains(
                    user_search.strip(), na=False
                )
            ]

        st.write(f"**{number(len(view_data))} transaction(s) trouvée(s)**")
        st.dataframe(view_data, width="stretch", hide_index=True, height=460)

        st.download_button(
            "⬇️ Télécharger les transactions filtrées",
            data=view_data.to_csv(index=False).encode("utf-8-sig"),
            file_name="smartbudget_transactions.csv",
            mime="text/csv",
            width="stretch",
        )

# =========================================================
# PAGE 4: SMART INSIGHTS
# =========================================================

elif page == "Smart Insights":
    st.markdown("## 💡 Smart Insights")
    st.caption("Indicateurs calculés automatiquement à partir des transactions.")

    if not category_data.empty:
        highest = category_data.iloc[0]
        lowest = category_data.iloc[-1]
        st.markdown(
            f'<div class="info-card"><b>🏆 Catégorie la plus coûteuse</b><br>'
            f'{highest["category"]} : {money(highest["amount"])}</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="info-card"><b>🌸 Catégorie la moins coûteuse</b><br>'
            f'{lowest["category"]} : {money(lowest["amount"])}</div>',
            unsafe_allow_html=True,
        )

    average_expense = expenses["amount"].mean() if not expenses.empty else 0
    average_income = income["amount"].mean() if not income.empty else 0

    a, b = st.columns(2)
    a.metric("Dépense moyenne", money(average_expense))
    b.metric("Revenu moyen", money(average_income))

    st.markdown("### Analyse du solde")
    if balance < 0:
        st.warning("Dans ce jeu de données, les dépenses totales dépassent les revenus totaux.")
    elif balance > 0:
        st.success("Dans ce jeu de données, les revenus totaux dépassent les dépenses totales.")
    else:
        st.info("Les revenus totaux sont égaux aux dépenses totales.")

    type_counts = df["type"].value_counts().rename_axis("type").reset_index(name="nombre")
    fig = px.pie(
        type_counts, names="type", values="nombre", hole=0.55,
        color_discrete_sequence=[PINK, PURPLE],
        title="Répartition des transactions",
    )
    fig.update_traces(textposition="inside", textinfo="label+percent")
    st.plotly_chart(chart_style(fig, 370), width="stretch")

    st.caption("Les données du projet sont synthétiques et ne représentent pas des comptes bancaires réels.")

# =========================================================
# PAGE 5: BIG DATA ARCHITECTURE
# =========================================================

elif page == "Architecture Big Data":
    st.markdown("## 🏗️ Architecture Big Data")
    st.caption("Pipeline de traitement et d'analyse de SmartBudget.")

    st.markdown("""
    <div class="hero">
        <h2>De la donnée brute à l'analyse intelligente 💜</h2>
        <p>Une architecture combinant Python, Hadoop HDFS, Apache Spark, Apache Hive et Streamlit.</p>
    </div>
    """, unsafe_allow_html=True)

    stages = [
        ("01", "Collecte des données", "Python / CSV",
         "Génération de 100 000 transactions synthétiques."),
        ("02", "Nettoyage des données", "Python / Pandas",
         "Nettoyage, vérification et préparation du fichier CSV."),
        ("03", "Stockage distribué", "Hadoop HDFS",
         "Stockage du fichier nettoyé dans /smartbudget/raw."),
        ("04", "Traitement distribué", "Apache Spark",
         "Calcul des dépenses par catégorie et par mois."),
        ("05", "Analyse SQL", "Apache Hive",
         "Requêtes SQL, agrégations et tables analytiques."),
        ("06", "Visualisation", "Streamlit / Plotly",
         "Visualisation des agrégations Hive et gestion des transactions en direct via Supabase."),
    ]

    for number_stage, title, technology, description in stages:
        st.markdown(
            f'<div class="info-card"><span style="color:#C45A91;font-weight:800;">'
            f'ÉTAPE {number_stage}</span><h3 style="margin:5px 0;color:#211638;">'
            f'{title}</h3><b style="color:#8963C7;">{technology}</b>'
            f'<p style="margin-bottom:0;">{description}</p></div>',
            unsafe_allow_html=True,
        )

    a, b, c = st.columns(3)
    a.metric("Transactions", number(transaction_count))
    b.metric("Catégories", number(category_count))
    c.metric("Mois analysés", number(df["mois"].nunique()))

    if hive_analytics_available:
        st.success("✓ Fichier Hive expenses_by_category.csv chargé dans le tableau de bord.")
        st.success("✓ Fichier Hive expenses_by_month.csv chargé dans le tableau de bord.")
    else:
        st.warning("Les exports Hive ne sont pas chargés. Vérifiez le dossier data/analytics.")

    st.success("✓ Données nettoyées avec Python et Pandas.")
    st.success("✓ Données stockées dans Hadoop HDFS.")
    st.success("✓ Analyse réalisée avec Apache Spark.")
    st.success("✓ Agrégations SQL réalisées avec Apache Hive.")
    st.success("✓ Tableau de bord et gestion CRUD avec Streamlit et Supabase.")

# =========================================================
# FOOTER
# =========================================================

st.markdown("---")
st.markdown("""
<div style="text-align:center;color:#9B8DA8;padding:18px;">
    <b style="color:#8963C7;font-size:17px;">SmartBudget 💜</b><br>
    Plateforme Big Data pour l'analyse intelligente des dépenses<br>
    <span style="font-size:12px;">Projet académique • 2026</span>
</div>
""", unsafe_allow_html=True)

