import os
import sys
from pathlib import Path

os.environ.setdefault("EMBEDDINGS_ENABLED", "false")  # deterministic; embedding path tested separately if available
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
