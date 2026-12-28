import os
import io
import zipfile
from pathlib import Path

import pandas as pd
import psycopg2
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

st.set_page_config(
    page_title="FashionIQ | Analytics",
    page_icon="👗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load existing CSS
css_file = BASE_DIR / "assets" / "style.css"
if css_file.exists():
    st.markdown(
        f"<style>{css_file.read_text(encoding='utf-8')}</style>",
        unsafe_allow_html=True
    )

# --------------------------------------------------
# DATABASE
# --------------------------------------------------

@st.cache_resource
def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        port=os.getenv("DB_PORT")
    )


@st.cache_data(ttl=3600, show_spinner=False)
def run_query(query, params=None):
    """Cache query results for one hour to reduce repeated database work."""
    conn = get_connection()
    return pd.read_sql_query(query, conn, params=params)


# IMPORTANT:
# Your verified PostgreSQL transactions.price values are already in SEK.
# Do NOT multiply or divide these values by 1,000 again.
CURRENCY = "SEK"


def format_sek(value):
    return f"{value:,.2f} {CURRENCY}"


def rename_money_columns(df):
    """Give monetary columns clear SEK labels without changing their values."""
    if df is None or df.empty:
        return df

    rename_map = {
        "revenue": "Revenue (SEK)",
        "total_spent": "Total Spent (SEK)",
        "avg_spent": "Average Spent (SEK)",
        "average_spent": "Average Spent (SEK)",
        "amount": "Amount (SEK)",
        "price": "Price (SEK)",
        "total_amount": "Total Amount (SEK)"
    }
    return df.rename(columns=rename_map)


def dataframe_csv_bytes(df):
    return df.to_csv(index=False).encode("utf-8-sig")


