"""Simulação ponta a ponta no núcleo, com uma porta falsa que devolve respostas oficiais gravadas."""

from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from tests.conftest import contrato
from tests.unidade.test_trilha import CLASS_000001, CLASS_200028, SERVICO_EDUCACAO, VENDA_BEM
from trilha_fiscal.nucleo.dominio import (
    AliquotasInformadas,
    CategoriaServico,
    Destinatario,
    Local,
    Operacao,
    TributosAtuais,
)
from trilha_fiscal.nucleo.simulacao import (
    AVISO_LEGAL,
    comparar,
    interpretar,
    montar_requisicao,
    montar_requisicao_base,
    operacao_de_dict,
    operacao_para_dict,
    simular,
)
from trilha_fiscal.nucleo.trilha import avaliar

AGORA = datetime(2026, 12, 2, 15, 0, tzinfo=timezone.utc)
VERSAO = contrato("versao")["resposta"]


class PortaFalsa:
    """Faz o papel do componente oficial com respostas gravadas dele."""

    def __init__(self, resposta: dict | None = None, classificacoes: dict | None = None, base: dict | None = None):
        self.resposta = resposta
        self.base = base
        self.pedidos_base: list[tuple[str, dict]] = []
        self.classificacoes = classificacoes if classificacoes is not None else {"000001": CLASS_000001, "200028": CLASS_200028}
        self.requisicoes: list[dict] = []

    def classificacao(self, cclasstrib: str, data: date) -> dict | None:
        return self.classificacoes.get(cclasstrib)

    def calcular(self, requisicao: dict) -> dict:
        self.requisicoes.append(requisicao)
        return self.resposta

    def versao(self) -> dict:
        return VERSAO

    def base_calculo(self, documento: str, corpo: dict) -> dict:
        """Sem resposta gravada, devolve a base sem dedução nenhuma (o valor informado)."""
        self.pedidos_base.append((documento, corpo))
        if self.base is not None:
            return self.base
        return {"baseRG": corpo.get("vProd", corpo.get("vServ")), "avisos": []}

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


# --- lacunas apontadas pelos testes de mutação ------------------------------------------------------

import copy  # noqa: E402
import hashlib  # noqa: E402

from trilha_fiscal.nucleo import simulacao as modulo_simulacao  # noqa: E402


def test_formato_canonico_do_hash_esta_fixado():
    """Mudar este formato muda o hash de todo recibo já emitido: a reprodução deixaria de bater."""
    assert modulo_simulacao._canonico({"b": 1, "a": ["ç", 2.5]}) == '{"a":["ç",2.5],"b":1}'.encode("utf-8")


def test_hash_cobre_entrada_versoes_e_resposta_oficial(pacote):
    """Sem base oficial (documento para o qual o componente não calcula a base), o formato é o da 0.1.0."""
    op = replace(SERVICO_EDUCACAO, categoria_servico=CategoriaServico.TRANSPORTE_CARGA, situacao_local=None,
                 destino=Local(uf="GO", municipio=5201108), documento="cte", tributos_atuais=None)
    recibo = simular(op, pacote, PortaFalsa(RESP_EDUCACAO, classificacoes={"200028": {**CLASS_200028, "tiposDfeClassificacao": [{"sigla": "CT-e"}]}}), agora=AGORA)
    assert recibo["resposta_oficial"] is not None and recibo["resposta_base"] is None
    esperado = hashlib.sha256(modulo_simulacao._canonico(
        {"entrada": recibo["entrada"], "versoes": recibo["versoes"], "resposta_oficial": recibo["resposta_oficial"]})).hexdigest()
    assert recibo["hash"] == esperado


def test_entrada_diferente_da_hash_diferente(pacote):
    a = simular(VENDA_BEM, pacote, PortaFalsa(RESP_BEM), agora=AGORA)
    b = simular(replace(VENDA_BEM, descricao="Outro notebook"), pacote, PortaFalsa(RESP_BEM), agora=AGORA)
    assert a["hash"] != b["hash"]


def test_id_da_requisicao_vem_da_entrada(pacote):
    a = simular(VENDA_BEM, pacote, PortaFalsa(RESP_BEM), agora=AGORA)
    esperado = "trilha-" + hashlib.sha256(modulo_simulacao._canonico(a["entrada"])).hexdigest()[:16]
    assert a["requisicao_oficial"]["id"] == esperado
    b = simular(replace(VENDA_BEM, valor=Decimal("999")), pacote, PortaFalsa(RESP_BEM), agora=AGORA)
    assert b["requisicao_oficial"]["id"] != esperado


