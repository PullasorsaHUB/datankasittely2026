# Asetukset yhdessä paikassa

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "data"
RAW_CACHE_DIR = DATA_DIR / "raw"
DATABASE_PATH = DATA_DIR / "cs2.db"

GITHUB_REPO = "ValveSoftware/counter-strike_regional_standings"
GITHUB_API_URL = f"https://api.github.com/repos/{GITHUB_REPO}/contents"
GITHUB_RAW_URL = f"https://raw.githubusercontent.com/{GITHUB_REPO}/main"

FIRST_YEAR = 2025
REGIONS = ["europe", "americas", "asia"]

# Montako parasta joukkuetta haetaan otteluineen
TEAMS_WITH_MATCHES = 50

REQUEST_TIMEOUT_SECONDS = 30
