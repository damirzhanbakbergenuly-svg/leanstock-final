import yaml
from app.main import app

with open("openapi.yaml", "w", encoding="utf-8") as f:
    yaml.safe_dump(app.openapi(), f, allow_unicode=True, sort_keys=False)
print("openapi.yaml generated")
