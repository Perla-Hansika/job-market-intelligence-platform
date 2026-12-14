
import streamlit as st
import pandas as pd
import plotly.express as px
import requests
import os
import re

# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="Job Market Intelligence Platform",
    page_icon="📊",
    layout="wide"
)

st.title("🇮🇳 Job Market Intelligence Platform")

st.markdown(
    "Explore Indian job opportunities, demanded skills, "
    "salary trends and employment insights."
)

# ---------------- DATASET CONFIGURATION ----------------

FILE_ID = "10FOb8h3eJlRQc_pnjcTlyveE5n8-WmHi"

DATA_FILE = "indian_job_market_cleaned.xlsx"


# ---------------- LOAD DATASET ----------------

@st.cache_data(show_spinner="Downloading and loading job market dataset...")

def load_data():

    download_url = (
        f"https://docs.google.com/spreadsheets/d/{FILE_ID}/export?format=xlsx"
    )

    temp_file = "dataset_temp.xlsx"

    try:

        # Download Excel file from Google Sheets

        response = requests.get(
            download_url,
            timeout=(30, 600),
            stream=True
        )

        response.raise_for_status()

        with open(temp_file, "wb") as f:

            for chunk in response.iter_content(
                chunk_size=1024 * 1024
            ):

                if chunk:
                    f.write(chunk)

        # Validate downloaded file

        with open(temp_file, "rb") as f:
            signature = f.read(4)

        if not signature.startswith(b"PK"):

            raise ValueError(
                "Downloaded content is not a valid Excel file. "
                "Check Google Sheets sharing permissions "
                "and export availability."
            )

        # Replace old dataset

        os.replace(temp_file, DATA_FILE)

        # Read Excel dataset

        data = pd.read_excel(
            DATA_FILE,
            engine="openpyxl"
        )

        # Clean column names

        data.columns = (
            data.columns
            .str.strip()
            .str.lower()
            .str.replace(" ", "", regex=False)
        )

        return data

    finally:

        if os.path.exists(temp_file):
            os.remove(temp_file)


try:

    df = load_data()

except Exception as e:

    st.error("Unable to load the dataset.")

    st.write(
        "Please check Google Sheets sharing permissions "
        "and whether the Excel export is accessible."
    )

    st.exception(e)

    st.stop()


# ---------------- DATA PREPARATION ----------------

for col in [
    "minimumsalary",
    "maximumsalary",
    "minimumexperience",
    "maximumexperience"
]:

    if col in df.columns:

        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        )


# ---------------- SIDEBAR FILTERS ----------------

st.sidebar.header("🔎 Explore Jobs")

filtered_df = df.copy()


# Location filter

if "location" in df.columns:

    locations = sorted(
        df["location"]
        .dropna()
        .astype(str)
        .unique()
    )

    selected_locations = st.sidebar.multiselect(
        "Select Location",
        locations
    )

    if selected_locations:

        filtered_df = filtered_df[
            filtered_df["location"]
            .astype(str)
            .isin(selected_locations)
        ]


# Job role filter

if "title" in df.columns:

    roles = sorted(
        df["title"]
        .dropna()
        .astype(str)
        .unique()
    )

    selected_roles = st.sidebar.multiselect(
        "Select Job Role",
        roles
    )

    if selected_roles:

        filtered_df = filtered_df[
            filtered_df["title"]
            .astype(str)
            .isin(selected_roles)
        ]


# ---------------- KEY METRICS ----------------

st.header("📌 Job Market Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Total Job Postings",
    f"{len(filtered_df):,}"
)

if "companyname" in filtered_df.columns:

    c2.metric(
        "Companies",
        f"{filtered_df['companyname'].nunique():,}"
    )

if "location" in filtered_df.columns:

    c3.metric(
        "Locations",
        f"{filtered_df['location'].nunique():,}"
    )

if "title" in filtered_df.columns:

    c4.metric(
        "Job Titles",
        f"{filtered_df['title'].nunique():,}"
    )


st.divider()


# ---------------- JOB ROLE ANALYSIS ----------------

