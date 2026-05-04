"""Project knobs."""
import os
from pathlib import Path

# After this many ratings, switch from popularity cold-start to SVD personalization.
COLD_START_MIN_RATINGS = 3

# --- Automation / retraining ---
BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "svd_surprise.pkl"
META_PATH = MODEL_DIR / "svd_meta.json"
LOG_DIR = BASE_DIR / "logs"
RETRAIN_LOG = LOG_DIR / "retrain.log"

RETRAIN_INTERVAL_HOURS = int(os.environ.get("RETRAIN_INTERVAL_HOURS", "24"))

ENABLE_RETRAIN_SCHEDULER = os.environ.get("ENABLE_RETRAIN_SCHEDULER", "true").lower() == "true"
