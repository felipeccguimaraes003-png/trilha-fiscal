from __future__ import annotations

import json
import os
import shutil
from datetime import date
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
DADOS = Path(os.environ.get("TRILHA_DADOS", RAIZ / "dados"))
CONTRATOS = Path(__file__).resolve().parent / "contratos"


def contrato(nome: str) -> dict:
    """Uma resposta real da calculadora oficial, gravada por tools/gravar_contratos.py."""
    return json.loads((CONTRATOS / f"{nome}.json").read_text(encoding="utf-8"))


@pytest.fixture
def dir_dados(tmp_path: Path) -> Path:
    """Cópia do pacote de dados real, selada de novo, para os testes poderem estragar à vontade."""
    from trilha_fiscal.nucleo.pacote import selar_pacote

    destino = tmp_path / "dados"
    shutil.copytree(DADOS, destino, ignore=shutil.ignore_patterns("manifesto.json"))
    selar_pacote(destino, versao="teste", gerado_em=date(2026, 12, 2))
    return destino


@pytest.fixture
def pacote(dir_dados: Path):
    from trilha_fiscal.nucleo.pacote import carregar_pacote

    return carregar_pacote(dir_dados)
