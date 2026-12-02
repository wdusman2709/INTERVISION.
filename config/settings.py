"""Central runtime settings. Everything that touches the database imports DATABASE_PATH from here."""
from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("INTERVISION_DATA_DIR", BASE_DIR / "data"))
DATABASE_PATH = DATA_DIR / "intervision.db"
GEMINI_MODEL = os.getenv("INTERVISION_GEMINI_MODEL", "gemini-3.5-flash-lite")
STYLES_DIR = BASE_DIR / "assets" / "styles"
