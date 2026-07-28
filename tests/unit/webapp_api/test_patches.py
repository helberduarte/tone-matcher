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


def test_read_only_endpoints_never_import_pipeline_business_logic():
    """app.py/outputs_reader.py/main.py são read-only puros — nunca tocam o
    pipeline. Só match_service.py (Sprint 11, POST /match) tem permissão de
    chamar tone_matcher.cli — ver test_match_service_never_reaches_into_pipeline_internals_directly."""
    import ast
    from pathlib import Path

    import webapp_api

    forbidden_modules = {"tone_matcher", "keyboard_engine", "mixing_engine"}
    read_only_files = {"app.py", "outputs_reader.py", "main.py", "__init__.py"}
    webapp_api_dir = Path(webapp_api.__file__).parent

    violations = []
    for source_file in webapp_api_dir.glob("*.py"):
        if source_file.name not in read_only_files:
            continue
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


def test_match_service_never_reaches_into_pipeline_internals_directly():
    """match_service.py pode importar tone_matcher.cli/tone_matcher.models.schemas
    (chamar as funções já testadas de cli.py), mas nunca tone_matcher.matching/
    mapping/pipeline diretamente (duplicaria a orquestração que cli.py já faz),
    nem keyboard_engine/mixing_engine em nenhuma hipótese."""
    import ast
    from pathlib import Path

    import webapp_api.match_service as match_service

    allowed_tone_matcher_imports = {"tone_matcher.cli", "tone_matcher.models.schemas"}
    forbidden_other_modules = {"keyboard_engine", "mixing_engine"}

    source_file = Path(match_service.__file__)
    tree = ast.parse(source_file.read_text(encoding="utf-8"), filename=str(source_file))

    violations = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            module_names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            module_names = [node.module]
        else:
            continue
        for name in module_names:
            top = name.split(".")[0]
            if top in forbidden_other_modules:
                violations.append(name)
            elif top == "tone_matcher" and name not in allowed_tone_matcher_imports:
                violations.append(name)

    assert violations == []