def make_zip_report(report_files):
    """Create a ZIP containing one or more CSV reports."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
        for filename, dataframe in report_files.items():
            if dataframe is not None:
                archive.writestr(filename, dataframe_csv_bytes(dataframe))
    buffer.seek(0)
    return buffer.getvalue()


def add_report_download(label, filename, report_files, key):
    st.download_button(
        label=label,
        data=make_zip_report(report_files),
        file_name=filename,
        mime="application/zip",
        key=key,
        use_container_width=False
    )


def make_donut_chart(df, names, values, title=None, hole=0.48):
    """Consistent, readable donut chart styling for dashboard sections."""
    fig = px.pie(
        df,
        names=names,
        values=values,
        hole=hole,
        template="plotly_dark"
    )

    fig.update_traces(
        textinfo="percent",
        textposition="inside",
        insidetextorientation="auto",
        textfont=dict(size=13, color="white"),
        marker=dict(line=dict(color="#20242c", width=2)),
        hovertemplate="%{label}<br>Value: %{value:,.0f}<br>Share: %{percent}<extra></extra>"
    )

    fig.update_layout(
        title=title,
        height=390,
        margin=dict(l=10, r=5, t=35, b=15),
        legend=dict(
            orientation="v",
            yanchor="middle",
            y=0.5,
            xanchor="left",
            x=0.76,
            tracegroupgap=2,
            font=dict(size=12)
        ),
        uniformtext_minsize=10,
        uniformtext_mode="hide"
    )

    fig.update_traces(domain=dict(x=[0, 0.74], y=[0.04, 0.96]))

    return fig


def add_other_group(df, label_column, value_column, top_n=8):
    """Keep the largest groups visible and combine the remaining groups as Other."""
    chart_df = df[[label_column, value_column]].copy()
    chart_df = chart_df.sort_values(value_column, ascending=False)

    if len(chart_df) <= top_n:
        return chart_df

    top = chart_df.head(top_n).copy()
    other_value = chart_df.iloc[top_n:][value_column].sum()

    if other_value > 0:
        other_row = pd.DataFrame({
            label_column: ["Other"],
            value_column: [other_value]
        })
        top = pd.concat([top, other_row], ignore_index=True)

    return top


# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

st.sidebar.title("👗 FashionIQ")
st.sidebar.caption("Fashion Analytics & Intelligence")
st.sidebar.divider()

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Overview",
        "Sales Analysis",
        "Customer Analysis",
        "Product Analysis",
        "Product Recommendation Analysis",
        "Data Insights"
    ]
)

st.sidebar.divider()
st.sidebar.caption("Powered by Python • PostgreSQL • Streamlit")

# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("FashionIQ")
st.caption("H&M Fashion Analytics and Recommendation Platform")
st.divider()

# --------------------------------------------------
# 1. OVERVIEW
# --------------------------------------------------

if page == "Overview":

    st.header("📊 Business Overview")
    st.caption("A complete snapshot of FashionIQ performance")

    with st.spinner("Loading business overview..."):
        kpi = run_query("""
            SELECT
                COUNT(*) AS transactions,
                COUNT(DISTINCT customer_id) AS customers,
                COUNT(DISTINCT article_id) AS products,
                SUM(price) AS revenue
            FROM transactions
        """)

        monthly = run_query("""
            SELECT
                DATE_TRUNC('month', transaction_date) AS month,
                SUM(price) AS revenue
            FROM transactions
            GROUP BY 1
            ORDER BY 1
        """)

        channels = run_query("""
            SELECT
                sales_channel_id,
                SUM(price) AS revenue
            FROM transactions
            GROUP BY sales_channel_id
            ORDER BY revenue DESC
        """)

    k = kpi.iloc[0]
    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Revenue (SEK)", format_sek(k["revenue"]))
    c2.metric("Transactions", f'{k["transactions"]:,.0f}')
    c3.metric("Customers", f'{k["customers"]:,.0f}')
    c4.metric("Products Sold", f'{k["products"]:,.0f}')

    st.divider()
    left, right = st.columns(2)

    with left:
        st.subheader("Monthly Revenue (SEK)")
        fig = px.line(
            monthly,
            x="month",
            y="revenue",
            markers=True,
            template="plotly_dark",
            labels={"month": "Month", "revenue": "Revenue (SEK)"}
        )
        fig.update_layout(height=390, margin=dict(l=15, r=15, t=25, b=20))
        st.plotly_chart(fig, use_container_width=True)

    with right:
        st.subheader("Sales Channel Contribution")
        channels["sales_channel_id"] = (
            "Channel " + channels["sales_channel_id"].astype(str)
        )
        fig = make_donut_chart(channels, "sales_channel_id", "revenue")
        st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# 2. SALES ANALYSIS
# --------------------------------------------------

elif page == "Sales Analysis":

    st.header("💰 Sales Analysis")
    st.caption("Explore revenue trends and sales performance")

    with st.spinner("Loading sales analysis..."):
        monthly = run_query("""
            SELECT
                DATE_TRUNC('month', transaction_date) AS month,
                SUM(price) AS revenue,
                COUNT(*) AS transactions
            FROM transactions
            GROUP BY 1
            ORDER BY 1
        """)

        channel_data = run_query("""
            SELECT
                sales_channel_id,
                COUNT(*) AS transactions,
                SUM(price) AS revenue
            FROM transactions
            GROUP BY sales_channel_id
            ORDER BY revenue DESC
        """)

        daily = run_query("""
            SELECT
                transaction_date,
                SUM(price) AS revenue
            FROM transactions
            GROUP BY transaction_date
            ORDER BY transaction_date
        """)

    st.subheader("Monthly Sales Performance (SEK)")
    fig = px.bar(
        monthly,
        x="month",
        y="revenue",
        template="plotly_dark",
        labels={"month": "Month", "revenue": "Revenue (SEK)"}
    )
    fig.update_layout(height=380, margin=dict(l=15, r=15, t=25, b=20))
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Monthly Transaction Trends")
    fig = px.line(
        monthly,
        x="month",
        y="transactions",
        markers=True,
        template="plotly_dark",
        labels={"month": "Month", "transactions": "Transactions"}
    )
    fig.update_layout(height=350, margin=dict(l=15, r=15, t=25, b=20))
    st.plotly_chart(fig, use_container_width=True)

    left, right = st.columns(2)

    with left:
        st.subheader("Sales by Channel")
        channel_chart = channel_data.copy()
        channel_chart["sales_channel_id"] = (
            "Channel " + channel_chart["sales_channel_id"].astype(str)
        )
        fig = make_donut_chart(channel_chart, "sales_channel_id", "revenue")
        st.plotly_chart(fig, use_container_width=True)

    with right:
        st.subheader("Channel Performance")
        channel_display = channel_data.copy()
        channel_display["sales_channel_id"] = (
            "Channel " + channel_display["sales_channel_id"].astype(str)
        )
        channel_display = channel_display.rename(columns={
            "revenue": "Revenue (SEK)",
            "transactions": "Transactions"
        })
        st.dataframe(
            channel_display,
            use_container_width=True,
            hide_index=True
        )

    st.subheader("Daily Revenue Trend (SEK)")
    st.line_chart(daily.set_index("transaction_date")["revenue"])

    sales_report = monthly.rename(columns={"revenue": "Revenue (SEK)"})
    sales_channels_report = channel_data.copy()
    sales_channels_report["sales_channel_id"] = (
        "Channel " + sales_channels_report["sales_channel_id"].astype(str)
    )
    sales_channels_report = sales_channels_report.rename(columns={
        "revenue": "Revenue (SEK)",
        "transactions": "Transactions"
    })
    daily_report = daily.rename(columns={"revenue": "Revenue (SEK)"})

    st.divider()
    add_report_download(
        "⬇️ Download Sales Report",
        "FashionIQ_Sales_Report.zip",
        {
            "monthly_sales.csv": sales_report,
            "sales_channels.csv": sales_channels_report,
            "daily_sales.csv": daily_report
        },
        "download_sales_report"
    )

# --------------------------------------------------
# 3. CUSTOMER ANALYSIS
# --------------------------------------------------

elif page == "Customer Analysis":

    st.header("👥 Customer Analysis")
    st.caption("Understand customer behaviour and spending patterns")

    with st.spinner("Loading customer analysis..."):
        segments = run_query("""
            WITH customer_spending AS (
                SELECT
                    customer_id,
                    COUNT(*) AS purchases,
                    SUM(price) AS total_spent
                FROM transactions
                GROUP BY customer_id
            )
            SELECT
                CASE
                    WHEN purchases = 1 THEN 'One-time'
                    WHEN purchases BETWEEN 2 AND 5 THEN 'Occasional'
                    WHEN purchases BETWEEN 6 AND 20 THEN 'Regular'
                    ELSE 'Frequent'
                END AS customer_segment,
                COUNT(*) AS customers,
                SUM(total_spent) AS revenue
            FROM customer_spending
            GROUP BY 1
            ORDER BY customers DESC
        """)

        top_customers = run_query("""
            SELECT
                customer_id,
                COUNT(*) AS purchases,
                SUM(price) AS total_spent
            FROM transactions
            GROUP BY customer_id
            ORDER BY total_spent DESC
            LIMIT 10
        """)

        repeat_data = run_query("""
            SELECT
                CASE
                    WHEN purchases = 1 THEN 'One-time'
                    ELSE 'Repeat'
                END AS customer_type,
                COUNT(*) AS customers
            FROM (
                SELECT customer_id, COUNT(*) AS purchases
                FROM transactions
                GROUP BY customer_id
            ) x
            GROUP BY 1
        """)

    left, right = st.columns(2)

    with left:
        st.subheader("Customer Segmentation")
        fig = make_donut_chart(
            segments,
            "customer_segment",
            "customers"
        )
        st.plotly_chart(fig, use_container_width=True)

    with right:
        st.subheader("One-time vs Repeat Customers")
        fig = px.bar(
            repeat_data,
            x="customer_type",
            y="customers",
            color="customer_type",
            template="plotly_dark",
            text="customers",
            labels={
                "customer_type": "Customer Type",
                "customers": "Number of Customers"
            }
        )
        fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside")
        fig.update_layout(
            height=390,
            margin=dict(l=15, r=15, t=25, b=20),
            showlegend=False
        )
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Customer Segment Performance")
    segment_display = segments.rename(columns={
        "revenue": "Revenue (SEK)"
    })
    st.dataframe(
        segment_display,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Top 10 Customers by Spending")
    top_customers_display = top_customers.copy()
    top_customers_display["customer"] = [
        f"Customer {i:02d}" for i in range(1, len(top_customers_display) + 1)
    ]
    top_customers_display = top_customers_display[
        ["customer", "purchases", "total_spent"]
    ].rename(columns={
        "customer": "Customer",
        "purchases": "Purchases",
        "total_spent": "Total Spent (SEK)"
    })
    st.dataframe(
        top_customers_display,
        use_container_width=True,
        hide_index=True
    )

    st.divider()
    add_report_download(
        "⬇️ Download Customer Report",
        "FashionIQ_Customer_Report.zip",
        {
            "customer_segments.csv": segment_display,
            "top_10_customers.csv": top_customers_display,
            "repeat_customer_summary.csv": repeat_data.rename(columns={
                "customer_type": "Customer Type",
                "customers": "Customers"
            })
        },
        "download_customer_report"
    )

# --------------------------------------------------
# 4. PRODUCT ANALYSIS
# --------------------------------------------------

elif page == "Product Analysis":

    st.header("🛍️ Product Analysis")
    st.caption("Discover popular products and category performance")

    with st.spinner("Loading product analysis..."):
        top_products = run_query("""
            SELECT
                a.article_id,
                a.prod_name,
                a.product_type_name,
                COUNT(*) AS purchases,
                SUM(t.price) AS revenue
            FROM transactions t
            JOIN articles a
                ON t.article_id = a.article_id
            GROUP BY
                a.article_id,
                a.prod_name,
                a.product_type_name
            ORDER BY purchases DESC
            LIMIT 15
        """)

        categories = run_query("""
            SELECT
                a.product_type_name,
                COUNT(*) AS purchases,
                SUM(t.price) AS revenue
            FROM transactions t
            JOIN articles a
                ON t.article_id = a.article_id
            GROUP BY a.product_type_name
            ORDER BY revenue DESC
        """)

    st.subheader("Top-Selling Products")
    top_products_display = top_products.rename(columns={
        "article_id": "Article ID",
        "prod_name": "Product Name",
        "product_type_name": "Product Type",
        "purchases": "Purchases",
        "revenue": "Revenue (SEK)"
    })
    st.dataframe(
        top_products_display,
        use_container_width=True,
        hide_index=True
    )

    left, right = st.columns(2)

    with left:
        st.subheader("Popular Product Types")
        fig = px.bar(
            categories.sort_values("purchases").tail(15),
            x="purchases",
            y="product_type_name",
            orientation="h",
            template="plotly_dark",
            labels={
                "purchases": "Purchases",
                "product_type_name": "Product Type"
            }
        )
        fig.update_layout(
            height=470,
            margin=dict(l=15, r=15, t=25, b=20),
            yaxis=dict(automargin=True)
        )
        st.plotly_chart(fig, use_container_width=True)

    with right:
        st.subheader("Revenue by Product Type")
        category_chart = add_other_group(
            categories,
            "product_type_name",
            "revenue",
            top_n=8
        )
        fig = make_donut_chart(
            category_chart,
            "product_type_name",
            "revenue"
        )
        st.plotly_chart(fig, use_container_width=True)

    category_display = categories.rename(columns={
        "product_type_name": "Product Type",
        "purchases": "Purchases",
        "revenue": "Revenue (SEK)"
    })

    st.subheader("Product Type Performance")
    st.dataframe(
        category_display.head(20),
        use_container_width=True,
        hide_index=True
    )

    st.divider()
    add_report_download(
        "⬇️ Download Product Report",
        "FashionIQ_Product_Report.zip",
        {
            "top_selling_products.csv": top_products_display,
            "product_type_performance.csv": category_display
        },
        "download_product_report"
    )

# --------------------------------------------------
# 5. PRODUCT RECOMMENDATION ANALYSIS
# --------------------------------------------------

elif page == "Product Recommendation Analysis":

    st.header("✨ Product Recommendation Analysis")
    st.caption("Explore personalized product recommendations")

    customer_id = st.text_input(
        "Enter a Customer ID",
        placeholder="Paste a customer ID from your dataset"
    )

    recommendations = pd.DataFrame()

    if customer_id:

        with st.spinner("Generating recommendations..."):
            recommendations = run_query("""
                WITH customer_preferences AS (
                    SELECT
                        a.product_type_name,
                        COUNT(*) AS preference
                    FROM transactions t
                    JOIN articles a
                        ON t.article_id = a.article_id
                    WHERE t.customer_id = %s
                    GROUP BY a.product_type_name
                ),
                popular_products AS (
                    SELECT
                        article_id,
                        COUNT(*) AS purchase_count
                    FROM transactions
                    GROUP BY article_id
                )
                SELECT
                    a.article_id,
                    a.prod_name,
                    a.product_type_name,
                    p.purchase_count,
                    cp.preference,
                    (p.purchase_count * cp.preference) AS recommendation_score
                FROM customer_preferences cp
                JOIN articles a
                    ON a.product_type_name = cp.product_type_name
                JOIN popular_products p
                    ON p.article_id = a.article_id
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM transactions bought
                    WHERE bought.customer_id = %s
                    AND bought.article_id = a.article_id
                )
                ORDER BY recommendation_score DESC
                LIMIT 10
            """, (customer_id, customer_id))

        if not recommendations.empty:
            st.success("Recommendations generated!")
            recommendation_display = recommendations.rename(columns={
                "article_id": "Article ID",
                "prod_name": "Product Name",
                "product_type_name": "Product Type",
                "purchase_count": "Purchase Count",
                "preference": "Customer Preference",
                "recommendation_score": "Recommendation Score"
            })
            st.dataframe(
                recommendation_display,
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                "⬇️ Download Recommendation Report",
                data=dataframe_csv_bytes(recommendation_display),
                file_name=f"FashionIQ_Recommendation_Report_{customer_id}.csv",
                mime="text/csv",
                key="download_recommendation_report",
                use_container_width=False
            )
        else:
            st.warning(
                "No recommendations found for this customer. "
                "Check the customer ID or try another customer."
            )

    else:
        st.info("Enter a customer ID to generate personalized recommendations.")

    st.divider()
    st.subheader("Popular Products")

    with st.spinner("Loading popular products..."):
        popular = run_query("""
            SELECT
                a.article_id,
                a.prod_name,
                a.product_type_name,
                COUNT(*) AS purchase_count
            FROM transactions t
            JOIN articles a
                ON t.article_id = a.article_id
            GROUP BY
                a.article_id,
                a.prod_name,
                a.product_type_name
            ORDER BY purchase_count DESC
            LIMIT 15
        """)

    popular_display = popular.rename(columns={
        "article_id": "Article ID",
        "prod_name": "Product Name",
        "product_type_name": "Product Type",
        "purchase_count": "Purchase Count"
    })
    st.dataframe(popular_display, use_container_width=True, hide_index=True)

# --------------------------------------------------
# 6. DATA INSIGHTS
# --------------------------------------------------

elif page == "Data Insights":

    st.header("🗄️ Data Insights")
    st.caption("Explore dataset size, coverage and data quality")

    with st.spinner("Loading dataset information..."):
        table_counts = run_query("""
            SELECT 'Articles' AS table_name, COUNT(*) AS records
            FROM articles

            UNION ALL

            SELECT 'Customers', COUNT(*)
            FROM customers

            UNION ALL

            SELECT 'Transactions', COUNT(*)
            FROM transactions
        """)

        date_range = run_query("""
            SELECT
                MIN(transaction_date) AS first_transaction,
                MAX(transaction_date) AS last_transaction
            FROM transactions
        """)

    st.subheader("Dataset Size")
    st.dataframe(
        table_counts,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Transaction Coverage")
    d1, d2 = st.columns(2)
    d1.metric(
        "First Transaction",
        str(date_range.iloc[0]["first_transaction"])
    )
    d2.metric(
        "Last Transaction",
        str(date_range.iloc[0]["last_transaction"])
    )

    st.divider()
    st.subheader("Data Quality Summary")

    quality = pd.DataFrame({
        "Metric": [
            "Original transaction records",
            "Unique transaction records",
            "Duplicate records",
            "Missing article matches",
            "Missing customer matches"
        ],
        "Value": [
            "31,788,324",
            "28,813,419",
            "2,974,905",
            "0",
            "0"
        ]
    })

    st.dataframe(quality, use_container_width=True, hide_index=True)
    st.caption(
        "Data quality figures are based on the previously completed "
        "FashionIQ data-quality checks."
    )

# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()
st.caption("FashionIQ | Fashion Analytics & Recommendation Platform")
