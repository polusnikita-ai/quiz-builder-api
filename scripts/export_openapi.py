import json
from pathlib import Path
import yaml

from app.main import app

docs_dir = Path(__file__).resolve().parent.parent / "docs"
docs_dir.mkdir(parents=True, exist_ok=True)

schema = app.openapi()
(docs_dir / "openapi.json").write_text(
    json.dumps(schema, ensure_ascii=False, indent=2), encoding="utf-8"
)
(docs_dir / "openapi.yaml").write_text(
    yaml.safe_dump(schema, allow_unicode=True, sort_keys=False), encoding="utf-8"
)
print("Exported docs/openapi.json and docs/openapi.yaml")
