import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("DBC_SPLASH", "0")
os.environ.setdefault("DBC_AUTH", "off")
os.environ.setdefault("DBC_DB", str(Path(tempfile.mkdtemp()) / "app-test.db"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
