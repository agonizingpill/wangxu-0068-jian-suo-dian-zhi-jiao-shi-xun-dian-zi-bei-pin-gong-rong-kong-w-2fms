import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

# core.config eagerly validates these; tests never open a real connection.
os.environ.setdefault("DATABASE_URL", "postgresql://tests:tests@localhost/tests")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("PROJECT_ID", "wangxu-test")
os.environ.setdefault("JWT_SECRET", "test-secret-with-at-least-32-characters")