class PortaGravadora(PortaFalsa):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.consultas: list[tuple] = []

    def classificacao(self, cclasstrib, data):
        self.consultas.append(("classificacao", cclasstrib, data))
        return super().classificacao(cclasstrib, data)

    def nome_municipio(self, uf, codigo):
        self.consultas.append(("municipio", uf, codigo))
        return super().nome_municipio(uf, codigo)


def test_classificacao_e_municipio_sao_consultados_com_data_e_uf(pacote):
    porta = PortaGravadora(RESP_BEM)
    simular(VENDA_BEM, pacote, porta, agora=AGORA)
    assert ("classificacao", "000001", date(2026, 12, 2)) in porta.consultas
    assert ("municipio", "GO", 5201108) in porta.consultas


def test_sem_data_a_classificacao_nao_e_consultada(pacote):
    porta = PortaGravadora(RESP_BEM)
    simular(replace(VENDA_BEM, data=None), pacote, porta, agora=AGORA)
    assert not [c for c in porta.consultas if c[0] == "classificacao"]


def test_recibo_traz_todos_os_campos_de_cada_tributo(pacote):
    cbs = simular(SERVICO_EDUCACAO, pacote, PortaFalsa(RESP_EDUCACAO), agora=AGORA)["resultado"]["tributos"]["CBS"]
    assert {k: cbs[k] for k in ("base", "aliquota", "reducao", "aliquota_efetiva", "valor")} == {
        "base": "1200.00", "aliquota": "0.90", "reducao": "60.00", "aliquota_efetiva": "0.36", "valor": "4.32"}
    assert simular(VENDA_BEM, pacote, PortaFalsa(RESP_BEM), agora=AGORA)["resultado"]["tributos"]["IBS estadual"]["reducao"] is None


def test_resposta_sem_memoria_de_calculo_vira_memoria_vazia():
    resposta = copy.deepcopy(RESP_BEM)
    resposta["objetos"][0]["tribCalc"]["IBSCBS"].pop("memoriaCalculo", None)
    assert all(t.memoria == "" for t in interpretar(resposta).tributos.values())


def test_erro_de_entrada_nao_tem_total(pacote):
    recibo = simular(VENDA_BEM, pacote, PortaFalsa(contrato("calculo-2026-item-inconsistente")["resposta"]), agora=AGORA)
    assert recibo["resultado"]["total"] is None


def test_descricao_e_documento_vao_e_voltam_do_json():
    op = replace(VENDA_BEM, descricao="Notebook", documento="nfe")
    assert operacao_de_dict(operacao_para_dict(op)) == op


def test_comparar_mostra_os_valores_de_cada_lado(pacote):
    a = simular(VENDA_BEM, pacote, PortaFalsa(RESP_BEM), agora=AGORA)
    b = simular(replace(VENDA_BEM, valor=Decimal("2000.00")), pacote, PortaFalsa(RESP_BEM), agora=AGORA)
    assert comparar(a, b)["entrada"] == [{"campo": "valor", "a": "1000.00", "b": "2000.00"}]


def test_comparar_lista_os_tributos_mesmo_quando_so_um_lado_tem_resultado(pacote):
    sem = simular(replace(VENDA_BEM, ncm=None), pacote, PortaFalsa(RESP_BEM), agora=AGORA)
    com = simular(VENDA_BEM, pacote, PortaFalsa(RESP_BEM), agora=AGORA)
    for diff in (comparar(sem, com), comparar(com, sem)):
        assert [d["tributo"] for d in diff["tributos"]] == ["CBS", "IBS estadual", "IBS municipal"]


def test_visao_tecnica_mostra_os_numeros_de_cada_etapa_e_do_xml(pacote):
    explicacao = simular(SERVICO_EDUCACAO, pacote, PortaFalsa(RESP_EDUCACAO), agora=AGORA)["explicacao"]
    etapas = {e["passo"]: e["resultado"] for e in explicacao["tecnico"]["etapas"]}
    assert etapas["Base de cálculo"] == "1200.00"
    assert (etapas["Alíquota da CBS"], etapas["Alíquota efetiva da CBS"], etapas["Valor da CBS"]) == ("0.90", "0.36", "4.32")
    assert explicacao["tecnico"]["campos_xml"] == [
        {"tag": "IBSCBS/CST", "valor": "200"}, {"tag": "IBSCBS/cClassTrib", "valor": "200028"},
        {"tag": "gIBSCBS/vBC", "valor": "1200.00"},
        {"tag": "gCBS/pCBS", "valor": "0.90"}, {"tag": "gCBS/vCBS", "valor": "4.32"},
        {"tag": "gIBSUF/pIBSUF", "valor": "0.10"}, {"tag": "gIBSUF/vIBSUF", "valor": "0.48"},
        {"tag": "gIBSMun/pIBSMun", "valor": "0.00"}, {"tag": "gIBSMun/vIBSMun", "valor": "0.00"},
    ]
    negocio = explicacao["negocio"]
    assert (negocio["total"], negocio["base"]) == ("4.80", "1200.00")
    assert negocio["rotulo"] == "Resultado do componente oficial da Receita Federal"


