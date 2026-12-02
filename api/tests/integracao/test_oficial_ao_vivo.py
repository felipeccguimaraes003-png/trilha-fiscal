"""Contra a calculadora oficial de verdade (docker compose). Rodar com: pytest -m oficial

1. Regressão ligada à versão: cada contrato gravado é reenviado e a resposta tem que ser igual.
   Se o componente mudar de versão e mudar uma resposta, este teste mostra exatamente onde.
2. Teste diferencial: para bases e classificações aleatórias, a resposta oficial tem que passar
   na conferência independente da Trilha.
3. O grupo XML gerado tem que passar no esquema oficial.
"""

from __future__ import annotations

import os
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from tests.conftest import CONTRATOS, contrato
from trilha_fiscal.adaptadores.oficial import CalculadoraIndisponivel, CalculadoraOficial
from trilha_fiscal.nucleo.dominio import CategoriaServico, Destinatario, Local, Natureza, Operacao, Regime
from trilha_fiscal.nucleo.simulacao import simular

pytestmark = pytest.mark.oficial
URL = os.environ.get("TRILHA_OFICIAL_URL", "http://localhost:8089/api/calculadora")


@pytest.fixture(scope="module")
def calc():
    c = CalculadoraOficial(URL)
    try:
        versao = c.versao()
    except CalculadoraIndisponivel as erro:
        pytest.skip(str(erro))
    gravada = contrato("versao")["resposta"]
    assert (versao["versaoApp"], versao["versaoDb"]) == (gravada["versaoApp"], gravada["versaoDb"]), (
        "A calculadora no ar não é a versão dos contratos gravados: regrave com tools/gravar_contratos.py e revise as diferenças.")
    yield c
    c.fechar()


CALCULOS = sorted(p.stem for p in CONTRATOS.glob("calculo-*.json"))


@pytest.mark.parametrize("nome", CALCULOS)
def test_contrato_gravado_continua_igual(calc, nome):
    gravado = contrato(nome)
    resposta = calc._enviar("POST", gravado["requisicao"]["caminho"], json=gravado["requisicao"]["corpo"])
    assert resposta.status_code == gravado["status"]
    assert _normalizar(resposta.json()) == _normalizar(gravado["resposta"])


def _normalizar(corpo: dict) -> dict:
    """Tira o carimbo de hora e ordena os erros de validação.

    Achado: na 1.7.3, a lista `errors` do HTTP 422 vem em ordem diferente a cada chamada.
    O conteúdo é o mesmo; só a ordem muda. Por isso a comparação ordena por (pointer, code).
    """
    corpo = {k: v for k, v in corpo.items() if k != "timestamp"}
    if "errors" in corpo:
        corpo["errors"] = sorted(corpo["errors"], key=lambda e: (e.get("pointer", ""), e["code"]))
    return corpo


CENARIOS = [
    # (natureza, ncm/nbs, cClassTrib, categoria, situacao)
    (Natureza.BEM, "84713012", "000001", None, None),
    (Natureza.BEM, "10063021", "200003", None, None),  # alimentos (redução)
    (Natureza.SERVICO, "122011200", "200028", CategoriaServico.GERAL, "servico-pessoa-presencial"),  # educação, redução 60%
]


@settings(max_examples=40, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(valor=st.decimals(min_value=Decimal("0.01"), max_value=Decimal("5000000"), places=2),
       cenario=st.sampled_from(CENARIOS))
def test_diferencial_resposta_oficial_sempre_passa_na_conferencia(calc, pacote, valor, cenario):
    natureza, codigo, cclasstrib, categoria, situacao = cenario
    goiania = Local(uf="GO", municipio=5208707)
    op = Operacao(
        data=date(2026, 12, 2), regime=Regime.REGULAR, natureza=natureza, valor=valor, cclasstrib=cclasstrib,
        ncm=codigo if natureza is Natureza.BEM else None, nbs=codigo if natureza is Natureza.SERVICO else None,
        destinatario=Destinatario.CONTRIBUINTE, presencial=False, categoria_servico=categoria, situacao_local=situacao,
        origem=goiania, destino=goiania, prestacao=goiania,
    )
    recibo = simular(op, pacote, calc, agora=datetime.now(timezone.utc))
    assert recibo["status"] == "calculado", recibo["avaliacao"] | {"resultado": recibo["resultado"]}
    assert recibo["conferencia"]["ok"], [c for c in recibo["conferencia"]["checagens"] if not c["ok"]]


@pytest.mark.parametrize("tipo", ["nfe", "nfce"])
def test_grupo_xml_gerado_passa_no_esquema_oficial(calc, tipo):
    resultado = calc.grupo_xml(contrato("regime-geral-2026-goiania")["requisicao"]["corpo"], tipo)
    assert resultado["valido"], resultado["erro"]
