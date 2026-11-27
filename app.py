import streamlit as st
import pandas as pd
import joblib
import requests
from pathlib import Path

# 1. PAGE CONFIGURATION

st.set_page_config(
    page_title="Tamil Cinema Hub",
    page_icon="🎬",
    layout="wide"
)

# 2. LOAD MODELS

movies = joblib.load("movie_data.pkl").reset_index(drop=True)
knn_model = joblib.load("knn_model.pkl")
tfidf_matrix = joblib.load("tfidf_matrix.pkl")

POSTER_FOLDER = Path("dataset/posters")
TMDB_API_KEY = st.secrets["TMDB_API_KEY"]

poster_files = {
    "Jana Nayagan": "Jana_Nayagan.jpg",
    "Beast": "Beast.jpg",
    "Retro": "Retro.jpg"
}

# 3. HELPER FUNCTION

def show_value(value):
    if pd.isna(value) or str(value).strip() == "":
        return "Not Available"
    return value


def show_number(value, suffix=""):
    if pd.isna(value) or float(value) == 0:
        return "Not Available"
    return f"{value}{suffix}"


# 4. POSTER FUNCTION

def get_movie_poster(movie_name):

    url = "https://api.themoviedb.org/3/search/movie"

    params = {
        "api_key": TMDB_API_KEY,
        "query": movie_name,
        "language": "ta-IN",
        "include_adult": False
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        results = response.json().get("results", [])

        tamil_movies = [
            movie for movie in results
            if movie.get("original_language") == "ta"
        ]

        if not tamil_movies:
            return None

        movie_id = tamil_movies[0]["id"]

        image_url = (
            f"https://api.themoviedb.org/3/movie/"
            f"{movie_id}/images"
        )

        image_params = {
            "api_key": TMDB_API_KEY,
            "include_image_language": "ta,null"
        }

        image_response = requests.get(
            image_url,
            params=image_params,
            timeout=10
        )

        posters = image_response.json().get("posters", [])

        if posters:
            return (
                "https://image.tmdb.org/t/p/w500"
                + posters[0]["file_path"]
            )

    except requests.RequestException:
        pass

    return None
def get_movie_business(movie_name, release_year):

    url = "https://api.themoviedb.org/3/search/movie"

    params = {
        "api_key": TMDB_API_KEY,
        "query": movie_name,
        "language": "en-US",
        "year": int(release_year)
    }

    try:
        response = requests.get(
            url,
            params=params,
            timeout=10
        )

        results = response.json().get("results", [])

        if not results:
            return None

        tamil_movies = [
            movie for movie in results
            if movie.get("original_language") == "ta"
        ]

        if not tamil_movies:
            return None

        movie_id = tamil_movies[0]["id"]

        details_url = (
            f"https://api.themoviedb.org/3/movie/{movie_id}"
        )

        details_response = requests.get(
            details_url,
            params={"api_key": TMDB_API_KEY},
            timeout=10
        )

        return details_response.json()

    except (requests.RequestException, ValueError, TypeError):
        return None


def show_poster(movie_name, width=220):

    filename = poster_files.get(movie_name)

    if filename:
        path = POSTER_FOLDER / filename

        if path.exists():
            st.image(str(path), width=width)
            return

    poster_url = get_movie_poster(movie_name)

    if poster_url:
        st.image(poster_url, width=width)
    else:
        st.info("Poster Not Available")


# 5. RECOMMENDATION FUNCTION

def recommend(movie_name):

    movie_index = movies[
        movies["Title"] == movie_name
    ].index[0]

    distances, indices = knn_model.kneighbors(
        tfidf_matrix[movie_index],
        n_neighbors=6
    )

    return [
        movies.iloc[index]
        for index in indices[0][1:6]
    ]


# 6. BUSINESS DETAILS

def show_business_details(movie):

    budget = movie["Budget_Crores"]
    revenue = movie["Revenue_Crores"]

    # Fetch from TMDB if dataset values are missing
    if (
        pd.isna(budget) or budget == 0
        or pd.isna(revenue) or revenue == 0
    ):

        tmdb_data = get_movie_business(
            movie["Title"],
            movie["Release_Year"]
        )

        if tmdb_data:

            if pd.isna(budget) or budget == 0:
                budget = tmdb_data.get("budget", 0)

            if pd.isna(revenue) or revenue == 0:
                revenue = tmdb_data.get("revenue", 0)

            st.caption("TMDB values are shown in USD ($).")

        else:
            st.caption("Some business details are unavailable.")

    st.markdown("### 💰 Business Overview")

    col1, col2 = st.columns(2)

    with col1:
        with st.container(border=True):
            st.caption("MOVIE BUDGET")
            st.subheader(show_number(budget))

    with col2:
        with st.container(border=True):
            st.caption("REVENUE")
            st.subheader(show_number(revenue))

    if (
        pd.notna(budget) and pd.notna(revenue)
        and budget > 0 and revenue > 0
    ):

        difference = revenue - budget

        st.metric(
            "Revenue - Budget (Not Actual Profit)",
            f"${difference:,.0f}",
            delta=f"{(difference / budget) * 100:.1f}%"
        )

    else:
        st.write("Revenue - Budget: Not Available")

# 7. PREMIUM DARK THEME

st.markdown("""
<style>

.stApp {
    background: linear-gradient(135deg, #080808, #191919);
    color: white;
}

h1, h2, h3 {
    color: #f5c542 !important;
}

p, label {
    color: #eeeeee;
}

.stButton > button {
    background: #d4a017;
    color: black;
    border-radius: 10px;
    border: none;
    padding: 12px 25px;
    font-weight: bold;
}

.stButton > button:hover {
    background: #ffcf40;
    color: black;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    border: 1px solid #48402c;
    border-radius: 12px;
    background: #171717;
}

</style>
""", unsafe_allow_html=True)


# 8. HEADER

st.title("🎬 TAMIL CINEMA HUB")

st.caption(
    "Discover Tamil Movies | Smart Recommendations | Movie Insights"
)

st.divider()


# 9. MOVIE SEARCH

movie_list = sorted(
    movies["Title"].dropna().unique().tolist()
)

selected_movie = st.selectbox(
    "🔍 Search Your Favourite Tamil Movie",
    movie_list
)

selected_details = movies[
    movies["Title"] == selected_movie
].iloc[0]


# 10. SELECTED MOVIE

st.markdown("## 🎥 Selected Movie")

poster_col, title_col = st.columns([1, 2])

with poster_col:
    show_poster(selected_movie, 250)

with title_col:

    st.title(selected_details["Title"])

    st.caption(
        f"{show_value(selected_details['Release_Year'])}"
    )

    st.markdown("### 🎭 Genre")

    st.write(
        show_value(selected_details["Genres"])
    )

st.divider()


# 11. SHORT STORY

st.markdown("## 📖 Movie Information")

with st.container(border=True):

    st.markdown("### Short Story")

    st.write(
        show_value(selected_details["Overview"])
    )


# 12. MOVIE DETAILS

st.markdown("### 🎬 Movie Details")

col1, col2 = st.columns(2)

with col1:

    with st.container(border=True):
        st.caption("DIRECTOR")
        st.write(show_value(selected_details["Director"]))

    with st.container(border=True):
        st.caption("RELEASE YEAR")
        st.write(show_value(selected_details["Release_Year"]))

with col2:

    with st.container(border=True):
        st.caption("CAST")
        st.write(show_value(selected_details["Cast"]))

    with st.container(border=True):
        st.caption("RATING")
        st.write(
            show_number(
                selected_details["Vote_Average"],
                " / 10"
            )
        )

st.divider()


# 13. BUSINESS DETAILS

def show_business_details(movie):

    st.markdown("### 💰 Business Overview")

    budget = movie["Budget_Crores"]
    revenue = movie["Revenue_Crores"]

    col1, col2 = st.columns(2)

    with col1:
        with st.container(border=True):
            st.caption("BUDGET (CRORES)")
            st.subheader(
                show_number(budget, " Crores")
            )

    with col2:
        with st.container(border=True):
            st.caption("REVENUE (CRORES)")
            st.subheader(
                show_number(revenue, " Crores")
            )

    # TMDB fallback for missing values
    if (
        pd.isna(budget) or budget == 0
        or pd.isna(revenue) or revenue == 0
    ):

        tmdb_data = get_movie_business(
            movie["Title"],
            movie["Release_Year"]
        )

        if tmdb_data:

            st.markdown("**Additional TMDB Information (USD)**")

            tmdb_budget = tmdb_data.get("budget", 0)
            tmdb_revenue = tmdb_data.get("revenue", 0)

            st.write(
                "TMDB Budget:",
                show_number(tmdb_budget, " USD")
            )

            st.write(
                "TMDB Revenue:",
                show_number(tmdb_revenue, " USD")
            )

        else:
            st.caption("TMDB business details unavailable.")

    st.write(
        "Profit/Loss:",
        show_value(movie["Profit_Local_Currency"])
    )

    st.write(
        "ROI:",
        show_number(movie["ROI_Percent"], "%")
    )


# 14. RECOMMENDATION BUTTON

if st.button(
    "✨ Recommend Similar Movies",
    use_container_width=True
):

    results = recommend(selected_movie)

    st.markdown("## 🍿 Recommended Movies")

    for i, movie in enumerate(results):

        with st.container(border=True):

            st.markdown(
                f"### {i + 1}. {movie['Title']}"
            )

            image_col, info_col = st.columns([1, 2])

            with image_col:
                show_poster(movie["Title"], 180)

            with info_col:

                st.markdown("**Genre**")

                st.write(
                    show_value(movie["Genres"])
                )

                st.write(
                    "**Release Year:**",
                    show_value(movie["Release_Year"])
                )

                st.write(
                    "**Director:**",
                    show_value(movie["Director"])
                )

                st.write(
                    "**Cast:**",
                    show_value(movie["Cast"])
                )

                st.write(
                    "**Rating:**",
                    show_number(
                        movie["Vote_Average"],
                        " / 10"
                    )
                )

            with st.expander(
                "📖 Read Story & Business Details"
            ):

                st.markdown("**Short Story**")

                st.write(
                    show_value(movie["Overview"])
                )

                show_business_details(movie)