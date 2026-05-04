"""
SVD recommender (Surprise): load from disk when fresh, else train on ratings.csv.
Periodic retraining writes models/svd_surprise.pkl (see retrain_pipeline.py).
"""
import json
import pickle
from pathlib import Path

import pandas as pd
from surprise import Dataset, Reader, SVD

from config import META_PATH, MODEL_PATH
from movie_utils import movie_row_to_card

_model = None
_data_df = None
_movies = None
_all_items = None


def _clear_disk_artifacts():
    """Remove saved model so the next load must refit (data changed)."""
    for p in (MODEL_PATH, META_PATH):
        try:
            if Path(p).exists():
                Path(p).unlink()
        except OSError:
            pass


def invalidate_svd(clear_disk: bool = False):
    """
    Forget cached in-memory model.
    If clear_disk=True (e.g. after a new user rating), delete pickle so next load retrains.
    """
    global _model, _data_df, _movies, _all_items
    _model = None
    _data_df = None
    _movies = None
    _all_items = None
    if clear_disk:
        _clear_disk_artifacts()


def _meta_matches_rows(n_rows: int) -> bool:
    if not META_PATH.exists():
        return False
    try:
        meta = json.loads(META_PATH.read_text(encoding="utf-8"))
        return int(meta.get("n_ratings", -1)) == int(n_rows)
    except (json.JSONDecodeError, OSError, TypeError, ValueError):
        return False


def _try_load_pickle():
    if not MODEL_PATH.exists() or not _meta_matches_rows(len(pd.read_csv("data/ratings.csv"))):
        return None
    try:
        with open(MODEL_PATH, "rb") as f:
            return pickle.load(f)
    except (OSError, pickle.UnpicklingError):
        return None


def _train_and_set_globals():
    global _model, _data_df, _movies, _all_items
    ratings = pd.read_csv("data/ratings.csv")
    movies = pd.read_csv("data/movies.csv")
    data_df = ratings[["userId", "movieId", "rating"]].copy()
    data_df.columns = ["user", "item", "rating"]

    reader = Reader(rating_scale=(0.5, 5.0))
    data = Dataset.load_from_df(data_df, reader)
    trainset = data.build_full_trainset()

    model = SVD(
        n_factors=20,
        n_epochs=20,
        lr_all=0.005,
        reg_all=0.02,
        random_state=42,
    )
    model.fit(trainset)

    _model = model
    _data_df = data_df
    _movies = movies
    _all_items = data_df["item"].unique()

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model, f)
    META_PATH.write_text(
        json.dumps(
            {
                "n_ratings": len(ratings),
                "source": "inline_train",
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return model


def load_svd(force: bool = False):
    """Load cached RAM → else pickle if row-count matches → else train."""
    global _model, _data_df, _movies, _all_items
    if force:
        invalidate_svd()
    if _model is not None:
        return _model

    ratings = pd.read_csv("data/ratings.csv")
    movies = pd.read_csv("data/movies.csv")
    data_df = ratings[["userId", "movieId", "rating"]].copy()
    data_df.columns = ["user", "item", "rating"]
    n_rows = len(ratings)

    loaded = _try_load_pickle()
    if loaded is not None:
        _model = loaded
        _data_df = data_df
        _movies = movies
        _all_items = data_df["item"].unique()
        return _model

    _model = None
    _data_df = data_df
    _movies = movies
    _all_items = data_df["item"].unique()
    return _train_and_set_globals()


def recommend_svd(user_id: int, top_n: int = 10):
    """Return list of (title, predicted_rating)."""
    load_svd()
    uid = int(user_id)
    rated = set(_data_df.loc[_data_df["user"] == uid, "item"])
    id_to_title = _movies.set_index("movieId")["title"].to_dict()

    candidates = []
    for movie_id in _all_items:
        if movie_id in rated:
            continue
        pred = _model.predict(uid, movie_id)
        candidates.append((movie_id, float(pred.est)))

    candidates.sort(key=lambda x: x[1], reverse=True)
    top = candidates[:top_n]
    return [(id_to_title.get(mid, str(mid)), score) for mid, score in top]


def recommend_svd_cards(user_id: int, top_n: int = 12):
    """Same as recommend_svd but dicts with year/genres for the UI."""
    pairs_mid = []
    load_svd()
    uid = int(user_id)
    rated = set(_data_df.loc[_data_df["user"] == uid, "item"])
    for movie_id in _all_items:
        if movie_id in rated:
            continue
        pred = _model.predict(uid, movie_id)
        pairs_mid.append((movie_id, float(pred.est)))
    pairs_mid.sort(key=lambda x: x[1], reverse=True)
    rows_out = []
    for mid, score in pairs_mid[:top_n]:
        row = _movies.loc[_movies["movieId"] == mid].iloc[0]
        card = movie_row_to_card(row)
        card["predicted_rating"] = round(score, 3)
        rows_out.append(card)
    return rows_out
