from pathlib import Path


def _write_report(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_mixing_report_returns_markdown_content_when_exists(client, outputs_dir):
    content = "# Relatório de Mixagem — sessao_2026_07_28\n\n## Canal 1 — guitar\n"
    _write_report(outputs_dir / "mixing_reports" / "sessao_2026_07_28.md", content)

    response = client.get("/mixing-reports/sessao_2026_07_28")

    assert response.status_code == 200
    assert response.text == content


def test_mixing_report_missing_returns_404(client):
    response = client.get("/mixing-reports/inexistente")

    assert response.status_code == 404


def test_mixing_report_never_returns_show_or_snapshot_extension(client, outputs_dir):
    content = "# Relatório\n"
    _write_report(outputs_dir / "mixing_reports" / "sessao_x.md", content)

    response = client.get("/mixing-reports/sessao_x")

    assert ".show" not in response.text
    assert ".snapshot" not in response.text


def test_mixing_report_rejects_path_traversal_session_id(client, outputs_dir):
    secret = outputs_dir.parent / "secret.md"
    secret.write_text("conteudo sigiloso fora de outputs/", encoding="utf-8")

    response = client.get("/mixing-reports/..%2Fsecret")

    assert response.status_code in (400, 404)
    assert "sigiloso" not in response.text
