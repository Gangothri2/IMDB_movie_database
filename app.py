import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
from streamlit_extras.metric_cards import style_metric_cards
from st_aggrid import AgGrid, GridOptionsBuilder, JsCode
from streamlit_lottie import st_lottie
import json

# ----------------- PAGE CONFIG ----------------- #
st.set_page_config(
    page_title="🎬 IMDb Ratings Dashboard",
    layout="wide",
    page_icon="🎥",
    initial_sidebar_state="expanded"
)

# ----------------- CUSTOM CSS ----------------- #
st.markdown("""
<style>
.stApp {
    background: linear-gradient(to right, #e0eafc, #cfdef3);
    font-family: 'Roboto', sans-serif;
}
.ag-theme-streamlit .ag-cell {
    font-size: 16px;
    padding: 10px;
}
.big-title {
    font-size: 36px !important;
    font-weight: 700;
    color: #2c3e50;
    text-shadow: 1px 1px 2px #bdc3c7;
}
.section-header {
    font-size: 24px !important;
    font-weight: 600;
    color: #2980b9;
    margin-top: 20px;
    margin-bottom: 10px;
}
.metric-card {
    background-color: #ffffff;
    border-radius: 8px;
    padding: 20px;
    box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
}
</style>
""", unsafe_allow_html=True)

# ----------------- LOTTIE ANIMATION ----------------- #
def load_lottiefile(filepath: str):
    with open(filepath, "r") as f:
        return json.load(f)

# Load Lottie animation
try:
    lottie_animation = load_lottiefile("assets/movie.json")
except:
    lottie_animation = None

# ----------------- DATABASE ----------------- #
conn = sqlite3.connect("db/imdb.db")

year_query = pd.read_sql("SELECT MIN(release_year) AS min_year, MAX(release_year) AS max_year FROM movies", conn)
year_min = int(year_query["min_year"].iloc[0])
year_max = int(year_query["max_year"].iloc[0])

genres_df = pd.read_sql("SELECT DISTINCT genre_name FROM genres ORDER BY genre_name", conn)
genre_options = ["All"] + genres_df['genre_name'].tolist()

# ----------------- SIDEBAR ----------------- #
with st.sidebar:
    st.markdown("## 🎛️ **Dynamic Filters**")
    selected_genre = st.selectbox("🎭 Select Genre", genre_options)
    year_range = st.slider("📆 Release Year Range", year_min, year_max, (2000, 2020))
    st.markdown("---")
    st.success("✅ Database Connected!")
    st.caption("📊 IMDb data | 🎨 Interactive Dashboard")

# ----------------- QUERY ----------------- #
query = f"""
    SELECT m.title, m.release_year, m.average_rating, m.numVotes, m.runtime_minutes
    FROM movies m
    JOIN genres g ON m.movie_id = g.movie_id
    WHERE m.release_year BETWEEN {year_range[0]} AND {year_range[1]}
"""
if selected_genre != "All":
    query += f" AND g.genre_name = '{selected_genre}'"
query += " ORDER BY m.average_rating DESC LIMIT 100"

df = pd.read_sql_query(query, conn)
df['runtime_minutes'] = pd.to_numeric(df['runtime_minutes'], errors='coerce')

# ----------------- HEADER WITH ANIMATION ----------------- #
colA, colB = st.columns([3, 1])
with colA:
    st.markdown("<div class='big-title'>🎬 IMDb Movie Ratings Dashboard</div>", unsafe_allow_html=True)
    st.markdown("> Explore top-rated movies dynamically with lively filters & visuals.")
with colB:
    if lottie_animation:
        st_lottie(lottie_animation, speed=1, height=150, key="animation")

# ----------------- METRICS ----------------- #
if not df.empty:
    avg_rating = round(df['average_rating'].mean(), 2)
    avg_runtime = round(df['runtime_minutes'].mean(skipna=True), 0)
    total_votes = int(df['numVotes'].sum())
else:
    avg_rating = avg_runtime = total_votes = 0

m1, m2, m3 = st.columns(3)
with m1:
    st.markdown(f"<div class='metric-card'><h3>⭐ Average Rating</h3><h2>{avg_rating}</h2></div>", unsafe_allow_html=True)
with m2:
    st.markdown(f"<div class='metric-card'><h3>⏱️ Avg. Runtime</h3><h2>{avg_runtime} mins</h2></div>", unsafe_allow_html=True)
with m3:
    st.markdown(f"<div class='metric-card'><h3>🗳️ Total Votes</h3><h2>{total_votes:,}</h2></div>", unsafe_allow_html=True)

# ----------------- TABS ----------------- #
tab1, tab2 = st.tabs(["📄 **Movie Table**", "📊 **Visual Insights**"])

with tab1:
    st.markdown("<div class='section-header'>🎞️ Top Movies (Interactive Table)</div>", unsafe_allow_html=True)

    df_display = df.copy()
    df_display["Votes"] = df_display["numVotes"].apply(lambda x: f"{int(x):,}")
    df_display["Runtime (min)"] = df_display["runtime_minutes"].apply(lambda x: f"{int(x):,}" if pd.notnull(x) else "N/A")
    df_display.rename(columns={
        "title": "Title",
        "release_year": "Year",
        "average_rating": "Rating"
    }, inplace=True)

    gb = GridOptionsBuilder.from_dataframe(df_display[["Title", "Year", "Rating", "Votes", "Runtime (min)"]])
    gb.configure_pagination()
    gb.configure_default_column(editable=False, groupable=True)
    gb.configure_column("Rating", cellStyle=JsCode("""
        function(params) {
            if (params.value >= 8.5) {
                return {backgroundColor: '#ffd54f', fontWeight: 'bold', color: 'black'};
            }
            return {};
        }
    """))
    gridOptions = gb.build()

    AgGrid(
        df_display,
        gridOptions=gridOptions,
        enable_enterprise_modules=False,
        allow_unsafe_jscode=True,
        theme="streamlit",
        height=500,
        fit_columns_on_grid_load=True
    )

with tab2:
    if not df.empty:
        st.markdown("<div class='section-header'>📊 Visual Insights</div>", unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            fig1 = px.histogram(df, x="release_year", nbins=20,
                                title="🎬 Movies by Year",
                                color_discrete_sequence=["#636EFA"])
            st.plotly_chart(fig1, use_container_width=True)

            fig3 = px.box(df, y="average_rating", title="⭐ Rating Distribution",
                          color_discrete_sequence=["#EF553B"])
            st.plotly_chart(fig3, use_container_width=True)

        with c2:
            fig2 = px.scatter(
                df, x="runtime_minutes", y="average_rating",
                size="numVotes", color="average_rating", hover_name="title",
                title="⏱️ Runtime vs Rating", color_continuous_scale="Viridis"
            )
            st.plotly_chart(fig2, use_container_width=True)

            fig4 = px.scatter(
                df, x="release_year", y="average_rating",
                size="numVotes", color="numVotes", hover_name="title",
                title="📆 Rating Over Years", color_continuous_scale="Plasma"
            )
            st.plotly_chart(fig4, use_container_width=True)
    else:
        st.warning("⚠️ No data for the selected filters.")

# ----------------- FOOTER ----------------- #
st.markdown("""
<hr style='margin-top:30px;margin-bottom:10px;'>
<center>🌐 Created by Gangothri | 🚀 Lively IMDb Dashboard | Built with Streamlit 🎨</center>
""", unsafe_allow_html=True)
