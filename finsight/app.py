import sqlite3
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DB_PATH = Path(__file__).with_name("finsight.db")

st.set_page_config(page_title="FinSight | Personal Finance Lab", page_icon="💹", layout="wide")
st.markdown("""
<style>
.block-container {padding-top: 2rem; padding-bottom: 3rem;}
[data-testid="stMetric"] {background: #111827; border: 1px solid #273449; padding: 15px; border-radius: 12px;}
</style>
""", unsafe_allow_html=True)

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            txn_date TEXT NOT NULL,
            kind TEXT NOT NULL CHECK(kind IN ('Income', 'Expense')),
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount > 0)
        )
    """)
    return conn

def load_transactions():
    with connect() as conn:
        return pd.read_sql_query(
            "SELECT id, txn_date, kind, category, description, amount FROM transactions ORDER BY txn_date DESC, id DESC",
            conn
        )

def add_transaction(txn_date, kind, category, description, amount):
    with connect() as conn:
        conn.execute(
            "INSERT INTO transactions (txn_date, kind, category, description, amount) VALUES (?, ?, ?, ?, ?)",
            (txn_date.isoformat(), kind, category, description.strip(), float(amount))
        )

def money(value, currency):
    return f"{currency} {value:,.2f}"

st.title("💹 FinSight")
st.caption("A personal finance lab for understanding cash flow, savings and long-term growth.")

with st.sidebar:
    st.header("Settings")
    currency = st.selectbox("Display currency", ["EUR", "USD", "GBP", "CHF"], index=0)
    st.caption("Currency changes the display label only; no FX conversion is performed.")
    st.divider()
    st.caption("Your transactions are stored locally in a SQLite database on this computer.")

transactions = load_transactions()
if not transactions.empty:
    transactions["txn_date"] = pd.to_datetime(transactions["txn_date"])
    transactions["month"] = transactions["txn_date"].dt.to_period("M").astype(str)

tab_overview, tab_ledger, tab_planner, tab_simulator = st.tabs(
    ["Overview", "Transaction ledger", "Savings planner", "Wealth simulator"]
)

with tab_overview:
    st.subheader("Your financial snapshot")
    if transactions.empty:
        st.info("Your ledger is empty. Add your first income or expense in the Transaction ledger tab, or load example data.")
    else:
        income = transactions.loc[transactions.kind == "Income", "amount"].sum()
        expenses = transactions.loc[transactions.kind == "Expense", "amount"].sum()
        net = income - expenses
        savings_rate = (net / income * 100) if income else 0
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total income", money(income, currency))
        c2.metric("Total expenses", money(expenses, currency))
        c3.metric("Net cash flow", money(net, currency))
        c4.metric("Savings rate", f"{savings_rate:.1f}%")

        monthly = transactions.groupby(["month", "kind"], as_index=False)["amount"].sum()
        pivot = monthly.pivot(index="month", columns="kind", values="amount").fillna(0).reset_index()
        for col in ["Income", "Expense"]:
            if col not in pivot:
                pivot[col] = 0
        chart = pivot.melt(id_vars="month", value_vars=["Income", "Expense"], var_name="Type", value_name="Amount")
        st.subheader("Monthly cash flow")
        fig = px.bar(chart, x="month", y="Amount", color="Type", barmode="group", template="plotly_dark")
        fig.update_layout(xaxis_title="Month", yaxis_title=f"Amount ({currency})", legend_title="")
        st.plotly_chart(fig, use_container_width=True)

        expense_data = transactions[transactions.kind == "Expense"].groupby("category", as_index=False)["amount"].sum()
        if not expense_data.empty:
            st.subheader("Where your money goes")
            pie = px.pie(expense_data, names="category", values="amount", hole=0.55, template="plotly_dark")
            st.plotly_chart(pie, use_container_width=True)

with tab_ledger:
    st.subheader("Add a transaction")
    with st.form("transaction_form", clear_on_submit=True):
        col1, col2, col3 = st.columns(3)
        txn_date = col1.date_input("Date", value=date.today())
        kind = col2.selectbox("Type", ["Expense", "Income"])
        category_options = (
            ["Salary", "Freelance", "Business", "Other income"]
            if kind == "Income"
            else ["Housing", "Food", "Transport", "Utilities", "Education", "Shopping", "Health", "Entertainment", "Other"]
        )
        category = col3.selectbox("Category", category_options)
        description = st.text_input("Description", placeholder="e.g. Monthly salary")
        amount = st.number_input("Amount", min_value=0.01, value=10.00, step=5.00)
        submitted = st.form_submit_button("Save transaction", type="primary")
        if submitted:
            if not description.strip():
                st.error("Add a short description before saving.")
            else:
                add_transaction(txn_date, kind, category, description, amount)
                st.success("Transaction saved.")
                st.rerun()

    st.divider()
    st.subheader("Your transactions")
    transactions = load_transactions()
    if transactions.empty:
        st.write("No transactions yet.")
    else:
        st.dataframe(
            transactions.drop(columns=["id"]).rename(columns={
                "txn_date": "Date", "kind": "Type", "category": "Category",
                "description": "Description", "amount": f"Amount ({currency})"
            }),
            use_container_width=True, hide_index=True
        )
        csv = transactions.drop(columns=["id"]).to_csv(index=False).encode("utf-8")
        st.download_button("Export ledger as CSV", csv, "finsight_transactions.csv", "text/csv")
        delete_id = st.selectbox(
            "Delete a transaction",
            options=transactions["id"].tolist(),
            format_func=lambda x: f"#{x} — {transactions.loc[transactions.id == x, 'description'].iloc[0]}"
        )
        if st.button("Delete selected transaction"):
            with connect() as conn:
                conn.execute("DELETE FROM transactions WHERE id = ?", (int(delete_id),))
            st.rerun()

with tab_planner:
    st.subheader("Savings goal planner")
    col1, col2, col3 = st.columns(3)
    target = col1.number_input("Savings target", min_value=1.0, value=5000.0, step=250.0)
    current = col2.number_input("Already saved", min_value=0.0, value=500.0, step=100.0)
    monthly_saving = col3.number_input("Monthly contribution", min_value=0.0, value=250.0, step=25.0)
    remaining = max(target - current, 0)
    if current >= target:
        st.success("You've reached your savings target.")
    elif monthly_saving == 0:
        st.warning("Enter a monthly contribution greater than zero to estimate your timeline.")
    else:
        months = int((remaining + monthly_saving - 1e-9) // monthly_saving)
        if months * monthly_saving < remaining:
            months += 1
        finish = date.today() + timedelta(days=30 * months)
        a, b = st.columns(2)
        a.metric("Still needed", money(remaining, currency))
        b.metric("Estimated time", f"{months} months")
        st.progress(min(current / target, 1.0))
        st.caption(f"At this contribution rate, you may reach the target around {finish.strftime('%B %Y')}. This simple estimate assumes no interest, fees or withdrawals.")

with tab_simulator:
    st.subheader("Compound-growth simulator")
    st.write("Model a hypothetical investment balance. Returns are assumptions, not forecasts.")
    c1, c2, c3, c4 = st.columns(4)
    principal = c1.number_input("Starting amount", min_value=0.0, value=1000.0, step=100.0)
    contribution = c2.number_input("Monthly contribution", min_value=0.0, value=100.0, step=25.0)
    annual_return = c3.number_input("Assumed annual return (%)", min_value=-99.0, max_value=100.0, value=5.0, step=0.5)
    years = c4.slider("Years", min_value=1, max_value=50, value=20)
    inflation = st.slider("Assumed annual inflation (%)", min_value=0.0, max_value=20.0, value=2.0, step=0.5)

    balance = principal
    rows = [{"Year": 0, "Nominal value": balance, "Inflation-adjusted value": balance}]
    monthly_rate = (1 + annual_return / 100) ** (1 / 12) - 1
    for month in range(1, years * 12 + 1):
        balance = balance * (1 + monthly_rate) + contribution
        if month % 12 == 0:
            year = month // 12
            real_value = balance / ((1 + inflation / 100) ** year)
            rows.append({"Year": year, "Nominal value": balance, "Inflation-adjusted value": real_value})

    projection = pd.DataFrame(rows)
    invested = principal + contribution * years * 12
    final_value = float(projection.iloc[-1]["Nominal value"])
    real_value = float(projection.iloc[-1]["Inflation-adjusted value"])
    a, b, c = st.columns(3)
    a.metric("Projected nominal value", money(final_value, currency))
    b.metric("Total contributions", money(invested, currency))
    c.metric("Inflation-adjusted value", money(real_value, currency))
    chart = projection.melt(id_vars="Year", var_name="Measure", value_name="Value")
    fig = px.line(chart, x="Year", y="Value", color="Measure", markers=True, template="plotly_dark")
    fig.update_layout(yaxis_title=f"Value ({currency})", legend_title="")
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Model assumptions: monthly contributions are added at month-end; a constant effective annual return is converted to a monthly rate. Taxes, fees, volatility and sequence-of-returns risk are excluded.")

st.divider()
st.caption("FinSight is an educational project. It is not financial advice. Keep real personal financial data out of public repositories.")
