import os
import sys
from pathlib import Path

# Make the backend package importable when pytest runs from the repo root.
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

# Use an isolated sqlite DB + upload dir for tests; set BEFORE importing app.
os.environ["DATABASE_URL"] = "sqlite:///./data/test_meetings.db"
os.environ["UPLOAD_DIR"] = "./uploads_test"
