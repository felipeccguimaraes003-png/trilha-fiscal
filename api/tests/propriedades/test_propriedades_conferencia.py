"""Testes de propriedade: invariantes que valem para qualquer base e alíquota, não só para os exemplos."""

from __future__ import annotations

from decimal import Decimal

from hypothesis import given, settings
from hypothesis import strategies as st

from trilha_fiscal.nucleo.conferencia import aliquota_efetiva, conferir_resposta, valor_tributo

bases = st.decimals(min_value=Decimal("0.01"), max_value=Decimal("10000000"), places=2)
aliquotas = st.decimals(min_value=Decimal("0"), max_value=Decimal("40"), places=4)
reducoes = st.sampled_from([Decimal(x) for x in ("0", "30", "40", "60", "100")])


@given(aliquotas, reducoes)
def test_efetiva_fica_entre_zero_e_a_nominal(nominal, reducao):
    efetiva = aliquota_efetiva(nominal, reducao)
    assert Decimal("0") <= efetiva <= nominal


@given(aliquotas)
def test_reducao_de_100_zera_e_reducao_0_mantem(nominal):
    assert aliquota_efetiva(nominal, Decimal("100")) == 0
    assert aliquota_efetiva(nominal, Decimal("0")) == nominal


@given(bases, aliquotas)
def test_valor_erra_no_maximo_meio_centavo(base, aliquota):
    exato = base * aliquota / 100
    assert abs(valor_tributo(base, aliquota) - exato) <= Decimal("0.005")


@given(bases, bases, aliquotas)
def test_valor_nunca_diminui_quando_a_base_aumenta(b1, b2, aliquota):
    menor, maior = sorted((b1, b2))
    assert valor_tributo(menor, aliquota) <= valor_tributo(maior, aliquota)


def _resposta(itens: list[tuple[Decimal, Decimal, Decimal, Decimal]]) -> dict:
    """Monta uma resposta no formato oficial, com as contas feitas pelas próprias funções conferidas."""
    objetos, tot = [], {"vBC": Decimal(0), "uf": Decimal(0), "mun": Decimal(0), "cbs": Decimal(0)}
    for base, p_uf, p_mun, p_cbs in itens:
        v_uf, v_mun, v_cbs = (valor_tributo(base, p) for p in (p_uf, p_mun, p_cbs))
        objetos.append({"estadoItem": "CALCULADO", "tribCalc": {"IBSCBS": {"gIBSCBS": {
            "vBC": str(base),
            "gIBSUF": {"pIBSUF": str(p_uf), "vIBSUF": str(v_uf)},
            "gIBSMun": {"pIBSMun": str(p_mun), "vIBSMun": str(v_mun)},
            "vIBS": str(v_uf + v_mun),
            "gCBS": {"pCBS": str(p_cbs), "vCBS": str(v_cbs)},
        }}}})
        tot["vBC"] += base; tot["uf"] += v_uf; tot["mun"] += v_mun; tot["cbs"] += v_cbs
    total = {"IBSCBSTot": {
        "vBCIBSCBS": str(tot["vBC"]),
        "gIBS": {"gIBSUF": {"vIBSUF": str(tot["uf"])}, "gIBSMun": {"vIBSMun": str(tot["mun"])}, "vIBS": str(tot["uf"] + tot["mun"])},
        "gCBS": {"vCBS": str(tot["cbs"])},
    }}
    return {"objetos": objetos, "total": {"tribCalc": total}}


itens = st.lists(st.tuples(bases, aliquotas, aliquotas, aliquotas), min_size=1, max_size=6)


@settings(max_examples=200)
@given(itens)
def test_resposta_coerente_sempre_passa(itens):
    assert all(c.ok for c in conferir_resposta(_resposta(itens)))


@settings(max_examples=200)
@given(itens, st.integers(min_value=0, max_value=5))
def test_qualquer_centavo_trocado_num_item_e_pego(itens, indice):
    resposta = _resposta(itens)
    item = resposta["objetos"][indice % len(itens)]["tribCalc"]["IBSCBS"]["gIBSCBS"]
    item["gCBS"]["vCBS"] = str(Decimal(item["gCBS"]["vCBS"]) + Decimal("0.01"))
    assert not all(c.ok for c in conferir_resposta(resposta))
