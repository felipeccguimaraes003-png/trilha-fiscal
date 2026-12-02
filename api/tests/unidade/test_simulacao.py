"""Simulação ponta a ponta no núcleo, com uma porta falsa que devolve respostas oficiais gravadas."""

from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from tests.conftest import contrato
from tests.unidade.test_trilha import CLASS_000001, CLASS_200028, SERVICO_EDUCACAO, VENDA_BEM
from trilha_fiscal.nucleo.dominio import AliquotasInformadas, Local, Operacao
from trilha_fiscal.nucleo.simulacao import (
    AVISO_LEGAL,
    comparar,
    interpretar,
    montar_requisicao,
    operacao_de_dict,
    operacao_para_dict,
    simular,
)
from trilha_fiscal.nucleo.trilha import avaliar

AGORA = datetime(2026, 12, 2, 15, 0, tzinfo=timezone.utc)
VERSAO = contrato("versao")["resposta"]


class PortaFalsa:
    """Faz o papel do componente oficial com respostas gravadas dele."""

    def __init__(self, resposta: dict | None = None, classificacoes: dict | None = None):
        self.resposta = resposta
        self.classificacoes = classificacoes if classificacoes is not None else {"000001": CLASS_000001, "200028": CLASS_200028}
        self.requisicoes: list[dict] = []

    def classificacao(self, cclasstrib: str, data: date) -> dict | None:
        return self.classificacoes.get(cclasstrib)

    def calcular(self, requisicao: dict) -> dict:
        self.requisicoes.append(requisicao)
        return self.resposta

    def versao(self) -> dict:
        return VERSAO

    def nome_municipio(self, uf: str, codigo: int) -> str | None:
        return {5208707: "Goiânia", 5201108: "Anápolis"}.get(codigo)


def _so_item(nome: str, n: int) -> dict:
    """Resposta oficial gravada reduzida a um item, como se a operação tivesse só ele."""
    resposta = contrato(nome)["resposta"]
    objeto = {**resposta["objetos"][n], "nObj": 1}
    g = objeto["tribCalc"]["IBSCBS"]["gIBSCBS"]
    total = {"IBSCBSTot": {
        "vBCIBSCBS": g["vBC"],
        "gIBS": {"gIBSUF": {"vIBSUF": g["gIBSUF"]["vIBSUF"]}, "gIBSMun": {"vIBSMun": g["gIBSMun"]["vIBSMun"]}, "vIBS": g["vIBS"]},
        "gCBS": {"vCBS": g["gCBS"]["vCBS"]},
    }}
    return {"objetos": [objeto], "total": {"tribCalc": total}}


RESP_BEM = _so_item("calculo-2026-goiania", 0)
RESP_EDUCACAO = _so_item("calculo-2026-goiania", 1)


# --- requisição para o componente oficial ----------------------------------------------------------


def test_requisicao_de_bem_segue_o_contrato_oficial(pacote):
    av = avaliar(VENDA_BEM, pacote, CLASS_000001)
    req = montar_requisicao(VENDA_BEM, av, "op-1")
    gravada = contrato("calculo-2026-goiania")["requisicao"]["corpo"]
    assert set(req) == set(gravada)
    assert req["dhFatoGerador"] == "2026-12-02T12:00:00-03:00"
    assert (req["uf"], req["municipio"]) == ("GO", 5201108)  # destino: entrega fora do estabelecimento
    item = req["itens"][0]
    assert item == {"numero": 1, "ncm": "84713012", "cst": "000", "cClassTrib": "000001",
                    "baseCalculo": 1000.0, "quantidade": 1, "unidade": "UN"}


def test_requisicao_de_servico_usa_nbs_e_o_local_da_prestacao(pacote):
    av = avaliar(SERVICO_EDUCACAO, pacote, CLASS_200028)
    req = montar_requisicao(SERVICO_EDUCACAO, av, "op-2")
    assert req["municipio"] == 5208707
    assert req["itens"][0] == {"numero": 1, "nbs": "122011200", "cst": "200", "cClassTrib": "200028", "baseCalculo": 1200.0}


def test_cst_ausente_vem_da_cclasstrib(pacote):
    op = replace(VENDA_BEM, cst=None)
    req = montar_requisicao(op, avaliar(op, pacote, CLASS_000001), "op-3")
    assert req["itens"][0]["cst"] == "000"


def test_a_partir_de_2027_a_requisicao_leva_as_aliquotas_informadas(pacote):
    op = replace(VENDA_BEM, data=date(2027, 3, 10), aliquotas=AliquotasInformadas(Decimal("8.8"), Decimal("0.05"), Decimal("0.05")))
    req = montar_requisicao(op, avaliar(op, pacote, CLASS_000001), "op-4")
    assert req["itens"][0]["aliquotasNominais"] == {"cbs": 8.8, "ibsEstadual": 0.05, "ibsMunicipal": 0.05}


