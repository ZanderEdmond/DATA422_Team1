"""Entry point so `shiny run app.py` works. The app itself is in Team1_Sanchez_Ibrahim_Edmond_Final.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from Team1_Sanchez_Ibrahim_Edmond_Final import app  # noqa: E402,F401
