"""Export the live FastAPI OpenAPI schema to docs/api/openapi.json.

Run from repository root:
    python scripts/export_openapi.py
"""

import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402


def main() -> None:
    output_path = REPO_ROOT / "docs" / "api" / "openapi.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    spec = app.openapi()
    output_path.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    print(f"Exported OpenAPI spec to {output_path}")


if __name__ == "__main__":
    main()
