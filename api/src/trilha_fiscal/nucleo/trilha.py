"""A trilha guiada: da operação descrita até o que pode ser calculado e em qual documento.

`avaliar` é uma função pura. Ela recebe a operação, o pacote de dados e o registro oficial da
cClassTrib (lido do componente da Receita pelo adaptador) e devolve o que falta perguntar, o que
impede seguir, onde é o local da operação e qual documento costuma acompanhar a operação.
Quando os dados não sustentam uma conclusão, ela pergunta ou para. Nunca completa sozinha.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from trilha_fiscal.nucleo.dominio import (
    Avaliacao,
    CategoriaServico,
    Destinatario,
    Impedimento,
    Local,
    LocalOperacao,
    Natureza,
    Operacao,
    Pergunta,
    Regime,
    SugestaoDocumento,
)
from trilha_fiscal.nucleo.pacote import Pacote

INICIO_REFORMA = date(2026, 1, 1)
INICIO_ALIQUOTA_INFORMADA = date(2027, 1, 1)

SITUACOES_POR_CATEGORIA = {
    CategoriaServico.GERAL: ["servico-pessoa-presencial", "servico-imovel", "servico-bem-movel", "servico-evento", "servico-demais"],
    CategoriaServico.COMUNICACAO: ["comunicacao-fisica", "servico-demais"],
}
SITUACAO_AUTOMATICA = {
    CategoriaServico.TRANSPORTE_CARGA: "transporte-carga",
    CategoriaServico.TRANSPORTE_PASSAGEIROS: "transporte-passageiros",
}
# Documentos para os quais o componente oficial 1.7.3 calcula a base (base-calculo-unificada e -nfse).
BASE_OFICIAL = {"nfe", "nfce", "nfse"}
CAMPOS_TRIBUTOS_ATUAIS = {Natureza.BEM: [("icms", "ICMS"), ("pis", "PIS"), ("cofins", "Cofins")],
                          Natureza.SERVICO: [("iss", "ISS"), ("pis", "PIS"), ("cofins", "Cofins")]}
MOTIVO_TRIBUTOS_ATUAIS = (
    "Na transição, eles não entram na base do IBS e da CBS (ICMS e ISS de 2026 a 2032; PIS e Cofins em 2026). "
    "A Trilha manda os valores para o componente oficial, que calcula a base. Se não houver, informe 0.")
ROTULO_PAPEL = {"origem": "estabelecimento do fornecedor (ou início do trajeto)", "destino": "destino", "prestacao": "local da prestação"}


def _opcoes(pares: list[tuple[str, str]]) -> list[dict[str, str]]:
    return [{"valor": valor, "rotulo": rotulo} for valor, rotulo in pares]


def _data(op: Operacao, pacote: Pacote, a: Avaliacao) -> None:
    if op.data is None:
        a.perguntas.append(Pergunta("data", "Em que data acontece a operação (fato gerador)?",
                                    "Alíquotas, classificações e prazos dependem da vigência na data da operação."))
        return
    if op.data < INICIO_REFORMA:
        a.impedimentos.append(Impedimento(
            "antes-da-reforma",
            "IBS e CBS valem para fatos geradores a partir de 01/01/2026 (LC 214, arts. 343 e 346). Antes disso, nada a simular aqui.",
            ["lc214"]))
        return
    a.marcos = pacote.marcos_vigentes(op.data)


def _regime(op: Operacao, pacote: Pacote, a: Avaliacao) -> None:
    if op.regime is None:
        a.perguntas.append(Pergunta(
            "regime", "Qual é o regime tributário de quem emite a nota?",
            "O Simples Nacional segue regras e um componente oficial próprios.",
            _opcoes([(Regime.REGULAR, "Regime regular (Lucro Real ou Presumido)"), (Regime.SIMPLES, "Simples Nacional")])))
    elif op.regime is Regime.SIMPLES:
        limite = next(item for item in pacote.fora_do_mvp if item["id"] == "simples-nacional")
        a.impedimentos.append(Impedimento("simples-nacional", limite["motivo"], list(limite["fontes"])))


def _item(op: Operacao, a: Avaliacao) -> None:
    if op.natureza is None:
        a.perguntas.append(Pergunta("natureza", "A operação é venda de mercadoria ou prestação de serviço?",
                                    "O local da operação e o documento mudam conforme a natureza.",
                                    _opcoes([(Natureza.BEM, "Venda de mercadoria (bem)"), (Natureza.SERVICO, "Prestação de serviço")])))
        return
    if op.natureza is Natureza.BEM:
        if not re.fullmatch(r"\d{8}", op.ncm or ""):
            a.perguntas.append(Pergunta("ncm", "Qual é a NCM do produto?",
                                        "A NCM tem 8 dígitos, sem pontos, e liga o produto à classificação tributária."))
        if op.destinatario is None:
            a.perguntas.append(Pergunta("destinatario", "Quem compra: uma empresa contribuinte ou um consumidor final?",
                                        "O documento usual muda conforme o comprador.",
                                        _opcoes([(Destinatario.CONTRIBUINTE, "Empresa contribuinte"), (Destinatario.CONSUMIDOR_FINAL, "Consumidor final")])))
        if op.presencial is None:
            a.perguntas.append(Pergunta("presencial", "A entrega acontece no estabelecimento, na presença do comprador?",
                                        "Define o local da operação: o estabelecimento ou o destino final (LC 214, art. 11, § 1º, I).",
                                        _opcoes([("true", "Sim, no balcão"), ("false", "Não, é entregue em outro lugar")])))
        return
    if not re.fullmatch(r"\d{9}", op.nbs or ""):
        a.perguntas.append(Pergunta("nbs", "Qual é a NBS do serviço?",
                                    "A NBS tem 9 dígitos, sem pontos, e liga o serviço à classificação tributária."))
    if op.categoria_servico is None:
        a.perguntas.append(Pergunta("categoria_servico", "Que tipo de serviço é?",
                                    "Transporte, comunicação e energia têm documento e local próprios.",
                                    _opcoes([(c, c.value) for c in CategoriaServico])))


def _situacao_servico(op: Operacao, pacote: Pacote, a: Avaliacao) -> str | None:
    categoria = op.categoria_servico
    if categoria is None:
        return None
    if categoria in SITUACAO_AUTOMATICA:
        return SITUACAO_AUTOMATICA[categoria]
    if categoria not in SITUACOES_POR_CATEGORIA:
        a.impedimentos.append(Impedimento(
            "local-nao-modelado",
            "O local da operação de energia elétrica ainda não está modelado na Trilha. Ela não conclui o local sozinha.",
            []))
        return None
    permitidas = SITUACOES_POR_CATEGORIA[categoria]
    if op.situacao_local in permitidas:
        return op.situacao_local
    opcoes = [{"valor": i, "rotulo": pacote.regra_local(i)["texto"], "dispositivo": pacote.regra_local(i)["dispositivo"]} for i in permitidas]
    a.perguntas.append(Pergunta("situacao_local", "Qual destas situações descreve o serviço?",
                                "O local da operação do serviço depende da situação (LC 214, art. 11). A Trilha não deduz sozinha.",
                                opcoes))
    return None


def _local(op: Operacao, pacote: Pacote, a: Avaliacao) -> None:
    if op.natureza is Natureza.BEM:
        if op.presencial is None:
            return
        regra_id = "bem-presencial" if op.presencial else "bem-nao-presencial"
        a.hipoteses.append("Considera que o bem não é veículo automotor, que segue regra própria (LC 214, art. 11, § 1º, II).")
    elif op.natureza is Natureza.SERVICO:
        regra_id = _situacao_servico(op, pacote, a)
        if regra_id is None:
            return
        if regra_id == "servico-demais":
            a.hipoteses.append("Considera operação onerosa com adquirente domiciliado no País (LC 214, art. 11, X, a, 1).")
    else:
        return
    regra = pacote.regra_local(regra_id)
    papel = regra["local"]
    local: Local = getattr(op, papel)
    faltando = False
    if not re.fullmatch(r"[A-Z]{2}", local.uf or ""):
        a.perguntas.append(Pergunta(f"{papel}.uf", f"Em que UF fica o {ROTULO_PAPEL[papel]}?", f"{regra['texto']} ({regra['dispositivo']})"))
        faltando = True
    if local.municipio is None or not 1_000_000 <= local.municipio <= 9_999_999:
        a.perguntas.append(Pergunta(f"{papel}.municipio", f"Qual é o município (código IBGE de 7 dígitos) do {ROTULO_PAPEL[papel]}?",
                                    f"{regra['texto']} ({regra['dispositivo']})"))
        faltando = True
    if not faltando:
        a.local_operacao = LocalOperacao(regra_id, regra["texto"], regra["dispositivo"], regra["fonte"], papel, local)


def _valor(op: Operacao, pacote: Pacote, a: Avaliacao) -> None:
    if op.valor is None or op.valor <= 0:
        base = pacote.regras["base"]
        a.perguntas.append(Pergunta("valor", "Qual é o valor da operação?",
                                    f"{base['texto']} (LC 214, {base['dispositivo']})"))


def _classificacao(op: Operacao, classificacao: dict[str, Any] | None, a: Avaliacao) -> None:
    if op.cclasstrib is None:
        a.perguntas.append(Pergunta(
            "cclasstrib", "Qual é a classificação tributária (cClassTrib) do item?",
            "Ela define se há tributação integral, redução, isenção ou outro tratamento. A Trilha não adivinha: escolha na lista oficial."))
        return
    if classificacao is None:
        a.impedimentos.append(Impedimento(
            "classificacao-inexistente",
            f"A cClassTrib {op.cclasstrib} não foi encontrada na tabela oficial vigente na data da operação.",
            ["calc-rr", "tabela-cclasstrib"]))
        return
    if op.cst is not None and op.cst != op.cclasstrib[:3]:
        a.impedimentos.append(Impedimento(
            "cst-classificacao",
            f"O CST {op.cst} não corresponde à cClassTrib {op.cclasstrib}: pela tabela oficial, os três primeiros dígitos dela são o CST ({op.cclasstrib[:3]}).",
            ["tabela-cclasstrib"]))
    nomenclatura = classificacao["nomenclatura"]
    if (op.natureza is Natureza.BEM and nomenclatura == "NBS") or (op.natureza is Natureza.SERVICO and nomenclatura == "NCM"):
        esperado = "NCM (mercadoria)" if op.natureza is Natureza.BEM else "NBS (serviço)"
        a.impedimentos.append(Impedimento(
            "classificacao-natureza",
            f"A cClassTrib {op.cclasstrib} ({classificacao['descricao']}) usa {nomenclatura}, mas a operação pede {esperado}.",
            ["calc-rr", "tabela-cclasstrib"]))


def _regras_documento(op: Operacao, pacote: Pacote) -> dict[str, Any] | None:
    for regra in pacote.regras["sugestao_documento"]["regras"]:
        if regra["natureza"] != op.natureza:
            continue
        if op.natureza is Natureza.BEM:
            if regra["destinatario"] == op.destinatario and regra["presencial"] in (None, op.presencial):
                return regra
        elif regra["categoria"] == op.categoria_servico:
            return regra
    return None


def _cobertura(pacote: Pacote, documento: str, op: Operacao, a: Avaliacao) -> dict[str, dict[str, Any]]:
    if op.data is None:
        return {}
    local = a.local_operacao.local if a.local_operacao else None
    uf = local.uf if local else None
    municipio = str(local.municipio) if local else None
    return {asp: pacote.cobertura(documento, asp, uf=uf, municipio=municipio, data=op.data).como_dict() for asp in pacote.aspectos}


def _documento(op: Operacao, pacote: Pacote, classificacao: dict[str, Any] | None, a: Avaliacao) -> None:
    regra = _regras_documento(op, pacote)
    if regra is not None:
        a.documentos_sugeridos = [
            SugestaoDocumento(d, pacote.documento(d)["nome"], regra["texto"], _cobertura(pacote, d, op, a)) for d in regra["documentos"]
        ]
    sugeridos = [s.documento for s in a.documentos_sugeridos]
    if op.documento is not None:
        if op.documento not in {d["id"] for d in pacote.documentos}:
            a.perguntas.append(Pergunta("documento", "Qual documento fiscal acompanha a operação?",
                                        f"'{op.documento}' não é um documento conhecido pela Trilha.",
                                        _opcoes([(d["id"], d["nome"]) for d in pacote.documentos])))
            return
        if sugeridos and op.documento not in sugeridos:
            nomes = " ou ".join(s.nome for s in a.documentos_sugeridos)
            a.avisos.append(f"Pela operação descrita, o usual é {nomes}. Confira se {pacote.documento(op.documento)['nome']} é mesmo o documento certo.")
        escolhido = op.documento
    elif sugeridos:
        escolhido = sugeridos[0]
    else:
        return
    a.documento = escolhido
    a.cobertura_documento = _cobertura(pacote, escolhido, op, a)
    calculo = a.cobertura_documento.get("calculo")
    if calculo is not None and calculo["status"] == "fora-escopo":
        a.impedimentos.append(Impedimento("documento-fora-escopo", calculo["motivo"], calculo["fontes"]))
        return
    sigla = pacote.documento(escolhido)["sigla_classificacao"]
    if classificacao is not None and sigla is not None:
        siglas = [t["sigla"] for t in classificacao["tiposDfeClassificacao"]]
        if sigla not in siglas:
            a.impedimentos.append(Impedimento(
                "classificacao-documento",
                f"Pela tabela oficial, a cClassTrib {op.cclasstrib} não vale na {pacote.documento(escolhido)['nome']}; ela vale em: {', '.join(siglas)}.",
                ["calc-rr", "tabela-cclasstrib"]))


def _tributos_atuais(op: Operacao, a: Avaliacao) -> None:
    if op.natureza is None or op.valor is None or op.valor <= 0 or a.documento is None:
        return
    if a.documento not in BASE_OFICIAL:
        a.hipoteses.append("O componente oficial 1.7.3 só calcula a base para NF-e, NFC-e e NFS-e. Aqui o valor informado é usado "
                           "como base: informe-o já sem ICMS, ISS, PIS e Cofins.")
        return
    campos = CAMPOS_TRIBUTOS_ATUAIS[op.natureza]
    if op.tributos_atuais is None:
        nomes = ", ".join(rotulo for _, rotulo in campos[:-1]) + f" e {campos[-1][1]}"
        a.perguntas.append(Pergunta("tributos_atuais", f"Quanto de {nomes} vem destacado nesta operação?",
                                    MOTIVO_TRIBUTOS_ATUAIS, _opcoes(campos)))
        return
    valores = [getattr(op.tributos_atuais, campo) for campo, _ in campos]
    if any(v < 0 for v in valores) or sum(valores) >= op.valor:
        a.impedimentos.append(Impedimento(
            "tributos-atuais-invalidos",
            "Os tributos atuais destacados não podem ser negativos, e a soma deles precisa ser menor que o valor da operação.",
            ["calc-rr"]))


def _aliquotas(op: Operacao, a: Avaliacao) -> None:
    if op.data is None or op.data < INICIO_REFORMA:
        return
    if op.data < INICIO_ALIQUOTA_INFORMADA:
        if op.aliquotas is not None:
            a.impedimentos.append(Impedimento(
                "aliquota-em-2026",
                "Até 31/12/2026 as alíquotas vêm da própria calculadora oficial (LC 214, arts. 343 e 346). Não informe alíquotas.",
                ["lc214", "calc-rr"]))
        return
    a.tipo_resultado = "simulacao"
    valores = [] if op.aliquotas is None else [op.aliquotas.cbs, op.aliquotas.ibs_uf, op.aliquotas.ibs_mun]
    if not valores or any(v < 0 or v > 100 for v in valores):
        a.perguntas.append(Pergunta(
            "aliquotas", "Quais alíquotas nominais de CBS, IBS estadual e IBS municipal (em %) devem ser usadas?",
            "O componente oficial 1.7.3 ainda não traz as alíquotas a partir de 2027 (a CBS depende do art. 347 da LC 214). "
            "O resultado será uma simulação, não um cálculo oficial."))


def avaliar(op: Operacao, pacote: Pacote, classificacao: dict[str, Any] | None) -> Avaliacao:
    a = Avaliacao()
    _data(op, pacote, a)
    _regime(op, pacote, a)
    _item(op, a)
    _local(op, pacote, a)
    _valor(op, pacote, a)
    _classificacao(op, classificacao, a)
    _documento(op, pacote, classificacao, a)
    _tributos_atuais(op, a)
    _aliquotas(op, a)
    return a
