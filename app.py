
import streamlit as st
import pandas as pd
import plotly.express as px
import requests

from io import BytesIO

# --------------------------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Job Market Intelligence | India",
    page_icon="🇮🇳",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --------------------------------------------------
# 2. CUSTOM DARK THEME
# --------------------------------------------------

st.markdown("""
<style>

.stApp {
    background-color: #0B1120;
    color: #F1F5F9;
}

[data-testid="stSidebar"] {
    background-color: #111C31;
    border-right: 1px solid #263650;
}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #FFFFFF;
}

.main-title {
    font-size: 34px;
    font-weight: 800;
    color: #FFFFFF;
    margin-bottom: 5px;
}

.subtitle {
    color: #94A3B8;
    font-size: 15px;
    margin-bottom: 25px;
}

.section-title {
    font-size: 23px;
    font-weight: 700;
    color: #FFFFFF;
    margin-top: 15px;
    margin-bottom: 15px;
}

.metric-card {
    background: linear-gradient(135deg, #172943, #1D3555);
    padding: 20px;
    border-radius: 14px;
    border: 1px solid #294765;
}

.metric-label {
    color: #A8BBD2;
    font-size: 14px;
}

.metric-value {
    color: #FFFFFF;
    font-size: 27px;
    font-weight: 800;
    margin-top: 8px;
}

div[data-testid="stMetric"] {
    background: linear-gradient(135deg, #172943, #1D3555);
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #294765;
}

div[data-testid="stMetricLabel"] {
    color: #A8BBD2;
}

div[data-testid="stMetricValue"] {
    color: #FFFFFF;
}

.stSelectbox label,
.stMultiSelect label,
.stTextInput label {
    color: #DCE6F3 !important;
}

hr {
    border-color: #263650;
}

</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# 3. DATASET CONNECTION
# --------------------------------------------------

FILE_ID = "10FOb8h3eJlRQc_pnjcTlyveE5n8-WmHi"

@st.cache_data(ttl=3600, show_spinner=False)
def load_data():

    url = (
        f"https://docs.google.com/spreadsheets/d/"
        f"{FILE_ID}/export?format=xlsx"
    )

    response = requests.get(url, timeout=600)
    response.raise_for_status()

    # Google Drive endpoint returns CSV content
    df = pd.read_csv(
        BytesIO(response.content),
        low_memory=False
    )

    df.columns = df.columns.str.strip()

    # Convert numeric columns
    numeric_columns = [
        "minimumsalary",
        "maximumsalary",
        "minimumexperience",
        "maximumexperience",
        "reviewscount",
        "aggregaterating"
    ]

    for col in numeric_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(
                df[col], errors="coerce"
            )

    return df


with st.spinner("Loading Indian job market dataset..."):
    try:
        data = load_data()

    except Exception as e:
        st.error("Unable to load the dataset.")
        st.exception(e)
        st.stop()


# --------------------------------------------------
# 4. COMMON DATA PREPARATION
# --------------------------------------------------

required_columns = [
    "title", "companyname", "location",
    "tagsandskills", "experience", "salary",
    "minimumsalary", "maximumsalary",
    "minimumexperience", "maximumexperience",
    "jobdescription"
]

missing_columns = [
    col for col in required_columns
    if col not in data.columns
]

if missing_columns:
    st.error(f"Missing dataset columns: {missing_columns}")
    st.stop()

df = data.copy()

for col in [
    "title", "companyname", "location",
    "tagsandskills", "experience", "salary",
    "jobdescription"
]:
    df[col] = df[col].fillna("").astype(str).str.strip()

# Average salary in INR, where valid
df["average_salary"] = (
    df["minimumsalary"] + df["maximumsalary"]
) / 2

df.loc[
    (df["minimumsalary"] <= 0) |
    (df["maximumsalary"] <= 0),
    "average_salary"
] = None

# Skills extraction
all_skills = (
    df["tagsandskills"]
    .replace("", pd.NA)
    .dropna()
    .str.split(r"[,;|/\n]")
    .explode()
    .str.strip()
)

all_skills = all_skills[
    all_skills.notna() & (all_skills != "")
]

# --------------------------------------------------
# 5. SIDEBAR NAVIGATION
# --------------------------------------------------

with st.sidebar:

    st.markdown("# 🇮🇳 JMI")
    st.caption("JOB MARKET INTELLIGENCE")

    st.divider()

    st.markdown("### NAVIGATION")

    page = st.selectbox(
        "Choose a section",
        [
            "Overview",
            "Job Market Analysis",
            "Skills Intelligence",
            "Salary Insights",
            "Job Explorer"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    st.markdown("### DATASET INFORMATION")

    st.write(f"📊 {len(df):,} Job Records")
    st.write(f"🏢 {df['companyname'].nunique():,} Companies")
    st.write(f"📍 {df['location'].nunique():,} Locations")

    st.divider()

    st.caption("Built with Python, Pandas, Streamlit and Plotly")


# --------------------------------------------------
# 6. GLOBAL FILTERS
# --------------------------------------------------

st.sidebar.markdown("### FILTERS")

location_options = sorted(
    [x for x in df["location"].unique() if x]
)

selected_locations = st.sidebar.multiselect(
    "Filter by location",
    location_options
)

experience_options = sorted(
    [x for x in df["experience"].unique() if x]
)

selected_experience = st.sidebar.multiselect(
    "Filter by experience",
    experience_options
)

filtered_df = df.copy()

if selected_locations:
    filtered_df = filtered_df[
        filtered_df["location"].isin(selected_locations)
    ]

if selected_experience:
    filtered_df = filtered_df[
        filtered_df["experience"].isin(selected_experience)
    ]


# --------------------------------------------------
# 7. REUSABLE KPI FUNCTION
# --------------------------------------------------

def show_kpis(frame):

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Total Job Postings",
        f"{len(frame):,}"
    )

    c2.metric(
        "Companies Hiring",
        f"{frame['companyname'].replace('', pd.NA).nunique():,}"
    )

    c3.metric(
        "Job Locations",
        f"{frame['location'].replace('', pd.NA).nunique():,}"
    )

    c4.metric(
        "Unique Job Roles",
        f"{frame['title'].replace('', pd.NA).nunique():,}"
    )


# --------------------------------------------------
# 8. REUSABLE CHART STYLE
# --------------------------------------------------

def style_chart(fig):

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#111C31",
        plot_bgcolor="#111C31",
        font=dict(color="#E2E8F0"),
        margin=dict(l=20, r=20, t=50, b=20),
        title_font_size=18
    )

    return fig


# --------------------------------------------------
# 9. PAGE 1 - OVERVIEW
# --------------------------------------------------

if page == "Overview":

    st.markdown(
        '<div class="main-title">India Job Market Overview 🇮🇳</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Understand employment trends, '
        'hiring patterns and opportunities across India.</div>',
        unsafe_allow_html=True
    )

    show_kpis(filtered_df)

    st.divider()

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("### Top Job Roles")

        roles = (
            filtered_df["title"]
            .replace("", pd.NA)
            .dropna()
            .value_counts()
            .head(10)
            .reset_index()
        )

        roles.columns = ["Job Role", "Postings"]

        fig = px.bar(
            roles,
            x="Postings",
            y="Job Role",
            orientation="h",
            color="Postings",
            color_continuous_scale="Blues"
        )

        fig.update_yaxes(autorange="reversed")

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    with col2:

        st.markdown("### Top Hiring Locations")

        locations = (
            filtered_df["location"]
            .replace("", pd.NA)
            .dropna()
            .value_counts()
            .head(10)
            .reset_index()
        )

        locations.columns = ["Location", "Postings"]

        fig = px.bar(
            locations,
            x="Postings",
            y="Location",
            orientation="h",
            color="Postings",
            color_continuous_scale="Teal"
        )

        fig.update_yaxes(autorange="reversed")

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    st.markdown("### Experience Distribution")

    exp = (
        filtered_df["experience"]
        .replace("", pd.NA)
        .dropna()
        .value_counts()
        .head(10)
        .reset_index()
    )

    exp.columns = ["Experience", "Postings"]

    fig = px.pie(
        exp,
        names="Experience",
        values="Postings",
        hole=0.5
    )

    st.plotly_chart(
        style_chart(fig),
        use_container_width=True
    )


# --------------------------------------------------
# 10. PAGE 2 - JOB MARKET ANALYSIS
# --------------------------------------------------

elif page == "Job Market Analysis":

    st.markdown(
        '<div class="main-title">Job Market Analysis</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Explore hiring demand, '
        'companies and experience requirements.</div>',
        unsafe_allow_html=True
    )

    show_kpis(filtered_df)

    st.divider()

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("### Company-wise Hiring")

        companies = (
            filtered_df["companyname"]
            .replace("", pd.NA)
            .dropna()
            .value_counts()
            .head(10)
            .reset_index()
        )

        companies.columns = ["Company", "Postings"]

        fig = px.bar(
            companies,
            x="Postings",
            y="Company",
            orientation="h",
            color="Postings",
            color_continuous_scale="Blues"
        )

        fig.update_yaxes(autorange="reversed")

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    with col2:

        st.markdown("### Experience Requirements")

        exp = (
            filtered_df["experience"]
            .replace("", pd.NA)
            .dropna()
            .value_counts()
            .head(12)
            .reset_index()
        )

        exp.columns = ["Experience", "Postings"]

        fig = px.bar(
            exp,
            x="Experience",
            y="Postings",
            color="Postings",
            color_continuous_scale="Teal"
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    st.markdown("### Job Postings by Location")

    loc = (
        filtered_df["location"]
        .replace("", pd.NA)
        .dropna()
        .value_counts()
        .head(20)
        .reset_index()
    )

    loc.columns = ["Location", "Postings"]

    fig = px.bar(
        loc,
        x="Location",
        y="Postings",
        color="Postings",
        color_continuous_scale="Blues"
    )

    st.plotly_chart(
        style_chart(fig),
        use_container_width=True
    )


# --------------------------------------------------
# 11. PAGE 3 - SKILLS INTELLIGENCE
# --------------------------------------------------

elif page == "Skills Intelligence":

    st.markdown(
        '<div class="main-title">Skills Intelligence</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Discover the skills employers '
        'mention most frequently.</div>',
        unsafe_allow_html=True
    )

    show_kpis(filtered_df)

    st.divider()

    skills = (
        filtered_df["tagsandskills"]
        .replace("", pd.NA)
        .dropna()
        .str.split(r"[,;|/\n]")
        .explode()
        .str.strip()
    )

    skills = skills[
        skills.notna() & (skills != "")
    ]

    top_skills = (
        skills.value_counts()
        .head(20)
        .reset_index()
    )

    top_skills.columns = ["Skill", "Mentions"]

    st.markdown("### Most Demanded Skills")

    fig = px.bar(
        top_skills,
        x="Mentions",
        y="Skill",
        orientation="h",
        color="Mentions",
        color_continuous_scale="Blues"
    )

    fig.update_yaxes(autorange="reversed")

    st.plotly_chart(
        style_chart(fig),
        use_container_width=True
    )

    st.markdown("### Explore Skills by Job Role")

    available_roles = sorted(
        [x for x in filtered_df["title"].unique() if x]
    )

    selected_role = st.selectbox(
        "Choose a job role",
        available_roles
    )

    role_data = filtered_df[
        filtered_df["title"] == selected_role
    ]

    role_skills = (
        role_data["tagsandskills"]
        .replace("", pd.NA)
        .dropna()
        .str.split(r"[,;|/\n]")
        .explode()
        .str.strip()
    )

    role_skills = role_skills[
        role_skills.notna() & (role_skills != "")
    ]

    role_top = (
        role_skills.value_counts()
        .head(15)
        .reset_index()
    )

    role_top.columns = ["Skill", "Mentions"]

    if not role_top.empty:

        fig = px.bar(
            role_top,
            x="Skill",
            y="Mentions",
            color="Mentions",
            color_continuous_scale="Teal"
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    else:
        st.info("No skill information available for this role.")


# --------------------------------------------------
# 12. PAGE 4 - SALARY INSIGHTS
# --------------------------------------------------

elif page == "Salary Insights":

    st.markdown(
        '<div class="main-title">Salary Insights</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Explore salary distributions '
        'and compare compensation across opportunities.</div>',
        unsafe_allow_html=True
    )

    salary_df = filtered_df[
        filtered_df["average_salary"].notna()
    ].copy()

    salary_df = salary_df[
        salary_df["average_salary"] > 0
    ]

    if salary_df.empty:

        st.warning("No valid salary records are available after filtering.")

    else:

        avg_salary = salary_df["average_salary"].mean()
        median_salary = salary_df["average_salary"].median()

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Jobs with Salary Data",
            f"{len(salary_df):,}"
        )

        c2.metric(
            "Average Salary",
            f"₹{avg_salary:,.0f}"
        )

        c3.metric(
            "Median Salary",
            f"₹{median_salary:,.0f}"
        )

        st.caption(
            "Salary figures are approximate annual INR values derived "
            "from the dataset's minimum and maximum salary fields."
        )

        st.divider()

        st.markdown("### Salary Distribution")

        fig = px.histogram(
            salary_df,
            x="average_salary",
            nbins=30,
            color_discrete_sequence=["#38BDF8"]
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

        st.markdown("### Salary by Job Role")

        role_salary = (
            salary_df.groupby("title")["average_salary"]
            .median()
            .sort_values(ascending=False)
            .head(15)
            .reset_index()
        )

        role_salary.columns = ["Job Role", "Median Salary"]

        fig = px.bar(
            role_salary,
            x="Median Salary",
            y="Job Role",
            orientation="h",
            color="Median Salary",
            color_continuous_scale="Teal"
        )

        fig.update_yaxes(autorange="reversed")

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

        st.markdown("### Salary vs Experience")

        fig = px.scatter(
            salary_df.dropna(subset=["minimumexperience"]),
            x="minimumexperience",
            y="average_salary",
            hover_data=["title", "location"],
            opacity=0.6
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )


# --------------------------------------------------
# 13. PAGE 5 - JOB EXPLORER
# --------------------------------------------------

elif page == "Job Explorer":

    st.markdown(
        '<div class="main-title">Job Explorer 🔎</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Search and explore job '
        'opportunities across India.</div>',
        unsafe_allow_html=True
    )

    search = st.text_input(
        "Search job title, company or skill",
        placeholder="Example: Python, Data Analyst, Infosys..."
    )

    explorer_df = filtered_df.copy()

    if search:

        search_mask = (
            explorer_df["title"].str.contains(
                search, case=False, na=False
            )
            |
            explorer_df["companyname"].str.contains(
                search, case=False, na=False
            )
            |
            explorer_df["tagsandskills"].str.contains(
                search, case=False, na=False
            )
        )

        explorer_df = explorer_df[search_mask]

    st.markdown(
        f"### {len(explorer_df):,} matching job opportunities"
    )

    display_columns = [
        "title",
        "companyname",
        "location",
        "experience",
        "salary"
    ]

    st.dataframe(
        explorer_df[display_columns].head(100),
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Showing up to 100 matching records. "
        "Use the search and sidebar filters to narrow results."
    )

    st.divider()

    st.markdown("### Job Description Details")

    if not explorer_df.empty:

        job_choices = explorer_df.head(100)

        selected_index = st.selectbox(
            "Choose a job",
            job_choices.index,
            format_func=lambda i: (
                str(explorer_df.loc[i, "title"])
                + " — "
                + str(explorer_df.loc[i, "companyname"])
            )
        )

        job = explorer_df.loc[selected_index]

        st.markdown(f"#### {job['title']}")

        st.write("**Company:**", job["companyname"])
        st.write("**Location:**", job["location"])
        st.write("**Experience:**", job["experience"])
        st.write("**Salary:**", job["salary"])
        st.write("**Required Skills:**", job["tagsandskills"])

        with st.expander("View full job description"):

            st.write(
                job["jobdescription"]
                if job["jobdescription"]
                else "No description available."
            )

    else:
        st.info("No matching jobs found. Try another search.")


# --------------------------------------------------
# 14. FOOTER
# --------------------------------------------------

st.divider()

st.markdown(
    """
    <div style="text-align:center; color:#94A3B8; padding:15px;">
        Job Market Intelligence Platform 🇮🇳
        <br>
        Built with Python | Pandas | Streamlit | Plotly
    </div>
    """,
    unsafe_allow_html=True
)
