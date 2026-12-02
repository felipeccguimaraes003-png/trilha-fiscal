"""Ponto de entrada: monta a aplicação a partir das variáveis de ambiente.

    uvicorn trilha_fiscal.web.principal:criar --factory

TRILHA_DADOS        pasta do pacote de dados (padrão: /app/dados)
TRILHA_OFICIAL_URL  URL da calculadora oficial local (padrão: http://calculadora-oficial:8080/api/calculadora)
TRILHA_INTERFACE    pasta da interface construída; se não existir, só a API sobe
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI

from trilha_fiscal.adaptadores.oficial import CalculadoraOficial
from trilha_fiscal.nucleo.pacote import carregar_pacote
from trilha_fiscal.web.app import criar_app


def criar() -> FastAPI:
    pacote = carregar_pacote(Path(os.environ.get("TRILHA_DADOS", "/app/dados")))
    calc = CalculadoraOficial(os.environ.get("TRILHA_OFICIAL_URL", "http://calculadora-oficial:8080/api/calculadora"))
    interface = Path(os.environ.get("TRILHA_INTERFACE", "/app/interface"))
    return criar_app(pacote, calc, relogio=lambda: datetime.now(timezone.utc),
                     interface=interface if (interface / "index.html").exists() else None)
