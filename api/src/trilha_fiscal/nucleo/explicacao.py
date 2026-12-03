"""As duas leituras do resultado: visão de negócio (sem jargão) e visão técnica (para ERP e QA)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from trilha_fiscal.nucleo.dominio import Avaliacao, Natureza, Operacao
from trilha_fiscal.nucleo.pacote import Pacote

ARTIGO = {"CBS": "da", "IBS estadual": "do", "IBS municipal": "do"}
CAMPOS_XML = {"CBS": ("gCBS", "pCBS", "vCBS"), "IBS estadual": ("gIBSUF", "pIBSUF", "vIBSUF"), "IBS municipal": ("gIBSMun", "pIBSMun", "vIBSMun")}


def brl(valor: Decimal) -> str:
    inteiro, centavos = f"{valor:,.2f}".split(".")
    return f"R$ {inteiro.replace(',', '.')},{centavos}"


def pct(valor: Decimal) -> str:
    return f"{valor:.2f}".replace(".", ",") + "%"


def _inteiro(valor: Decimal) -> str:
    return f"{valor.normalize():f}".replace(".", ",")


def explicar(op: Operacao, av: Avaliacao, resultado: Any, pacote: Pacote,
             classificacao: dict[str, Any], nome_local: str, *, base_oficial: bool = False) -> dict[str, Any]:
    tributos = resultado.tributos
    base = next(iter(tributos.values())).base
    oficial = resultado.estado == "CALCULADO"
    regra_local = av.local_operacao

    frases = [f"{nome}: {brl(t.valor)} ({pct(t.aliquota_efetiva)} sobre a base)." for nome, t in tributos.items()]
    frases.append(f"Isso equivale a {pct(resultado.total / op.valor * 100)} do valor da operação.")
    if base_oficial and base != op.valor:
        frases.append(f"A base ({brl(base)}) é menor que o valor ({brl(op.valor)}) porque tributos atuais destacados saem dela na transição.")
    frases.append(f"Local da operação: {nome_local}. {regra_local.texto} ({regra_local.dispositivo}).")
    reducoes = {t.reducao for t in tributos.values() if t.reducao}
    for reducao in sorted(reducoes):
        frases.append(f"A classificação {op.cclasstrib} ({classificacao['descricao']}) reduz as alíquotas em {_inteiro(reducao)}%.")
    for marco in av.marcos:
        if marco["id"].startswith("dispensa"):
            frases.append(f"{marco['texto']} (LC 214, {marco['dispositivo']}).")

    documento = pacote.documento(av.documento)
    formula_base, fonte_base = "valor da operação", f"LC 214, {pacote.regras['base']['dispositivo']}"
    if base_oficial:
        t = op.tributos_atuais
        partes = [f"{nome} {v}" for nome, v in (("ICMS", t.icms), ("ISS", t.iss), ("PIS", t.pis), ("Cofins", t.cofins)) if v]
        formula_base = f"valor {op.valor}" + "".join(f" − {p}" for p in partes) + ", calculada pelo componente oficial (base de cálculo unificada)"
        fonte_base = "Calculadora oficial (calc-rr)"
    etapas = [{"passo": "Base de cálculo", "formula": formula_base, "resultado": str(base), "fonte": fonte_base}]
    for nome, t in tributos.items():
        de = ARTIGO[nome]
        etapas.append({"passo": f"Alíquota {de} {nome}", "formula": "componente oficial, vigente na data", "resultado": str(t.aliquota),
                       "fonte": "Calculadora oficial (calc-rr)"})
        if t.reducao is not None:
            etapas.append({"passo": f"Alíquota efetiva {de} {nome}", "formula": f"{t.aliquota} × (1 − {t.reducao}/100), 4 casas",
                           "resultado": str(t.aliquota_efetiva), "fonte": f"cClassTrib {op.cclasstrib}"})
        etapas.append({"passo": f"Valor {de} {nome}", "formula": f"{t.base} × {t.aliquota_efetiva} / 100, 2 casas, empate para o par",
                       "resultado": str(t.valor), "fonte": "Calculadora oficial 1.7.2+ (CHANGELOG)"})

    campos_xml = [{"tag": "IBSCBS/CST", "valor": resultado.cst}, {"tag": "IBSCBS/cClassTrib", "valor": resultado.cclasstrib},
                  {"tag": "gIBSCBS/vBC", "valor": str(base)}]
    for nome, t in tributos.items():
        grupo, p, v = CAMPOS_XML[nome]
        campos_xml += [{"tag": f"{grupo}/{p}", "valor": str(t.aliquota)}, {"tag": f"{grupo}/{v}", "valor": str(t.valor)}]

    sensibilidade = [
        {"parametro": "data", "efeito": "Em 2026 valem as alíquotas de teste (CBS 0,9% e IBS 0,1%). Em 2027 e 2028 o IBS passa a 0,05% estadual e 0,05% municipal, e a CBS depende da alíquota de referência.",
         "fonte": "LC 214, arts. 343 a 347"},
        {"parametro": "cclasstrib", "efeito": f"Define o tratamento tributário; o desta classificação é '{classificacao['descricaoTratamentoTributario']}'. Outra classificação pode reduzir, zerar ou suspender o tributo.",
         "fonte": "Tabela cClassTrib do componente oficial"},
        {"parametro": "local", "efeito": "O IBS vai para o estado e o município do local da operação. Mudar o local muda quem recebe.",
         "fonte": "LC 214, art. 11"},
        {"parametro": "valor", "efeito": "A base é o valor da operação menos os tributos atuais destacados: o tributo cresce na mesma proporção.",
         "fonte": f"LC 214, {pacote.regras['base']['dispositivo']}"},
    ]
    if op.natureza is Natureza.BEM:
        sensibilidade.append({"parametro": "presencial", "efeito": "Entrega no balcão usa o local do estabelecimento; entrega em outro lugar usa o destino final.",
                              "fonte": "LC 214, art. 11, § 1º, I"})
    else:
        sensibilidade.append({"parametro": "situacao_local", "efeito": "A situação do serviço escolhida decide qual inciso do art. 11 define o local.",
                              "fonte": "LC 214, art. 11"})

    return {
        "negocio": {
            "rotulo": "Resultado do componente oficial da Receita Federal" if oficial
            else "Simulação com alíquotas informadas: estimativa, não é cálculo oficial",
            "manchete": f"{brl(resultado.total)} de IBS e CBS sobre {brl(base)}",
            "frases": frases,
            "total": str(resultado.total),
            "base": str(base),
        },
        "tecnico": {
            "codigos": {"CST": resultado.cst, "cClassTrib": resultado.cclasstrib, "documento": f"{documento['nome']} (modelo {documento['modelo']})"},
            "etapas": etapas,
            "memoria_oficial": {nome: t.memoria for nome, t in tributos.items()},
            "campos_xml": campos_xml,
        },
        "sensibilidade": sensibilidade,
    }
