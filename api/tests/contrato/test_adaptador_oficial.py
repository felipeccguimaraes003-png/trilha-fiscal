"""Contrato com o componente oficial: o adaptador fala o protocolo dele, conferido com respostas gravadas.

Além das respostas gravadas, a requisição que a Trilha monta é validada contra o esquema OpenAPI
publicado pelo próprio componente (GET /api/api-docs da versão 1.7.3).
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from decimal import Decimal

import httpx
import pytest
import respx
from jsonschema import Draft202012Validator

from tests.conftest import CONTRATOS, contrato
from tests.unidade.test_trilha import CLASS_000001, CLASS_200028, SERVICO_EDUCACAO, VENDA_BEM
from trilha_fiscal.adaptadores.oficial import CalculadoraIndisponivel, CalculadoraOficial, ErroCalculadora
from trilha_fiscal.nucleo.dominio import AliquotasInformadas
from trilha_fiscal.nucleo.simulacao import montar_requisicao
from trilha_fiscal.nucleo.trilha import avaliar

BASE = "http://oficial.teste/api/calculadora"


def responder(nome: str) -> httpx.Response:
    gravado = contrato(nome)
    return httpx.Response(gravado["status"], json=gravado["resposta"], headers=gravado["cabecalhos"])


@pytest.fixture
def oficial():
    with respx.mock(base_url=BASE, assert_all_called=False) as rotas:
        yield rotas


@pytest.fixture
def calc():
    c = CalculadoraOficial(BASE)
    yield c
    c.fechar()


# --- esquema OpenAPI oficial ------------------------------------------------------------------------


def _validador_operacao() -> Draft202012Validator:
    import json

    spec = json.loads((CONTRATOS / "openapi.json").read_text(encoding="utf-8"))["openapi"]
    esquema = {"$ref": "#/components/schemas/OperacaoInput", "components": spec["components"]}
    return Draft202012Validator(esquema)


@pytest.mark.parametrize("op,classificacao", [
    (VENDA_BEM, CLASS_000001),
    (SERVICO_EDUCACAO, CLASS_200028),
    (replace(VENDA_BEM, data=date(2027, 3, 10), aliquotas=AliquotasInformadas(Decimal("8.8"), Decimal("0.05"), Decimal("0.05"))), CLASS_000001),
])
def test_requisicao_da_trilha_segue_o_esquema_openapi_oficial(pacote, op, classificacao):
    req = montar_requisicao(op, avaliar(op, pacote, classificacao), "trilha-teste")
    erros = list(_validador_operacao().iter_errors(req))
    assert erros == []


def test_o_validador_do_esquema_pega_requisicao_errada():
    erros = list(_validador_operacao().iter_errors({"id": 1, "municipio": "Goiânia", "itens": [{"cst": "0001"}]}))
    assert erros


# --- adaptador --------------------------------------------------------------------------------------


def test_versao(oficial, calc):
    oficial.get("/dados-abertos/versao").mock(return_value=responder("versao"))
    assert calc.versao()["versaoApp"] == "1.7.3"


def test_classificacao_pede_a_data_da_operacao(oficial, calc):
    rota = oficial.get("/dados-abertos/classificacoes-tributarias/cbs-ibs/class-trib/000001").mock(return_value=responder("classtrib-000001"))
    assert calc.classificacao("000001", date(2026, 12, 2))["codigo"] == "000001"
    assert rota.calls.last.request.url.params["data"] == "2026-12-02"


def test_classificacao_inexistente_vira_none(oficial, calc):
    oficial.get("/dados-abertos/classificacoes-tributarias/cbs-ibs/class-trib/999999").mock(return_value=responder("classtrib-999999"))
    assert calc.classificacao("999999", date(2026, 12, 2)) is None


def test_calcular_usa_a_rota_com_observabilidade(oficial, calc):
    rota = oficial.post("/observabilidade/regime-geral").mock(return_value=responder("calculo-2026-goiania"))
    corpo = contrato("calculo-2026-goiania")["requisicao"]["corpo"]
    resposta = calc.calcular(corpo)
    assert resposta["objetos"][0]["estadoItem"] == "CALCULADO"
    assert rota.calls.last.request.read() == httpx.Request("POST", "/", json=corpo).read()


def test_requisicao_recusada_pelo_componente_vira_erro_com_os_codigos(oficial, calc):
    oficial.post("/observabilidade/regime-geral").mock(return_value=responder("calculo-requisicao-invalida"))
    with pytest.raises(ErroCalculadora) as erro:
        calc.calcular({"id": "contrato-invalido"})
    assert erro.value.status == 422
    assert "VAL-001" in {e["code"] for e in erro.value.erros}


def test_componente_fora_do_ar_explica_como_subir(calc, oficial):
    oficial.get("/dados-abertos/versao").mock(side_effect=httpx.ConnectError("recusada"))
    with pytest.raises(CalculadoraIndisponivel, match="docker compose"):
        calc.versao()


def test_nome_do_municipio_com_cache_por_uf(oficial, calc):
    rota = oficial.get("/dados-abertos/ufs/municipios").mock(return_value=responder("municipios-go"))
    assert calc.nome_municipio("GO", 5208707) == "Goiânia"
    assert calc.nome_municipio("GO", 5201108) == "Anápolis"
    assert calc.nome_municipio("GO", 1234567) is None
    assert rota.call_count == 1
    assert rota.calls.last.request.url.params["siglaUf"] == "GO"


def test_ufs(oficial, calc):
    oficial.get("/dados-abertos/ufs").mock(return_value=responder("ufs"))
    ufs = calc.ufs()
    assert {"sigla": "GO", "nome": "GOIÁS", "codigo": 52} in ufs


def test_classificacoes_do_dia(oficial, calc):
    rota = oficial.get("/dados-abertos/classificacoes-tributarias/cbs-ibs").mock(return_value=responder("classificacoes-cbs-ibs"))
    lista = calc.classificacoes(date(2026, 12, 2))
    assert len(lista) == 170
    assert rota.calls.last.request.url.params["data"] == "2026-12-02"


def test_tipos_de_xml_que_o_componente_gera(oficial, calc):
    oficial.get("/xml/generate").mock(return_value=responder("xml-tipos-geracao"))
    assert {t["mnemonico"] for t in calc.tipos_xml()} >= {"nfe", "nfce", "cte", "bpe", "nf3e"}


def test_grupo_xml_e_gerado_e_validado_no_esquema_oficial(oficial, calc):
    xml = (CONTRATOS / "xml-grupo-nfe-2026.xml").read_text(encoding="utf-8")
    oficial.post("/regime-geral").mock(return_value=responder("regime-geral-2026-goiania"))
    gerar = oficial.post("/xml/generate").mock(return_value=httpx.Response(200, text=xml))
    validar = oficial.post("/xml/validate").mock(return_value=httpx.Response(200, json=True))
    resultado = calc.grupo_xml(contrato("regime-geral-2026-goiania")["requisicao"]["corpo"], "nfe")
    assert resultado == {"tipo": "nfe", "xml": xml, "valido": True, "erro": None}
    assert gerar.calls.last.request.url.params["tipo"] == "nfe"
    assert dict(validar.calls.last.request.url.params) == {"tipo": "nfe", "subtipo": "grupo"}


def test_xml_invalido_traz_a_mensagem_do_validador(oficial, calc):
    oficial.post("/xml/validate").mock(return_value=httpx.Response(422, json={"detail": "linha 3, coluna 9: elemento inesperado"}))
    assert calc.validar_xml("<x/>", "nfe", "grupo") == {"valido": False, "erro": "linha 3, coluna 9: elemento inesperado"}


def test_regime_geral_recusado_ao_gerar_xml_vira_erro(oficial, calc):
    oficial.post("/regime-geral").mock(return_value=responder("calculo-requisicao-invalida"))
    with pytest.raises(ErroCalculadora):
        calc.grupo_xml({"id": "contrato-invalido"}, "nfe")