st.header("💼 Job Role Analysis")

if "title" in filtered_df.columns:

    role_counts = (
        filtered_df["title"]
        .dropna()
        .value_counts()
        .head(10)
        .reset_index()
    )

    role_counts.columns = [
        "Job Role",
        "Postings"
    ]

    fig = px.bar(
        role_counts,
        x="Postings",
        y="Job Role",
        orientation="h",
        title="Top 10 Job Roles",
        text="Postings"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# ---------------- LOCATION ANALYSIS ----------------

st.header("📍 Location Analysis")

if "location" in filtered_df.columns:

    location_counts = (
        filtered_df["location"]
        .dropna()
        .value_counts()
        .head(10)
        .reset_index()
    )

    location_counts.columns = [
        "Location",
        "Postings"
    ]

    fig = px.bar(
        location_counts,
        x="Location",
        y="Postings",
        title="Top 10 Job Locations"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# ---------------- SKILLS ANALYSIS ----------------

st.header("🛠️ In-Demand Skills")

if "tagsandskills" in filtered_df.columns:

    all_skills = []

    for value in filtered_df["tagsandskills"].dropna():

        skills = re.split(
            r"[,;|/\n]",
            str(value)
        )

        for skill in skills:

            skill = skill.strip()

            if skill:
                all_skills.append(skill)

    if all_skills:

        skill_counts = (
            pd.Series(all_skills)
            .value_counts()
            .head(15)
            .reset_index()
        )

        skill_counts.columns = [
            "Skill",
            "Frequency"
        ]

        fig = px.bar(
            skill_counts,
            x="Frequency",
            y="Skill",
            orientation="h",
            title="Top 15 Mentioned Skills"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:

        st.info("No skill information available.")


# ---------------- SALARY ANALYSIS ----------------

st.header("💰 Salary Insights")

salary_columns = [
    col for col in [
        "minimumsalary",
        "maximumsalary"
    ]
    if col in filtered_df.columns
]

if salary_columns:

    salary_data = filtered_df[
        salary_columns
    ].copy()

    for col in salary_columns:

        salary_data[col] = pd.to_numeric(
            salary_data[col],
            errors="coerce"
        )

    st.write(
        "Salary summary based on available dataset values."
    )

    st.dataframe(
        salary_data.describe().round(2),
        use_container_width=True
    )

    if "minimumsalary" in salary_data.columns:

        fig = px.histogram(
            salary_data,
            x="minimumsalary",
            title="Minimum Salary Distribution"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

else:

    st.info(
        "Structured salary columns are unavailable."
    )


# ---------------- EXPERIENCE ANALYSIS ----------------

st.header("🎓 Experience Requirements")

experience_columns = [
    col for col in [
        "minimumexperience",
        "maximumexperience"
    ]
    if col in filtered_df.columns
]

if experience_columns:

    experience_data = filtered_df[
        experience_columns
    ].copy()

    for col in experience_columns:

        experience_data[col] = pd.to_numeric(
            experience_data[col],
            errors="coerce"
        )

    st.dataframe(
        experience_data.describe().round(2),
        use_container_width=True
    )


# ---------------- JOB EXPLORER ----------------

st.header("🔍 Explore Job Postings")

search = st.text_input(
    "Search job title or company"
)

if search:

    mask = pd.Series(
        False,
        index=filtered_df.index
    )

    for col in [
        "title",
        "companyname"
    ]:

        if col in filtered_df.columns:

            mask |= filtered_df[col].astype(
                str
            ).str.contains(
                search,
                case=False,
                na=False
            )

    filtered_df = filtered_df[mask]


display_columns = [
    col for col in [
        "title",
        "companyname",
        "location",
        "experience",
        "salary",
        "tagsandskills"
    ]
    if col in filtered_df.columns
]

st.dataframe(
    filtered_df[display_columns].head(100),
    use_container_width=True
)


# ---------------- FOOTER ----------------

st.caption(
    "Job Market Intelligence Platform | "
    "Data-driven insights from the supplied job dataset."
)