def test_requisicao_so_sai_de_avaliacao_pronta(pacote):
    op = replace(VENDA_BEM, ncm=None)
    with pytest.raises(ValueError, match="não está pronta"):
        montar_requisicao(op, avaliar(op, pacote, CLASS_000001), "op-5")


# --- interpretação da resposta oficial ------------------------------------------------------------


def test_interpreta_calculo_oficial():
    r = interpretar(RESP_EDUCACAO)
    assert r.estado == "CALCULADO"
    assert r.origem == "componente-oficial"
    cbs = r.tributos["CBS"]
    assert (cbs.base, cbs.aliquota, cbs.reducao, cbs.aliquota_efetiva, cbs.valor) == (
        Decimal("1200.00"), Decimal("0.90"), Decimal("60.00"), Decimal("0.36"), Decimal("4.32"))
    assert "Art. 129" in cbs.memoria
    assert r.total == Decimal("4.80")
    assert r.erros == []


def test_interpreta_tributo_sem_reducao():
    ibs_uf = interpretar(RESP_BEM).tributos["IBS estadual"]
    assert ibs_uf.reducao is None
    assert ibs_uf.aliquota_efetiva == Decimal("0.10")


def test_interpreta_simulacao_como_estimativa():
    r = interpretar(contrato("calculo-2027-aliquota-informada")["resposta"])
    assert r.estado == "CALCULO_SIMULADO"
    assert r.origem == "simulacao-com-aliquotas-informadas"


def test_interpreta_erro_de_entrada_com_o_codigo_oficial():
    r = interpretar(contrato("calculo-2026-item-inconsistente")["resposta"])
    assert r.estado == "INCONSISTENCIA_ENTRADA"
    assert r.origem == "erro-de-entrada"
    assert r.tributos == {}
    assert r.erros[0]["code"] == "REG-011"


@pytest.mark.parametrize("estado", ["NAO_IMPLEMENTADO", "FALHA_TECNICA"])
def test_estados_sem_calculo(estado):
    r = interpretar({"objetos": [{"nObj": 1, "estadoItem": estado}]})
    assert r.estado == estado
    assert r.tributos == {} and r.erros == []


# --- simulação completa ---------------------------------------------------------------------------


def test_simulacao_completa_gera_recibo_com_versoes_e_hash(pacote):
    porta = PortaFalsa(RESP_EDUCACAO)
    recibo = simular(SERVICO_EDUCACAO, pacote, porta, agora=AGORA)
    assert recibo["status"] == "calculado"
    assert recibo["versoes"]["calculadora"] == {"versaoApp": "1.7.3", "versaoDb": "V0074", "imagem": "trilha-fiscal/calculadora-oficial:1.7.3"}
    assert recibo["versoes"]["pacote"] == pacote.resumo()
    assert recibo["criado_em"] == "2026-12-02T15:00:00+00:00"
    assert len(recibo["hash"]) == 64
    assert recibo["aviso_legal"] == AVISO_LEGAL
    assert porta.requisicoes == [recibo["requisicao_oficial"]]


def test_recibo_traz_resultado_conferencia_e_as_duas_visoes(pacote):
    recibo = simular(SERVICO_EDUCACAO, pacote, PortaFalsa(RESP_EDUCACAO), agora=AGORA)
    assert recibo["resultado"]["tributos"]["CBS"]["valor"] == "4.32"
    assert recibo["conferencia"]["ok"] is True
    assert recibo["conferencia"]["checagens"]
    negocio, tecnico = recibo["explicacao"]["negocio"], recibo["explicacao"]["tecnico"]
    assert negocio["manchete"] == "R$ 4,80 de IBS e CBS sobre R$ 1.200,00"
    assert any("Goiânia/GO" in f for f in negocio["frases"])
    assert any("60%" in f for f in negocio["frases"])
    assert tecnico["codigos"] == {"CST": "200", "cClassTrib": "200028", "documento": "NFS-e (modelo 91)"}
    passos = [p["passo"] for p in tecnico["etapas"]]
    assert passos[0] == "Base de cálculo"
    assert "Alíquota efetiva da CBS" in passos


def test_recibo_explica_o_que_mudaria_o_resultado(pacote):
    recibo = simular(VENDA_BEM, pacote, PortaFalsa(RESP_BEM), agora=AGORA)
    fatores = {f["parametro"] for f in recibo["explicacao"]["sensibilidade"]}
    assert {"data", "cclasstrib", "local", "valor", "presencial"} <= fatores
    assert all(f["fonte"] for f in recibo["explicacao"]["sensibilidade"])


