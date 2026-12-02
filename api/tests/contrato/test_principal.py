from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from trilha_fiscal.web.principal import criar


def test_monta_a_app_pelas_variaveis_de_ambiente(monkeypatch, dir_dados, tmp_path: Path):
    monkeypatch.setenv("TRILHA_DADOS", str(dir_dados))
    monkeypatch.setenv("TRILHA_OFICIAL_URL", "http://127.0.0.1:9/api/calculadora")
    monkeypatch.setenv("TRILHA_INTERFACE", str(tmp_path / "nao-existe"))
    with TestClient(criar()) as c:
        saude = c.get("/api/saude").json()
        assert saude["pacote"]["versao"] == "teste"
        assert saude["calculadora_no_ar"] is False
        assert c.get("/").status_code == 404  # sem interface construída, só a API


def test_serve_a_interface_se_ela_existir(monkeypatch, dir_dados, tmp_path: Path):
    (tmp_path / "index.html").write_text("<title>Trilha</title>", encoding="utf-8")
    monkeypatch.setenv("TRILHA_DADOS", str(dir_dados))
    monkeypatch.setenv("TRILHA_INTERFACE", str(tmp_path))
    with TestClient(criar()) as c:
        assert "Trilha" in c.get("/").text
