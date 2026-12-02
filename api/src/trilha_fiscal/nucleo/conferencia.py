"""Cálculo complementar: conferência independente da resposta do componente oficial.

Não é o cálculo oficial e não o substitui. Refaz as contas que a resposta publica e aponta onde
ela não fecha consigo mesma. O arredondamento segue o CHANGELOG 1.7.2 do componente:
alíquota efetiva com 4 casas, valores com 2 casas, empates para o par (ROUND_HALF_EVEN).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import ROUND_HALF_EVEN, Decimal
from typing import Any

QUATRO_CASAS = Decimal("0.0001")
DUAS_CASAS = Decimal("0.01")
CALCULADOS = ("CALCULADO", "CALCULO_SIMULADO")
PARTES = (("gIBSUF", "pIBSUF", "vIBSUF", "IBSUF"), ("gIBSMun", "pIBSMun", "vIBSMun", "IBSMun"), ("gCBS", "pCBS", "vCBS", "CBS"))


@dataclass(frozen=True)
class Checagem:
    id: str
    descricao: str
    esperado: str
    obtido: str
    ok: bool

    def como_dict(self) -> dict[str, Any]:
        return asdict(self)


def aliquota_efetiva(nominal: Decimal, reducao_percentual: Decimal) -> Decimal:
    return (nominal * (1 - reducao_percentual / 100)).quantize(QUATRO_CASAS, rounding=ROUND_HALF_EVEN)


def valor_tributo(base: Decimal, aliquota_percentual: Decimal) -> Decimal:
    return (base * aliquota_percentual / 100).quantize(DUAS_CASAS, rounding=ROUND_HALF_EVEN)


def _checar(id_: str, descricao: str, esperado: Decimal, obtido: str) -> Checagem:
    return Checagem(id_, descricao, str(esperado), obtido, esperado == Decimal(obtido))


def conferir_grupo(n: int, g: dict[str, Any]) -> list[Checagem]:
    base = Decimal(g["vBC"])
    checagens = []
    for sub, chave_p, chave_v, nome in PARTES:
        parte = g[sub]
        efetiva = Decimal(parte[chave_p])
        reducao = parte.get("gRed")
        if reducao is not None:
            efetiva = aliquota_efetiva(efetiva, Decimal(reducao["pRedAliq"]))
            checagens.append(_checar(f"item{n}.pAliqEfet.{nome}",
                                     f"Alíquota efetiva de {nome} = {parte[chave_p]} × (1 − {reducao['pRedAliq']}/100), 4 casas",
                                     efetiva, reducao["pAliqEfet"]))
        checagens.append(_checar(f"item{n}.{chave_v}", f"{chave_v} = {g['vBC']} × {efetiva}/100, 2 casas, empate para o par",
                                 valor_tributo(base, efetiva), parte[chave_v]))
    soma_ibs = Decimal(g["gIBSUF"]["vIBSUF"]) + Decimal(g["gIBSMun"]["vIBSMun"])
    checagens.append(_checar(f"item{n}.vIBS", "vIBS = vIBSUF + vIBSMun", soma_ibs, g["vIBS"]))
    return checagens


def conferir_resposta(resposta: dict[str, Any]) -> list[Checagem]:
    grupos = [
        (objeto.get("nObj", i + 1), objeto["tribCalc"]["IBSCBS"]["gIBSCBS"])
        for i, objeto in enumerate(resposta["objetos"])
        if objeto["estadoItem"] in CALCULADOS
    ]
    checagens = [c for n, g in grupos for c in conferir_grupo(n, g)]
    if not grupos or "total" not in resposta:
        return checagens
    tot = resposta["total"]["tribCalc"]["IBSCBSTot"]

    def soma(caminho) -> Decimal:
        return sum((Decimal(caminho(g)) for _, g in grupos), Decimal(0))

    checagens += [
        _checar("total.vBCIBSCBS", "Total da base = soma das bases dos itens", soma(lambda g: g["vBC"]), tot["vBCIBSCBS"]),
        _checar("total.vIBSUF", "Total do IBS estadual = soma dos itens", soma(lambda g: g["gIBSUF"]["vIBSUF"]), tot["gIBS"]["gIBSUF"]["vIBSUF"]),
        _checar("total.vIBSMun", "Total do IBS municipal = soma dos itens", soma(lambda g: g["gIBSMun"]["vIBSMun"]), tot["gIBS"]["gIBSMun"]["vIBSMun"]),
        _checar("total.vIBS", "Total do IBS = soma dos vIBS dos itens", soma(lambda g: g["vIBS"]), tot["gIBS"]["vIBS"]),
        _checar("total.vCBS", "Total da CBS = soma dos itens", soma(lambda g: g["gCBS"]["vCBS"]), tot["gCBS"]["vCBS"]),
    ]
    return checagens
