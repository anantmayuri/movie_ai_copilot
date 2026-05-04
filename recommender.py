"""
Live recommender utilities: data reload, popularity (cold start).
User-user collaborative filtering code lives in collaborative_filtering_STUDY.py (commented, for learning).
"""
import time
from pathlib import Path

import pandas as pd

from movie_utils import movie_row_to_card

DATA_DIR = Path(__file__).resolve().parent / "data"
RATINGS_PATH = DATA_DIR / "ratings.csv"
MOVIES_PATH = DATA_DIR / "movies.csv"

ratings = None
movies = None
movie_data = None


def reload_data():
    """Reload CSVs after new ratings are saved."""
    global ratings, movies, movie_data
    ratings = pd.read_csv(RATINGS_PATH)
    movies = pd.read_csv(MOVIES_PATH)
    movie_data = pd.merge(ratings, movies, on="movieId")


reload_data()


def append_rating(user_id: int, movie_id: int, rating_value: float) -> None:
    """Append one rating row and persist to ratings.csv."""
    rating_value = float(rating_value)
    if rating_value < 0.5 or rating_value > 5.0:
        raise ValueError("rating must be between 0.5 and 5.0")
    ts = int(time.time())
    row = pd.DataFrame(
        [{"userId": int(user_id), "movieId": int(movie_id), "rating": rating_value, "timestamp": ts}]
    )
    updated = pd.concat([ratings, row], ignore_index=True)
    updated.to_csv(RATINGS_PATH, index=False)
    reload_data()


def count_user_ratings(user_id: int) -> int:
    reload_data()
    return int((ratings["userId"] == int(user_id)).sum())


def popular_recommendations(top_n=12):
    popular = movie_data.groupby("title")["rating"].count().sort_values(ascending=False)
    return popular.head(top_n)


def movies_by_titles(titles):
    """Return metadata rows for a list of titles (exact match)."""
    m = movies.copy()
    subset = m[m["title"].isin(titles)]
    return subset


def popular_movie_rows(top_n=12):
    """Popular movies as merged rows with genres."""
    popular = popular_recommendations(top_n=top_n)
    titles = list(popular.index)
    return movies[movies["title"].isin(titles)].copy()


def cold_start_cards(top_n=12):
    """Popular titles as UI cards (no personalization)."""
    popular = popular_recommendations(top_n=top_n)
    rows_out = []
    for title, cnt in popular.items():
        row = movies.loc[movies["title"] == title].iloc[0]
        card = movie_row_to_card(row)
        card["rating_count"] = int(cnt)
        rows_out.append(card)
    return rows_out


def browse_to_rate(user_id: int, top_n=24):
    """Popular movies the user has not rated yet (for onboarding)."""
    reload_data()
    uid = int(user_id)
    rated_ids = set(ratings.loc[ratings["userId"] == uid, "movieId"].astype(int))
    popular_ids = (
        movie_data.groupby("movieId")["rating"]
        .count()
        .sort_values(ascending=False)
        .head(80)
        .index.astype(int)
        .tolist()
    )
    rows_out = []
    for mid in popular_ids:
        if mid in rated_ids:
            continue
        row = movies.loc[movies["movieId"] == mid].iloc[0]
        card = movie_row_to_card(row)
        rows_out.append(card)
        if len(rows_out) >= top_n:
            break
    return rows_out
