"""Conferência independente: refaz as contas da resposta oficial e aponta qualquer divergência.

É o 'cálculo complementar' do projeto. Ele não substitui o componente oficial: só confere se a
resposta fecha consigo mesma, com o arredondamento documentado no CHANGELOG 1.7.2 do componente
(alíquota efetiva com 4 casas, valores com 2, empates para o par).
"""

from __future__ import annotations

import copy
from decimal import Decimal

import pytest

from tests.conftest import contrato
from trilha_fiscal.nucleo.conferencia import (
    aliquota_efetiva,
    conferir_grupo,
    conferir_resposta,
    valor_tributo,
)

D = Decimal
RESPOSTA_2026 = contrato("calculo-2026-goiania")["resposta"]


def grupo(resposta: dict, n: int) -> dict:
    return resposta["objetos"][n]["tribCalc"]["IBSCBS"]["gIBSCBS"]


def test_aliquota_efetiva_com_reducao_de_60():
    assert aliquota_efetiva(D("8.8"), D("60")) == D("3.5200")
    assert aliquota_efetiva(D("0.10"), D("60")) == D("0.0400")


def test_aliquota_efetiva_arredonda_em_4_casas_como_o_componente():
    # Exemplo do CHANGELOG 1.7.2: CBS 8,8123% com redução de 60% -> 3,5249.
    assert aliquota_efetiva(D("8.8123"), D("60")) == D("3.5249")


def test_sem_reducao_a_efetiva_e_a_nominal():
    assert aliquota_efetiva(D("0.9"), D("0")) == D("0.9000")


def test_valor_arredonda_empate_para_o_par():
    # Exemplo do CHANGELOG 1.7.2: base 25,00 a 0,9% -> 0,225 -> 0,22.
    assert valor_tributo(D("25.00"), D("0.9")) == D("0.22")
    assert valor_tributo(D("35.00"), D("0.9")) == D("0.32")  # 0,315 -> 0,32 (par)


def test_valor_do_exemplo_do_changelog():
    # base 1.000.000,00, pAliqEfet 3,5249 -> 35.249,00
    assert valor_tributo(D("1000000.00"), D("3.5249")) == D("35249.00")


def test_resposta_oficial_real_fecha_em_todas_as_checagens():
    checagens = conferir_resposta(RESPOSTA_2026)
    assert checagens
    assert all(c.ok for c in checagens), [c for c in checagens if not c.ok]


def test_conferencia_cobre_cada_tributo_e_os_totais():
    ids = {c.id for c in conferir_resposta(RESPOSTA_2026)}
    assert {"item1.vCBS", "item1.vIBSUF", "item1.vIBSMun", "item1.vIBS",
            "item2.pAliqEfet.CBS", "item2.vCBS", "total.vBCIBSCBS", "total.vCBS", "total.vIBS", "total.vIBSUF", "total.vIBSMun"} <= ids


def test_um_centavo_a_mais_no_item_e_apontado():
    errada = copy.deepcopy(RESPOSTA_2026)
    grupo(errada, 0)["gCBS"]["vCBS"] = "9.01"
    falhas = [c for c in conferir_resposta(errada) if not c.ok]
    assert {c.id for c in falhas} == {"item1.vCBS", "total.vCBS"}
    falha = next(c for c in falhas if c.id == "item1.vCBS")
    assert falha.esperado == "9.00" and falha.obtido == "9.01"


def test_aliquota_efetiva_errada_e_apontada():
    errada = copy.deepcopy(RESPOSTA_2026)
    grupo(errada, 1)["gCBS"]["gRed"]["pAliqEfet"] = "0.37"
    assert {c.id for c in conferir_resposta(errada) if not c.ok} == {"item2.pAliqEfet.CBS"}


def test_vibs_que_nao_e_a_soma_das_partes_e_apontado():
    errada = copy.deepcopy(RESPOSTA_2026)
    grupo(errada, 0)["vIBS"] = "1.01"
    assert {c.id for c in conferir_resposta(errada) if not c.ok} == {"item1.vIBS", "total.vIBS"}


def test_itens_com_erro_de_entrada_nao_entram_na_conferencia():
    resposta = contrato("calculo-2026-item-inconsistente")["resposta"]
    assert conferir_resposta(resposta) == []


def test_conferir_grupo_isolado():
    checagens = conferir_grupo(1, grupo(RESPOSTA_2026, 0))
    assert len(checagens) == 4  # vIBSUF, vIBSMun, vCBS e vIBS (sem redução)


@pytest.mark.parametrize("nome", ["calculo-2027-aliquota-informada"])
def test_simulacao_oficial_tambem_fecha(nome):
    assert all(c.ok for c in conferir_resposta(contrato(nome)["resposta"]))


# --- lacunas apontadas pelos testes de mutação ------------------------------------------------------


def test_checagens_usam_o_numero_oficial_do_item_e_nao_a_posicao():
    resposta = copy.deepcopy(RESPOSTA_2026)
    resposta["objetos"][0]["nObj"] = 7
    ids = {c.id for c in conferir_resposta(resposta)}
    assert "item7.vCBS" in ids
    assert "item1.vCBS" not in ids


def test_item_sem_numero_usa_a_posicao():
    resposta = copy.deepcopy(RESPOSTA_2026)
    for objeto in resposta["objetos"]:
        del objeto["nObj"]
    ids = {c.id for c in conferir_resposta(resposta)}
    assert {"item1.vCBS", "item2.vCBS"} <= ids


def test_resposta_sem_total_confere_so_os_itens():
    resposta = copy.deepcopy(RESPOSTA_2026)
    del resposta["total"]
    checagens = conferir_resposta(resposta)
    assert checagens
    assert not any(c.id.startswith("total.") for c in checagens)


def test_toda_checagem_diz_o_que_confere():
    for c in conferir_resposta(RESPOSTA_2026):
        assert c.descricao and "=" in c.descricao, c