def test_servico_explica_que_a_situacao_escolhida_define_o_local(pacote):
    sensibilidade = simular(SERVICO_EDUCACAO, pacote, PortaFalsa(RESP_EDUCACAO), agora=AGORA)["explicacao"]["sensibilidade"]
    assert "situacao_local" in {s["parametro"] for s in sensibilidade}


# --- base de cálculo pelo componente oficial ---------------------------------------------------------


def test_corpo_da_base_da_nfe_segue_o_contrato_oficial(pacote):
    op = replace(VENDA_BEM, valor=Decimal("22.90"), tributos_atuais=TributosAtuais(icms=Decimal("4.12")))
    av = avaliar(op, pacote, CLASS_000001)
    documento, corpo = montar_requisicao_base(op, av)
    gravado = contrato("base-nfe-2026-nota-publica")["requisicao"]
    assert gravado["caminho"] == "/base-calculo/base-calculo-unificada"
    assert documento == "nfe"
    assert corpo == {**gravado["corpo"], "vPIS": 0.0, "vCOFINS": 0.0}


def test_corpo_da_base_da_nfce_usa_o_modelo_65(pacote):
    op = replace(VENDA_BEM, presencial=True, destinatario=Destinatario.CONSUMIDOR_FINAL)
    av = avaliar(op, pacote, CLASS_000001)
    documento, corpo = montar_requisicao_base(op, av)
    assert (documento, corpo["tipoDocumento"], corpo["natureza"]) == ("nfce", 65, "BEM")


def test_corpo_da_base_da_nfse_segue_o_contrato_oficial(pacote):
    op = replace(SERVICO_EDUCACAO, tributos_atuais=TributosAtuais(iss=Decimal("60"), pis=Decimal("7.8"), cofins=Decimal("36")))
    av = avaliar(op, pacote, CLASS_200028)
    documento, corpo = montar_requisicao_base(op, av)
    gravado = contrato("base-nfse-2026")["requisicao"]
    assert gravado["caminho"] == "/base-calculo/base-calculo-unificada-nfse"
    assert (documento, corpo) == ("nfse", gravado["corpo"])


def test_documento_sem_base_oficial_nao_monta_corpo(pacote):
    op = replace(SERVICO_EDUCACAO, categoria_servico=CategoriaServico.TRANSPORTE_CARGA, situacao_local=None,
                 destino=Local(uf="GO", municipio=5201108), tributos_atuais=None)
    av = avaliar(op, pacote, CLASS_200028)
    assert av.documento == "cte"
    assert montar_requisicao_base(op, av) is None


def test_nota_publica_de_homologacao_bate_com_a_trilha(pacote):
    """NF-e autorizada (cStat 100) em homologação, divulgada como exemplo: a Trilha chega ao mesmo vBC,
    vCBS, vIBSUF e vIBSMun que estão no item da nota."""
    op = replace(VENDA_BEM, data=date(2026, 11, 6), ncm="60033000", valor=Decimal("22.90"), presencial=False,
                 destinatario=Destinatario.CONSUMIDOR_FINAL, documento="nfe",
                 origem=Local(uf="SP", municipio=3550308), destino=Local(uf="SP", municipio=3550308),
                 tributos_atuais=TributosAtuais(icms=Decimal("4.12")))
    porta = PortaFalsa(contrato("calculo-2026-nota-publica")["resposta"], base=contrato("base-nfe-2026-nota-publica")["resposta"])
    recibo = simular(op, pacote, porta, agora=AGORA)
    assert porta.requisicoes[0]["itens"][0]["baseCalculo"] == 18.78
    t = recibo["resultado"]["tributos"]
    assert (t["CBS"]["base"], t["CBS"]["valor"], t["IBS estadual"]["valor"], t["IBS municipal"]["valor"]) == ("18.78", "0.17", "0.02", "0.00")
    assert recibo["conferencia"]["ok"]


