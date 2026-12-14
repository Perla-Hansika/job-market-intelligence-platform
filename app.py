
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Job Market Intelligence",
    page_icon="📊",
    layout="wide"
)

st.title("🇮🇳 Job Market Intelligence Platform")

st.write(
    "Explore Indian job market trends, "
    "skills demand, salaries and opportunities."
)

st.sidebar.header("Upload Dataset")

uploaded_file = st.sidebar.file_uploader(
    "Upload your job market CSV",
    type=["csv"]
)

if uploaded_file is not None:

    df = pd.read_csv(uploaded_file)

    df.columns = (
        df.columns.str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    st.success("Dataset loaded successfully!")

    st.subheader("Dataset Overview")

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Total Job Postings", len(df))

    with col2:
        st.metric("Total Columns", len(df.columns))

    st.subheader("Dataset Preview")
    st.dataframe(df.head(20), use_container_width=True)

    st.subheader("Explore Your Dataset")

    selected_column = st.selectbox(
        "Select a column to analyze",
        df.columns
    )

    chart_data = (
        df[selected_column]
        .dropna()
        .astype(str)
        .value_counts()
        .head(10)
        .reset_index()
    )

    chart_data.columns = ["Category", "Count"]

    fig = px.bar(
        chart_data,
        x="Category",
        y="Count",
        title=f"Top 10 values in {selected_column}"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Numerical Analysis")

    numeric_columns = df.select_dtypes(
        include="number"
    ).columns.tolist()

    if numeric_columns:

        selected_numeric = st.selectbox(
            "Select numerical column",
            numeric_columns
        )

        fig = px.histogram(
            df,
            x=selected_numeric,
            title=f"Distribution of {selected_numeric}"
        )

        st.plotly_chart(fig, use_container_width=True)

else:
    st.info("Please upload your Indian job market EXCEL file.")
