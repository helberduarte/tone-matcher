import json
from pathlib import Path


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_patches_guitar_returns_existing_patch_json(client, outputs_dir):
    payload = {"amp": "plexi_100w", "confidence": "alta"}
    _write_json(outputs_dir / "patches" / "guitar.json", payload)

    response = client.get("/patches/guitar")

    assert response.status_code == 200
    assert response.json() == payload


def test_patches_bass_returns_existing_patch_json(client, outputs_dir):
    payload = {"style": "vintage_tube", "confidence": "media"}
    _write_json(outputs_dir / "patches" / "bass.json", payload)

    response = client.get("/patches/bass")

    assert response.status_code == 200
    assert response.json() == payload


def test_patches_keyboard_reads_from_recommendation_json_not_keyboard_json(client, outputs_dir):
    payload = {"match": {"preset_name": "Warm Pad"}, "effects_guide": {"reverb": "medium"}}
    _write_json(outputs_dir / "patches" / "keyboard" / "recommendation.json", payload)

    response = client.get("/patches/keyboard")

    assert response.status_code == 200
    assert response.json() == payload


def test_patches_missing_file_returns_404(client):
    response = client.get("/patches/guitar")

    assert response.status_code == 404


def test_patches_invalid_instrument_returns_422(client):
    response = client.get("/patches/drums")

    assert response.status_code == 422


def test_webapp_api_source_never_imports_pipeline_business_logic():
    import ast
    from pathlib import Path

    import webapp_api

    forbidden_modules = {"tone_matcher", "keyboard_engine", "mixing_engine"}
    webapp_api_dir = Path(webapp_api.__file__).parent

    violations = []
    for source_file in webapp_api_dir.glob("*.py"):
        tree = ast.parse(source_file.read_text(encoding="utf-8"), filename=str(source_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module.split(".")[0]]
            else:
                continue
            if forbidden_modules.intersection(names):
                violations.append((source_file.name, names))

    assert violations == []