def test_recibo_de_2026_lembra_a_dispensa_e_mostra_os_limites(pacote):
    recibo = simular(VENDA_BEM, pacote, PortaFalsa(RESP_BEM), agora=AGORA)
    assert any("dispensado" in f for f in recibo["explicacao"]["negocio"]["frases"])
    assert {lim["id"] for lim in recibo["limites"]} >= {"simples-nacional", "tributos-atuais"}
    assert recibo["hipoteses"]


def test_mesma_entrada_mesmas_versoes_mesmo_hash(pacote):
    a = simular(VENDA_BEM, pacote, PortaFalsa(RESP_BEM), agora=AGORA)
    b = simular(VENDA_BEM, pacote, PortaFalsa(RESP_BEM), agora=datetime(2027, 1, 1, tzinfo=timezone.utc))
    assert a["hash"] == b["hash"]


def test_operacao_incompleta_nao_chama_o_componente(pacote):
    porta = PortaFalsa(RESP_BEM)
    recibo = simular(replace(VENDA_BEM, ncm=None), pacote, porta, agora=AGORA)
    assert recibo["status"] == "incompleta"
    assert porta.requisicoes == []
    assert recibo["avaliacao"]["perguntas"][0]["campo"] == "ncm"
    assert recibo["resultado"] is None


def test_operacao_barrada_nao_chama_o_componente(pacote):
    porta = PortaFalsa(RESP_BEM)
    recibo = simular(replace(VENDA_BEM, cclasstrib="999999"), pacote, porta, agora=AGORA)
    assert recibo["status"] == "barrada"
    assert porta.requisicoes == []


def test_erro_do_componente_vira_status_e_mostra_a_mensagem_oficial(pacote):
    porta = PortaFalsa(contrato("calculo-2026-item-inconsistente")["resposta"])
    recibo = simular(VENDA_BEM, pacote, porta, agora=AGORA)
    assert recibo["status"] == "erro-de-entrada"
    assert recibo["resultado"]["erros"][0]["code"] == "REG-011"
    assert recibo["conferencia"] is None
    assert recibo["explicacao"] is None


def test_simulacao_2027_fica_marcada_como_estimativa(pacote):
    op = replace(VENDA_BEM, data=date(2027, 3, 10), aliquotas=AliquotasInformadas(Decimal("8.8"), Decimal("0.05"), Decimal("0.05")))
    recibo = simular(op, pacote, PortaFalsa(contrato("calculo-2027-aliquota-informada")["resposta"]), agora=AGORA)
    assert recibo["status"] == "simulado"
    assert "estimativa" in recibo["explicacao"]["negocio"]["rotulo"].lower()


def test_municipio_sem_nome_conhecido_mostra_o_codigo(pacote):
    op = replace(VENDA_BEM, destino=Local(uf="GO", municipio=5200050))
    recibo = simular(op, pacote, PortaFalsa(RESP_BEM), agora=AGORA)
    assert any("5200050/GO" in f for f in recibo["explicacao"]["negocio"]["frases"])


# --- serialização e comparação --------------------------------------------------------------------


def test_operacao_vai_e_volta_do_json_sem_perder_nada():
    for op in (VENDA_BEM, SERVICO_EDUCACAO, Operacao(),
               replace(VENDA_BEM, aliquotas=AliquotasInformadas(Decimal("8.8"), Decimal("0.05"), Decimal("0.05")))):
        assert operacao_de_dict(operacao_para_dict(op)) == op


def test_comparar_mostra_o_que_mudou_na_entrada_e_no_resultado(pacote):
    a = simular(VENDA_BEM, pacote, PortaFalsa(RESP_BEM), agora=AGORA)
    b = simular(replace(SERVICO_EDUCACAO), pacote, PortaFalsa(RESP_EDUCACAO), agora=AGORA)
    diff = comparar(a, b)
    assert "natureza" in {d["campo"] for d in diff["entrada"]}
    cbs = next(d for d in diff["tributos"] if d["tributo"] == "CBS")
    assert (cbs["a"], cbs["b"], cbs["diferenca"]) == ("9.00", "4.32", "-4.68")
    assert diff["total"] == {"a": "10.00", "b": "4.80", "diferenca": "-5.20"}


def test_comparar_com_cenario_sem_resultado(pacote):
    a = simular(VENDA_BEM, pacote, PortaFalsa(RESP_BEM), agora=AGORA)
    b = simular(replace(VENDA_BEM, ncm=None), pacote, PortaFalsa(RESP_BEM), agora=AGORA)
    diff = comparar(a, b)
    assert diff["total"] == {"a": "10.00", "b": None, "diferenca": None}
    assert all(d["b"] is None for d in diff["tributos"])
