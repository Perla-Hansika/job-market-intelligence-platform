
import streamlit as st
import pandas as pd
import plotly.express as px
import requests
import re
from io import BytesIO

st.set_page_config(
    page_title="Indian Job Market Intelligence",
    page_icon="🇮🇳",
    layout="wide"
)

st.title("🇮🇳 Job Market Intelligence Platform")
st.write(
    "Explore Indian job opportunities, demanded skills, "
    "salary trends and employment insights."
)

FILE_ID = "10FOb8h3eJlRQc_pnjcTlyveE5n8-WmHi"


@st.cache_data
def load_data():
    url = f"https://docs.google.com/spreadsheets/d/{FILE_ID}/export?format=xlsx"

    response = requests.get(url, timeout=600)
    response.raise_for_status()

    df = pd.read_csv(BytesIO(response.content))

    return df


try:
    df = load_data()

except Exception as e:
    st.error("Unable to load the dataset.")
    st.exception(e)
    st.stop()


# Clean column names
df.columns = df.columns.str.strip()

# Sidebar filters
st.sidebar.header("Filters")

if "location" in df.columns:
    locations = sorted(df["location"].dropna().astype(str).unique())
    selected_locations = st.sidebar.multiselect(
        "Select Location",
        locations
    )
    if selected_locations:
        df = df[df["location"].astype(str).isin(selected_locations)]

if "title" in df.columns:
    titles = sorted(df["title"].dropna().astype(str).unique())
    selected_titles = st.sidebar.multiselect(
        "Select Job Role",
        titles
    )
    if selected_titles:
        df = df[df["title"].astype(str).isin(selected_titles)]


# Dashboard KPIs
st.subheader("📊 Job Market Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Job Postings", f"{len(df):,}")
col2.metric("Companies", f"{df['companyname'].nunique():,}")
col3.metric("Locations", f"{df['location'].nunique():,}")
col4.metric("Job Roles", f"{df['title'].nunique():,}")


# Top job roles
st.subheader("💼 Most In-Demand Job Roles")

top_roles = df["title"].value_counts().head(10).reset_index()
top_roles.columns = ["Job Role", "Postings"]

fig1 = px.bar(
    top_roles,
    x="Postings",
    y="Job Role",
    orientation="h",
    title="Top 10 Job Roles"
)
st.plotly_chart(fig1, use_container_width=True)


# Top locations
st.subheader("📍 Job Opportunities by Location")

top_locations = df["location"].value_counts().head(10).reset_index()
top_locations.columns = ["Location", "Postings"]

fig2 = px.bar(
    top_locations,
    x="Postings",
    y="Location",
    orientation="h",
    title="Top 10 Job Locations"
)
st.plotly_chart(fig2, use_container_width=True)


# Skills analysis
st.subheader("🔥 Most Demanded Skills")

skills = (
    df["tagsandskills"]
    .dropna()
    .astype(str)
    .str.split(r"[,;|/\n]")
    .explode()
    .str.strip()
)

skills = skills[skills != ""]
top_skills = skills.value_counts().head(15).reset_index()
top_skills.columns = ["Skill", "Count"]

fig3 = px.bar(
    top_skills,
    x="Count",
    y="Skill",
    orientation="h",
    title="Top 15 Demanded Skills"
)
st.plotly_chart(fig3, use_container_width=True)


# Salary analysis
st.subheader("💰 Salary Insights")

salary_df = df.copy()

salary_df["minimumsalary"] = pd.to_numeric(
    salary_df["minimumsalary"], errors="coerce"
)
salary_df["maximumsalary"] = pd.to_numeric(
    salary_df["maximumsalary"], errors="coerce"
)

salary_df = salary_df[
    (salary_df["minimumsalary"] > 0) &
    (salary_df["maximumsalary"] > 0)
]

if not salary_df.empty:
    salary_df["average_salary"] = (
        salary_df["minimumsalary"] + salary_df["maximumsalary"]
    ) / 2

    fig4 = px.histogram(
        salary_df,
        x="average_salary",
        nbins=30,
        title="Salary Distribution (INR, as recorded)"
    )
    st.plotly_chart(fig4, use_container_width=True)
else:
    st.info("No usable salary records available.")


# Experience analysis
st.subheader("📈 Experience Requirements")

experience_df = df.copy()

experience_df["minimumexperience"] = pd.to_numeric(
    experience_df["minimumexperience"], errors="coerce"
)

fig5 = px.histogram(
    experience_df.dropna(subset=["minimumexperience"]),
    x="minimumexperience",
    nbins=15,
    title="Minimum Experience Required (Years)"
)
st.plotly_chart(fig5, use_container_width=True)


# Job explorer
st.subheader("🔎 Explore Job Opportunities")

search = st.text_input("Search by job title or company")

filtered = df.copy()

if search:
    mask = (
        filtered["title"].astype(str).str.contains(
            search, case=False, na=False
        ) |
        filtered["companyname"].astype(str).str.contains(
            search, case=False, na=False
        )
    )
    filtered = filtered[mask]

display_columns = [
    "title",
    "companyname",
    "location",
    "experience",
    "salary",
    "tagsandskills"
]

st.dataframe(
    filtered[display_columns].head(100),
    use_container_width=True
)

st.caption(f"Showing {min(len(filtered), 100):,} of {len(filtered):,} matching jobs.")
