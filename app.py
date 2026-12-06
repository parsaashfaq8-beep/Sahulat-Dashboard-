from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


st.set_page_config(
    page_title="Sahulat | Operations Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_DIR = Path(__file__).resolve().parent


@st.cache_data

def load_data():
    """Load the cleaned project CSV files and normalize their key fields."""
    files = {
        "bookings": "bookings_cleaned.csv",
        "customers": "customers_cleaned.csv",
        "payments": "payments_cleaned.csv",
    }
    data = {}
    for key, filename in files.items():
        path = DATA_DIR / filename
        if not path.exists():
            raise FileNotFoundError(f"Missing required data file: {filename}")
        data[key] = pd.read_csv(path)

    bookings = data["bookings"]
    for column in ("booked_at", "scheduled_for"):
        if column in bookings:
            bookings[column] = pd.to_datetime(bookings[column], errors="coerce")
    for column in ("quoted_price_pkr",):
        if column in bookings:
            bookings[column] = pd.to_numeric(bookings[column], errors="coerce")

    customers = data["customers"]
    if "signup_date" in customers:
        customers["signup_date"] = pd.to_datetime(customers["signup_date"], errors="coerce")

    payments = data["payments"]
    if "paid_at" in payments:
        payments["paid_at"] = pd.to_datetime(payments["paid_at"], errors="coerce")
    if "amount_pkr" in payments:
        payments["amount_pkr"] = pd.to_numeric(payments["amount_pkr"], errors="coerce")

    return bookings, customers, payments


def money(value):
    return f"PKR {value:,.0f}"


st.markdown(
    """
    <style>
    .stApp { background: #f5f7fb; }
    [data-testid="stSidebar"] { background: #102a43; }
    [data-testid="stSidebar"] * { color: #f3f7fb; }
    [data-testid="stMetric"] {
        background: white; padding: 18px 20px; border-radius: 14px;
        border: 1px solid #e8edf3; box-shadow: 0 4px 14px rgba(16,42,67,.04);
    }
    .block-container { padding-top: 2rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("📊 Sahulat Operations Dashboard")
st.caption("Booking, customer and payment overview · Karachi")

try:
    bookings, customers, payments = load_data()
except (FileNotFoundError, pd.errors.EmptyDataError) as exc:
    st.error(f"Could not load dashboard data: {exc}")
    st.info("Place bookings_cleaned.csv, customers_cleaned.csv and payments_cleaned.csv beside app.py.")
    st.stop()

if bookings.empty:
    st.warning("The bookings dataset is empty. Add booking data to view dashboard insights.")
    st.stop()

# Sidebar filters
st.sidebar.title("Filters")
st.sidebar.caption("Filters apply to booking based charts and metrics.")
areas = sorted(bookings["area"].dropna().astype(str).unique()) if "area" in bookings else []
statuses = sorted(bookings["status"].dropna().astype(str).unique()) if "status" in bookings else []
channels = sorted(bookings["channel"].dropna().astype(str).unique()) if "channel" in bookings else []
selected_areas = st.sidebar.multiselect("Area", areas, default=areas)
selected_statuses = st.sidebar.multiselect("Booking status", statuses, default=statuses)
selected_channels = st.sidebar.multiselect("Booking channel", channels, default=channels)

filtered = bookings.copy()
if "area" in filtered:
    filtered = filtered[filtered["area"].astype(str).isin(selected_areas)]
if "status" in filtered:
    filtered = filtered[filtered["status"].astype(str).isin(selected_statuses)]
if "channel" in filtered:
    filtered = filtered[filtered["channel"].astype(str).isin(selected_channels)]

valid_dates = filtered["booked_at"].dropna() if "booked_at" in filtered else pd.Series(dtype="datetime64[ns]")
if not valid_dates.empty:
    min_date, max_date = valid_dates.min().date(), valid_dates.max().date()
    date_range = st.sidebar.date_input(
        "Booking date range", value=(min_date, max_date), min_value=min_date, max_value=max_date
    )
    if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
        start_date, end_date = date_range
        filtered = filtered[
            filtered["booked_at"].dt.date.between(start_date, end_date)
            | filtered["booked_at"].isna()
        ]

# KPI row
completed = filtered["status"].astype(str).str.lower().eq("completed").sum() if "status" in filtered else 0
booking_value = filtered["quoted_price_pkr"].fillna(0).sum() if "quoted_price_pkr" in filtered else 0
area_count = filtered["area"].nunique() if "area" in filtered else 0

k1, k2, k3, k4 = st.columns(4)
k1.metric("Bookings", f"{len(filtered):,}")
k2.metric("Completed", f"{completed:,}")
k3.metric("Quoted value", money(booking_value))
k4.metric("Areas served", f"{area_count:,}")

st.divider()
left, right = st.columns(2)
with left:
    st.subheader("Bookings by area")
    if not filtered.empty and "area" in filtered:
        area_data = filtered["area"].value_counts().rename_axis("Area").reset_index(name="Bookings")
        fig = px.bar(area_data.sort_values("Bookings"), x="Bookings", y="Area", orientation="h", color="Bookings", color_continuous_scale="teal")
        fig.update_layout(template="plotly_white", coloraxis_showscale=False, height=390, margin=dict(l=8, r=8, t=15, b=8))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No bookings match the selected filters.")

with right:
    st.subheader("Booking status")
    if not filtered.empty and "status" in filtered:
        status_data = filtered["status"].value_counts().rename_axis("Status").reset_index(name="Bookings")
        fig = px.pie(status_data, names="Status", values="Bookings", hole=0.58, color_discrete_sequence=px.colors.qualitative.Set2)
        fig.update_layout(template="plotly_white", height=390, margin=dict(l=8, r=8, t=15, b=8), legend_title_text="")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No booking status data available.")

left, right = st.columns(2)
with left:
    st.subheader("Bookings over time")
    if not filtered.empty and "booked_at" in filtered:
        trend_data = filtered.dropna(subset=["booked_at"]).copy()
        if not trend_data.empty:
            trend_data["Month"] = trend_data["booked_at"].dt.to_period("M").dt.to_timestamp()
            trend_data = trend_data.groupby("Month").size().reset_index(name="Bookings")
            fig = px.line(trend_data, x="Month", y="Bookings", markers=True)
            fig.update_traces(line_color="#0f766e", line_width=3)
            fig.update_layout(template="plotly_white", height=340, margin=dict(l=8, r=8, t=15, b=8), xaxis_title="Month")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No valid booking dates in this selection.")
    else:
        st.info("Booking date data is unavailable.")

with right:
    st.subheader("Payments by method")
    if not payments.empty and {"method", "amount_pkr"}.issubset(payments.columns):
        payment_summary = payments.groupby("method", dropna=False)["amount_pkr"].sum().reset_index()
        payment_summary.columns = ["Method", "Amount (PKR)"]
        fig = px.bar(payment_summary.sort_values("Amount (PKR)"), x="Amount (PKR)", y="Method", orientation="h", color="Amount (PKR)", color_continuous_scale="teal")
        fig.update_layout(template="plotly_white", coloraxis_showscale=False, height=340, margin=dict(l=8, r=8, t=15, b=8))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Payment data is unavailable.")

# Customer snapshot and detail table
st.subheader("Customer snapshot")
c1, c2, c3 = st.columns(3)
c1.metric("Customers", f"{len(customers):,}")
if "area" in customers:
    top_area = customers["area"].mode().iat[0] if not customers["area"].mode().empty else "—"
else:
    top_area = "—"
c2.metric("Top customer area", str(top_area))
if "preferred_language" in customers:
    top_language = customers["preferred_language"].mode().iat[0] if not customers["preferred_language"].mode().empty else "—"
else:
    top_language = "—"
c3.metric("Most common language", str(top_language))

with st.expander("View filtered booking records"):
    st.dataframe(filtered, use_container_width=True, hide_index=True)

st.caption("Source: cleaned CSV files in the project folder. Quoted booking value is the sum of filtered booking quotes.")
