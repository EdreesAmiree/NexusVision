"""Project and user-data paths."""
from pathlib import Path
from ..config import user_data_dir

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ASSETS_DIR = PROJECT_ROOT / "assets"
MODELS_DIR = user_data_dir() / "models"
