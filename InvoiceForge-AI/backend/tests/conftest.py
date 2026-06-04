import os
import sys
from pathlib import Path

# Ensure backend root is on path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://test:test@localhost/test")
os.environ.setdefault("LITELLM_PROXY_URL", "http://localhost:4000")
os.environ.setdefault("LITELLM_API_KEY", "test-key")
os.environ.setdefault("LLM_MODEL", "gpt-4o")
os.environ.setdefault("VISION_MODEL", "gpt-4o")
