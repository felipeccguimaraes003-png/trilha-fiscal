"""Orquestra a simulação: avalia, chama o componente oficial pela porta, confere, explica e gera o recibo.

O recibo guarda a entrada, a requisição e a resposta oficiais e as versões (componente, base de
dados oficial e pacote de dados). O hash cobre entrada, versões e resposta: a mesma operação com
as mesmas versões dá sempre o mesmo hash, e uma mudança de versão fica visível.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, fields
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Protocol

from trilha_fiscal import __version__
from trilha_fiscal.nucleo.conferencia import conferir_resposta
from trilha_fiscal.nucleo.dominio import (
    AliquotasInformadas,
    Avaliacao,
    CategoriaServico,
    Destinatario,
    Local,
    Natureza,
    Operacao,
    Regime,
    TributosAtuais,
)
from trilha_fiscal.nucleo.explicacao import explicar
from trilha_fiscal.nucleo.pacote import Pacote
from trilha_fiscal.nucleo.trilha import BASE_OFICIAL, avaliar

AVISO_LEGAL = (
    "Simulação educativa feita sobre o componente oficial da Receita Federal. Não é sistema oficial, não substitui "
    "contador nem consultoria tributária e não garante conformidade legal. Confira sempre a fonte e a vigência."
)
HORA_FATO_GERADOR = "T12:00:00-03:00"
HIPOTESE_HORA = "Considera o fato gerador às 12h, horário de Brasília (o componente oficial pede data e hora)."
ORIGEM = {
    "CALCULADO": "componente-oficial",
    "CALCULO_SIMULADO": "simulacao-com-aliquotas-informadas",
    "INCONSISTENCIA_ENTRADA": "erro-de-entrada",
    "NAO_IMPLEMENTADO": "nao-implementado",
    "FALHA_TECNICA": "falha-tecnica",
}
STATUS = {
    "CALCULADO": "calculado",
    "CALCULO_SIMULADO": "simulado",
    "INCONSISTENCIA_ENTRADA": "erro-de-entrada",
    "NAO_IMPLEMENTADO": "nao-implementado",
    "FALHA_TECNICA": "falha-tecnica",
}
PARTES = (("gCBS", "pCBS", "vCBS", "cbs", "CBS"),
          ("gIBSUF", "pIBSUF", "vIBSUF", "ibsUF", "IBS estadual"),
          ("gIBSMun", "pIBSMun", "vIBSMun", "ibsMun", "IBS municipal"))


class PortaCalculadora(Protocol):
    """O que o núcleo precisa do componente oficial. O adaptador HTTP implementa isto."""

    def classificacao(self, cclasstrib: str, data: date) -> dict[str, Any] | None: ...
    def calcular(self, requisicao: dict[str, Any]) -> dict[str, Any]: ...
    def base_calculo(self, documento: str, corpo: dict[str, Any]) -> dict[str, Any]: ...
    def versao(self) -> dict[str, Any]: ...
    def nome_municipio(self, uf: str, codigo: int) -> str | None: ...


@dataclass(frozen=True)
class Tributo:
    nome: str
    base: Decimal
    aliquota: Decimal
    reducao: Decimal | None
    aliquota_efetiva: Decimal
    valor: Decimal
    memoria: str


@dataclass(frozen=True)
class Resultado:
    estado: str
    origem: str
    tributos: dict[str, Tributo]
    total: Decimal | None
    erros: list[dict[str, Any]]
    cst: str | None
    cclasstrib: str | None

    def como_dict(self) -> dict[str, Any]:
        def texto(v: Decimal | None) -> str | None:
            return None if v is None else str(v)

        return {
            "estado": self.estado,
            "origem": self.origem,
            "tributos": {n: {"base": texto(t.base), "aliquota": texto(t.aliquota), "reducao": texto(t.reducao),
                             "aliquota_efetiva": texto(t.aliquota_efetiva), "valor": texto(t.valor), "memoria": t.memoria}
                         for n, t in self.tributos.items()},
            "total": texto(self.total),
            "erros": self.erros,
            "cst": self.cst,
            "cclasstrib": self.cclasstrib,
        }


# --- serialização da operação ----------------------------------------------------------------------


def operacao_para_dict(op: Operacao) -> dict[str, Any]:
    d: dict[str, Any] = {}
    for campo in fields(op):
        valor = getattr(op, campo.name)
        if isinstance(valor, Local):
            valor = {"uf": valor.uf, "municipio": valor.municipio}
        elif isinstance(valor, AliquotasInformadas):
            valor = {"cbs": str(valor.cbs), "ibs_uf": str(valor.ibs_uf), "ibs_mun": str(valor.ibs_mun)}
        elif isinstance(valor, TributosAtuais):
            valor = {"icms": str(valor.icms), "pis": str(valor.pis), "cofins": str(valor.cofins), "iss": str(valor.iss)}
        elif isinstance(valor, (date, Decimal)):
            valor = str(valor)
        d[campo.name] = valor
    return d


def operacao_de_dict(d: dict[str, Any]) -> Operacao:
    def enum(tipo, chave):
        return None if d.get(chave) is None else tipo(d[chave])

    def local(chave) -> Local:
        bruto = d.get(chave) or {}
        return Local(uf=bruto.get("uf"), municipio=bruto.get("municipio"))

    aliq = d.get("aliquotas")
    trib = d.get("tributos_atuais")
    return Operacao(
        data=None if d.get("data") is None else date.fromisoformat(d["data"]),
        regime=enum(Regime, "regime"),
        natureza=enum(Natureza, "natureza"),
        categoria_servico=enum(CategoriaServico, "categoria_servico"),
        situacao_local=d.get("situacao_local"),
        presencial=d.get("presencial"),
        destinatario=enum(Destinatario, "destinatario"),
        descricao=d.get("descricao"),
        ncm=d.get("ncm"),
        nbs=d.get("nbs"),
        cst=d.get("cst"),
        cclasstrib=d.get("cclasstrib"),
        valor=None if d.get("valor") is None else Decimal(str(d["valor"])),
        origem=local("origem"),
        destino=local("destino"),
        prestacao=local("prestacao"),
        documento=d.get("documento"),
        aliquotas=None if aliq is None else AliquotasInformadas(Decimal(str(aliq["cbs"])), Decimal(str(aliq["ibs_uf"])), Decimal(str(aliq["ibs_mun"]))),
        tributos_atuais=None if trib is None else TributosAtuais(**{k: Decimal(str(trib.get(k, 0))) for k in ("icms", "pis", "cofins", "iss")}),
    )


def _canonico(doc: Any) -> bytes:
    return json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


# --- requisição e resposta oficiais ----------------------------------------------------------------


MODELO = {"nfe": 55, "nfce": 65}


def montar_requisicao_base(op: Operacao, av: Avaliacao) -> tuple[str, dict[str, Any]] | None:
    """Pedido de base de cálculo ao componente oficial, ou None se ele não calcula a base deste documento."""
    if av.documento not in BASE_OFICIAL or op.tributos_atuais is None:
        return None
    t = op.tributos_atuais
    if av.documento == "nfse":
        return "nfse", {"anoFatoGerador": op.data.year, "opSimpNac": 1, "situacao": "comum", "vServ": float(op.valor),
                        "vISSQN": float(t.iss), "vPIS": float(t.pis), "vCOFINS": float(t.cofins)}
    corpo: dict[str, Any] = {"anoFatoGerador": op.data.year, "tipoDocumento": MODELO[av.documento],
                             "natureza": "BEM" if op.natureza is Natureza.BEM else "SERVICO", "vProd": float(op.valor)}
    if op.natureza is Natureza.BEM:
        corpo["vICMS"] = float(t.icms)
    else:
        corpo["vISSQN"] = float(t.iss)
    return av.documento, corpo | {"vPIS": float(t.pis), "vCOFINS": float(t.cofins)}


def montar_requisicao(op: Operacao, av: Avaliacao, id_operacao: str, base: Decimal | None = None) -> dict[str, Any]:
    if not av.pronta:
        raise ValueError("A avaliação não está pronta: ainda há perguntas ou impedimentos.")
    local = av.local_operacao.local
    item: dict[str, Any] = {"numero": 1}
    if op.natureza is Natureza.BEM:
        item["ncm"] = op.ncm
    else:
        item["nbs"] = op.nbs
    item |= {"cst": op.cst or op.cclasstrib[:3], "cClassTrib": op.cclasstrib, "baseCalculo": float(op.valor if base is None else base)}
    if op.natureza is Natureza.BEM:
        item |= {"quantidade": 1, "unidade": "UN"}
    if av.tipo_resultado == "simulacao":
        a = op.aliquotas
        item["aliquotasNominais"] = {"cbs": float(a.cbs), "ibsEstadual": float(a.ibs_uf), "ibsMunicipal": float(a.ibs_mun)}
    return {"id": id_operacao, "versao": "1.0.0", "dhFatoGerador": f"{op.data.isoformat()}{HORA_FATO_GERADOR}",
            "municipio": local.municipio, "uf": local.uf, "itens": [item]}


def interpretar(resposta: dict[str, Any]) -> Resultado:
    objeto = resposta["objetos"][0]
    estado = objeto["estadoItem"]
    grupo = objeto.get("tribCalc", {}).get("IBSCBS")
    tributos: dict[str, Tributo] = {}
    if grupo is not None:
        g = grupo["gIBSCBS"]
        memoria = grupo.get("memoriaCalculo", {})
        for sub, chave_p, chave_v, chave_m, nome in PARTES:
            parte = g[sub]
            red = parte.get("gRed")
            tributos[nome] = Tributo(
                nome, Decimal(g["vBC"]), Decimal(parte[chave_p]),
                Decimal(red["pRedAliq"]) if red else None,
                Decimal(red["pAliqEfet"]) if red else Decimal(parte[chave_p]),
                Decimal(parte[chave_v]), memoria.get(chave_m, ""))
    total = sum((t.valor for t in tributos.values()), Decimal(0)) if tributos else None
    return Resultado(estado, ORIGEM[estado], tributos, total, objeto.get("erros", []),
                     grupo["CST"] if grupo else None, grupo["cClassTrib"] if grupo else None)


def _avaliacao_para_dict(av: Avaliacao) -> dict[str, Any]:
    return asdict(av) | {"pronta": av.pronta}


# --- simulação --------------------------------------------------------------------------------------


def simular(op: Operacao, pacote: Pacote, porta: PortaCalculadora, *, agora: datetime) -> dict[str, Any]:
    classificacao = porta.classificacao(op.cclasstrib, op.data) if op.cclasstrib and op.data else None
    av = avaliar(op, pacote, classificacao)
    entrada = operacao_para_dict(op)
    recibo: dict[str, Any] = {
        "status": "barrada" if av.impedimentos else "incompleta",
        "criado_em": agora.isoformat(),
        "entrada": entrada,
        "avaliacao": _avaliacao_para_dict(av),
        "requisicao_base": None,
        "resposta_base": None,
        "requisicao_oficial": None,
        "resposta_oficial": None,
        "resultado": None,
        "conferencia": None,
        "explicacao": None,
        "versoes": {"calculadora": None, "pacote": pacote.resumo(), "trilha": __version__},
        "hipoteses": list(av.hipoteses),
        "limites": pacote.fora_do_mvp,
        "aviso_legal": AVISO_LEGAL,
    }
    if av.pronta:
        id_operacao = "trilha-" + hashlib.sha256(_canonico(entrada)).hexdigest()[:16]
        base = None
        avisos_base: list[str] = []
        pedido_base = montar_requisicao_base(op, av)
        if pedido_base is not None:
            documento, corpo = pedido_base
            resposta_base = porta.base_calculo(documento, corpo)
            base = Decimal(str(resposta_base["baseRG"]))
            avisos_base = [f"Componente oficial, base de cálculo: {aviso}." for aviso in resposta_base.get("avisos") or []]
            recibo |= {"requisicao_base": {"documento": documento, "corpo": corpo}, "resposta_base": resposta_base}
        requisicao = montar_requisicao(op, av, id_operacao, base)
        resposta = porta.calcular(requisicao)
        versao = porta.versao()
        resultado = interpretar(resposta)
        recibo |= {
            "status": STATUS[resultado.estado],
            "requisicao_oficial": requisicao,
            "resposta_oficial": resposta,
            "resultado": resultado.como_dict(),
            "hipoteses": [*av.hipoteses, HIPOTESE_HORA, *avisos_base],
        }
        recibo["versoes"]["calculadora"] = {"versaoApp": versao["versaoApp"], "versaoDb": versao["versaoDb"],
                                            "imagem": f"trilha-fiscal/calculadora-oficial:{versao['versaoApp']}"}
        if resultado.tributos:
            checagens = conferir_resposta(resposta)
            recibo["conferencia"] = {"ok": all(c.ok for c in checagens), "checagens": [c.como_dict() for c in checagens]}
            local = av.local_operacao.local
            nome = porta.nome_municipio(local.uf, local.municipio) or str(local.municipio)
            recibo["explicacao"] = explicar(op, av, resultado, pacote, classificacao, f"{nome}/{local.uf}",
                                            base_oficial=recibo["resposta_base"] is not None)
    selado = {"entrada": entrada, "versoes": recibo["versoes"], "resposta_oficial": recibo["resposta_oficial"]}
    if recibo["resposta_base"] is not None:  # recibos sem base oficial mantêm o hash da versão anterior
        selado["resposta_base"] = recibo["resposta_base"]
    recibo["hash"] = hashlib.sha256(_canonico(selado)).hexdigest()
    return recibo


def comparar(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    """Diferença entre dois recibos: o que mudou na entrada e quanto mudou cada tributo."""
    entrada = [{"campo": k, "a": a["entrada"].get(k), "b": b["entrada"].get(k)}
               for k in a["entrada"] if a["entrada"].get(k) != b["entrada"].get(k)]

    def tributos(r: dict[str, Any]) -> dict[str, Any]:
        return r["resultado"]["tributos"] if r["resultado"] else {}

    def total(r: dict[str, Any]) -> str | None:
        return r["resultado"]["total"] if r["resultado"] else None

    def diferenca(va: str | None, vb: str | None) -> str | None:
        return None if va is None or vb is None else str(Decimal(vb) - Decimal(va))

    ta, tb = tributos(a), tributos(b)
    nomes = [n for _, _, _, _, n in PARTES if n in ta or n in tb]
    linhas = []
    for nome in nomes:
        va = ta.get(nome, {}).get("valor")
        vb = tb.get(nome, {}).get("valor")
        linhas.append({"tributo": nome, "a": va, "b": vb, "diferenca": diferenca(va, vb)})
    return {"entrada": entrada, "tributos": linhas,
            "total": {"a": total(a), "b": total(b), "diferenca": diferenca(total(a), total(b))}}
