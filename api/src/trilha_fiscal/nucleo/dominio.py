"""Modelo da operação descrita pela pessoa. Tudo é opcional: a Trilha pergunta o que faltar."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Any


class Natureza(StrEnum):
    BEM = "bem"
    SERVICO = "servico"


class CategoriaServico(StrEnum):
    GERAL = "geral"
    TRANSPORTE_CARGA = "transporte-carga"
    TRANSPORTE_PASSAGEIROS = "transporte-passageiros"
    COMUNICACAO = "comunicacao"
    ENERGIA = "energia-eletrica"


class Regime(StrEnum):
    REGULAR = "regular"
    SIMPLES = "simples-nacional"


class Destinatario(StrEnum):
    CONTRIBUINTE = "contribuinte"
    CONSUMIDOR_FINAL = "consumidor-final"


@dataclass(frozen=True)
class Local:
    uf: str | None = None
    municipio: int | None = None  # código IBGE, 7 dígitos


@dataclass(frozen=True)
class AliquotasInformadas:
    """Alíquotas nominais em %, exigidas pelo componente oficial a partir de 2027."""

    cbs: Decimal
    ibs_uf: Decimal
    ibs_mun: Decimal


@dataclass(frozen=True)
class TributosAtuais:
    """Tributos atuais destacados na operação, em R$. Na transição eles saem da base do IBS e da CBS
    (ICMS e ISS de 2026 a 2032, PIS e Cofins em 2026); quem decide o que sai é o componente oficial."""

    icms: Decimal = Decimal(0)
    pis: Decimal = Decimal(0)
    cofins: Decimal = Decimal(0)
    iss: Decimal = Decimal(0)


@dataclass(frozen=True)
class Operacao:
    data: date | None = None
    regime: Regime | None = None
    natureza: Natureza | None = None
    categoria_servico: CategoriaServico | None = None
    situacao_local: str | None = None
    presencial: bool | None = None
    destinatario: Destinatario | None = None
    descricao: str | None = None
    ncm: str | None = None
    nbs: str | None = None
    cst: str | None = None
    cclasstrib: str | None = None
    valor: Decimal | None = None
    origem: Local = field(default_factory=Local)
    destino: Local = field(default_factory=Local)
    prestacao: Local = field(default_factory=Local)
    documento: str | None = None
    aliquotas: AliquotasInformadas | None = None
    tributos_atuais: TributosAtuais | None = None


@dataclass(frozen=True)
class Pergunta:
    campo: str
    texto: str
    motivo: str
    opcoes: list[dict[str, str]] = field(default_factory=list)


@dataclass(frozen=True)
class Impedimento:
    codigo: str
    texto: str
    fontes: list[str]


@dataclass(frozen=True)
class LocalOperacao:
    regra: str
    texto: str
    dispositivo: str
    fonte: str
    papel: str  # origem | destino | prestacao
    local: Local


@dataclass(frozen=True)
class SugestaoDocumento:
    documento: str
    nome: str
    texto: str
    cobertura: dict[str, dict[str, Any]]


@dataclass
class Avaliacao:
    perguntas: list[Pergunta] = field(default_factory=list)
    impedimentos: list[Impedimento] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)
    hipoteses: list[str] = field(default_factory=list)
    documentos_sugeridos: list[SugestaoDocumento] = field(default_factory=list)
    documento: str | None = None
    cobertura_documento: dict[str, dict[str, Any]] = field(default_factory=dict)
    local_operacao: LocalOperacao | None = None
    marcos: list[dict[str, Any]] = field(default_factory=list)
    tipo_resultado: str = "oficial"  # oficial | simulacao

    @property
    def pronta(self) -> bool:
        return not self.perguntas and not self.impedimentos