def test_recibo_guarda_o_pedido_e_a_resposta_da_base(pacote):
    porta = PortaFalsa(RESP_BEM, base=contrato("base-nfe-2026-sem-tributos")["resposta"])
    recibo = simular(VENDA_BEM, pacote, porta, agora=AGORA)
    assert recibo["requisicao_base"] == {"documento": "nfe", "corpo": porta.pedidos_base[0][1]}
    assert recibo["resposta_base"] == contrato("base-nfe-2026-sem-tributos")["resposta"]


def test_hash_cobre_a_resposta_da_base_quando_ela_existe(pacote):
    import hashlib, json as _json
    porta = PortaFalsa(RESP_BEM, base=contrato("base-nfe-2026-sem-tributos")["resposta"])
    recibo = simular(VENDA_BEM, pacote, porta, agora=AGORA)
    doc = {"entrada": recibo["entrada"], "versoes": recibo["versoes"], "resposta_oficial": recibo["resposta_oficial"],
           "resposta_base": recibo["resposta_base"]}
    canonico = _json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    assert recibo["hash"] == hashlib.sha256(canonico).hexdigest()


def test_avisos_do_componente_sobre_a_base_viram_hipoteses(pacote):
    op = replace(VENDA_BEM, data=date(2027, 3, 10), aliquotas=AliquotasInformadas(Decimal("8.8"), Decimal("0.05"), Decimal("0.05")),
                 tributos_atuais=TributosAtuais(icms=Decimal("10"), pis=Decimal("1.65"), cofins=Decimal("7.6")), valor=Decimal("100"))
    porta = PortaFalsa(_so_item("calculo-2027-aliquota-informada", 0), base=contrato("base-nfce-2027-pis-ignorado")["resposta"])
    recibo = simular(op, pacote, porta, agora=AGORA)
    assert any("vPIS não compõe as bases para o ano 2027" in h for h in recibo["hipoteses"])


def test_explicacao_mostra_de_onde_veio_a_base(pacote):
    op = replace(VENDA_BEM, valor=Decimal("22.90"), tributos_atuais=TributosAtuais(icms=Decimal("4.12")))
    porta = PortaFalsa(RESP_BEM, base=contrato("base-nfe-2026-nota-publica")["resposta"])
    explicacao = simular(op, pacote, porta, agora=AGORA)["explicacao"]
    passo = next(e for e in explicacao["tecnico"]["etapas"] if e["passo"] == "Base de cálculo")
    assert "22.90" in passo["formula"] and "ICMS 4.12" in passo["formula"]
    assert "componente oficial" in passo["formula"]


def test_tributos_atuais_vao_e_voltam_do_dicionario():
    op = replace(VENDA_BEM, tributos_atuais=TributosAtuais(icms=Decimal("4.12"), pis=Decimal("0.5")))
    d = operacao_para_dict(op)
    assert d["tributos_atuais"] == {"icms": "4.12", "pis": "0.5", "cofins": "0", "iss": "0"}
    assert operacao_de_dict(d) == op
    assert operacao_de_dict({**d, "tributos_atuais": None}).tributos_atuais is None


def test_servico_em_nfe_manda_iss_e_natureza_servico(pacote):
    """Serviço escolhido para NF-e (a Trilha avisa que o usual é a NFS-e): a base tira ISS, não ICMS."""
    op = replace(SERVICO_EDUCACAO, documento="nfe", tributos_atuais=TributosAtuais(iss=Decimal("60")))
    av = avaliar(op, pacote, CLASS_200028)
    documento, corpo = montar_requisicao_base(op, av)
    assert documento == "nfe"
    assert (corpo["natureza"], corpo["vISSQN"]) == ("SERVICO", 60.0)
    assert "vICMS" not in corpo


def test_explicacao_sem_base_oficial_cita_a_lc_214(pacote):
    op = replace(SERVICO_EDUCACAO, categoria_servico=CategoriaServico.TRANSPORTE_CARGA, situacao_local=None,
                 destino=Local(uf="GO", municipio=5201108), documento="cte", tributos_atuais=None)
    porta = PortaFalsa(RESP_EDUCACAO, classificacoes={"200028": {**CLASS_200028, "tiposDfeClassificacao": [{"sigla": "CT-e"}]}})
    passo = simular(op, pacote, porta, agora=AGORA)["explicacao"]["tecnico"]["etapas"][0]
    assert (passo["formula"], passo["fonte"]) == ("valor da operação", "LC 214, art. 12, § 2º")
    assert porta.pedidos_base == []
