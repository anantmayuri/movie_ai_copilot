"""
Periodic SVD retraining: train on data/ratings.csv, persist model, log runs.

CLI:
  python retrain_pipeline.py

Used by APScheduler from app.py when ENABLE_RETRAIN_SCHEDULER=true.
"""
from __future__ import annotations

import json
import logging
import pickle
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from surprise import Dataset, Reader, SVD

from config import META_PATH, MODEL_DIR, MODEL_PATH, RETRAIN_LOG

_LOG = logging.getLogger("retrain")

RATINGS_PATH = Path(__file__).resolve().parent / "data" / "ratings.csv"


def _setup_logging():
    LOG_DIR = RETRAIN_LOG.parent
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    if not _LOG.handlers:
        fh = logging.FileHandler(RETRAIN_LOG, encoding="utf-8")
        fh.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(message)s")
        )
        _LOG.addHandler(fh)
        _LOG.setLevel(logging.INFO)
        sh = logging.StreamHandler(sys.stdout)
        sh.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
        _LOG.addHandler(sh)


def ratings_row_count() -> int:
    return len(pd.read_csv(RATINGS_PATH))


def train_svd_model():
    """Fit Surprise SVD on full trainset; returns fitted model."""
    ratings = pd.read_csv(RATINGS_PATH)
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
    return model


def save_artifacts(model) -> dict:
    """Write pickle + meta.json; returns meta dict."""
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    n = ratings_row_count()
    meta = {
        "n_ratings": n,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model, f)
    META_PATH.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def run_retrain_job(reason: str = "scheduled") -> dict:
    """
    Full train + save. Clears in-memory cache via caller if needed.
    Returns meta dict.
    """
    _setup_logging()
    _LOG.info("Starting retrain (%s)", reason)
    try:
        model = train_svd_model()
        meta = save_artifacts(model)
        _LOG.info(
            "Retrain OK n_ratings=%s trained_at=%s",
            meta["n_ratings"],
            meta["trained_at"],
        )
        return meta
    except Exception:
        _LOG.exception("Retrain failed")
        raise


def main():
    _setup_logging()
    meta = run_retrain_job(reason="cli")
    print("Saved model:", MODEL_PATH)
    print("Meta:", meta)


if __name__ == "__main__":
    main()
