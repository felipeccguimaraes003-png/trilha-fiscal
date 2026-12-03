"""Trilha guiada: perguntas que faltam, impedimentos, local da operação e documento sugerido.

Regra de ouro: quando os dados não sustentam uma conclusão, a Trilha pergunta ou para.
Ela nunca completa sozinha o que a pessoa não informou.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from tests.conftest import contrato
from trilha_fiscal.nucleo.dominio import (
    AliquotasInformadas,
    CategoriaServico,
    Destinatario,
    Local,
    Natureza,
    Operacao,
    Regime,
    TributosAtuais,
)
from trilha_fiscal.nucleo.trilha import avaliar

GOIANIA = Local(uf="GO", municipio=5208707)
ANAPOLIS = Local(uf="GO", municipio=5201108)
CLASS_000001 = contrato("classtrib-000001")["resposta"]
CLASS_200028 = contrato("classtrib-200028")["resposta"]

VENDA_BEM = Operacao(
    data=date(2026, 12, 2),
    regime=Regime.REGULAR,
    natureza=Natureza.BEM,
    ncm="84713012",
    destinatario=Destinatario.CONTRIBUINTE,
    presencial=False,
    origem=GOIANIA,
    destino=ANAPOLIS,
    valor=Decimal("1000.00"),
    cst="000",
    cclasstrib="000001",
    tributos_atuais=TributosAtuais(),
)

SERVICO_EDUCACAO = Operacao(
    data=date(2026, 12, 2),
    regime=Regime.REGULAR,
    natureza=Natureza.SERVICO,
    categoria_servico=CategoriaServico.GERAL,
    situacao_local="servico-pessoa-presencial",
    nbs="122011200",
    destinatario=Destinatario.CONSUMIDOR_FINAL,
    origem=GOIANIA,
    prestacao=GOIANIA,
    valor=Decimal("1200.00"),
    cst="200",
    cclasstrib="200028",
    tributos_atuais=TributosAtuais(),
)


def campos(avaliacao) -> set[str]:
    return {p.campo for p in avaliacao.perguntas}


def codigos(avaliacao) -> set[str]:
    return {i.codigo for i in avaliacao.impedimentos}


# --- operação completa ---------------------------------------------------------------------------


def test_venda_de_bem_completa_fica_pronta(pacote):
    a = avaliar(VENDA_BEM, pacote, CLASS_000001)
    assert a.pronta
    assert a.perguntas == [] and a.impedimentos == []
    assert a.tipo_resultado == "oficial"


def test_servico_completo_fica_pronto(pacote):
    a = avaliar(SERVICO_EDUCACAO, pacote, CLASS_200028)
    assert a.pronta
    assert a.documento == "nfse"


# --- perguntas -----------------------------------------------------------------------------------


def test_operacao_vazia_pergunta_o_basico_sem_concluir_nada(pacote):
    a = avaliar(Operacao(), pacote, None)
    assert {"data", "regime", "natureza", "valor", "cclasstrib"} <= campos(a)
    assert not a.pronta
    assert a.local_operacao is None
    assert a.documentos_sugeridos == []
    assert a.documento is None


def test_cada_pergunta_explica_por_que_e_feita(pacote):
    for p in avaliar(Operacao(), pacote, None).perguntas:
        assert p.texto.endswith("?")
        assert len(p.motivo) > 10


def test_bem_sem_ncm_pergunta_a_ncm(pacote):
    a = avaliar(replace(VENDA_BEM, ncm=None), pacote, CLASS_000001)
    assert campos(a) == {"ncm"}


@pytest.mark.parametrize("ncm", ["8471301", "847130120", "8471.30.12", "abcdefgh"])
def test_ncm_que_nao_tem_8_digitos_e_perguntada_de_novo(pacote, ncm):
    a = avaliar(replace(VENDA_BEM, ncm=ncm), pacote, CLASS_000001)
    assert campos(a) == {"ncm"}
    assert "8 dígitos" in a.perguntas[0].motivo


@pytest.mark.parametrize("nbs", [None, "12201120", "1220112000"])
def test_servico_sem_nbs_valida_pergunta_a_nbs(pacote, nbs):
    a = avaliar(replace(SERVICO_EDUCACAO, nbs=nbs), pacote, CLASS_200028)
    assert campos(a) == {"nbs"}


@pytest.mark.parametrize("valor", [None, Decimal("0"), Decimal("-1")])
def test_valor_ausente_ou_nao_positivo_e_perguntado(pacote, valor):
    a = avaliar(replace(VENDA_BEM, valor=valor), pacote, CLASS_000001)
    assert campos(a) == {"valor"}
    assert "art. 12" in a.perguntas[0].motivo


def test_sem_cclasstrib_a_trilha_pede_em_vez_de_adivinhar(pacote):
    a = avaliar(replace(VENDA_BEM, cst=None, cclasstrib=None), pacote, None)
    assert campos(a) == {"cclasstrib"}
    assert "não adivinha" in a.perguntas[0].motivo


def test_bem_sem_destinatario_e_sem_presencial_pergunta_os_dois(pacote):
    a = avaliar(replace(VENDA_BEM, destinatario=None, presencial=None), pacote, CLASS_000001)
    assert campos(a) == {"destinatario", "presencial"}
    assert a.local_operacao is None
    assert a.documentos_sugeridos == []


def test_pergunta_de_escolha_traz_as_opcoes(pacote):
    a = avaliar(replace(SERVICO_EDUCACAO, situacao_local=None), pacote, CLASS_200028)
    pergunta = next(p for p in a.perguntas if p.campo == "situacao_local")
    assert {o["valor"] for o in pergunta.opcoes} == {
        "servico-pessoa-presencial", "servico-imovel", "servico-bem-movel", "servico-evento", "servico-demais",
    }
    assert all("art. 11" in o["dispositivo"] for o in pergunta.opcoes)


def test_situacao_de_local_que_nao_serve_para_a_categoria_e_perguntada_de_novo(pacote):
    a = avaliar(replace(SERVICO_EDUCACAO, situacao_local="transporte-carga"), pacote, CLASS_200028)
    assert campos(a) == {"situacao_local"}


def test_servico_sem_categoria_pergunta_a_categoria(pacote):
    a = avaliar(replace(SERVICO_EDUCACAO, categoria_servico=None, situacao_local=None), pacote, CLASS_200028)
    assert "categoria_servico" in campos(a)
    assert "situacao_local" not in campos(a)


# --- local da operação (LC 214, art. 11) -----------------------------------------------------------


def test_bem_entregue_fora_do_estabelecimento_usa_o_destino(pacote):
    a = avaliar(VENDA_BEM, pacote, CLASS_000001)
    assert a.local_operacao.regra == "bem-nao-presencial"
    assert a.local_operacao.local == ANAPOLIS
    assert "art. 11" in a.local_operacao.dispositivo


def test_bem_entregue_no_balcao_usa_o_estabelecimento(pacote):
    a = avaliar(replace(VENDA_BEM, presencial=True, destinatario=Destinatario.CONSUMIDOR_FINAL), pacote, CLASS_000001)
    assert a.local_operacao.regra == "bem-presencial"
    assert a.local_operacao.local == GOIANIA


def test_bem_registra_a_hipotese_de_nao_ser_veiculo(pacote):
    a = avaliar(VENDA_BEM, pacote, CLASS_000001)
    assert any("veículo" in h for h in a.hipoteses)


def test_local_sem_municipio_e_perguntado_no_papel_certo(pacote):
    a = avaliar(replace(VENDA_BEM, destino=Local(uf="GO")), pacote, CLASS_000001)
    assert campos(a) == {"destino.municipio"}
    a = avaliar(replace(VENDA_BEM, destino=Local()), pacote, CLASS_000001)
    assert campos(a) == {"destino.uf", "destino.municipio"}


@pytest.mark.parametrize("municipio", [123, 52087070])
def test_codigo_de_municipio_que_nao_tem_7_digitos_e_perguntado(pacote, municipio):
    a = avaliar(replace(VENDA_BEM, destino=Local(uf="GO", municipio=municipio)), pacote, CLASS_000001)
    assert campos(a) == {"destino.municipio"}


def test_servico_presencial_usa_o_local_da_prestacao(pacote):
    a = avaliar(SERVICO_EDUCACAO, pacote, CLASS_200028)
    assert a.local_operacao.regra == "servico-pessoa-presencial"
    assert a.local_operacao.papel == "prestacao"


def test_demais_servicos_registram_as_hipoteses_do_inciso_x(pacote):
    a = avaliar(replace(SERVICO_EDUCACAO, situacao_local="servico-demais", destino=ANAPOLIS), pacote, CLASS_200028)
    assert a.local_operacao.local == ANAPOLIS
    assert any("onerosa" in h for h in a.hipoteses)


def test_transporte_de_carga_define_o_local_sem_perguntar(pacote):
    op = replace(SERVICO_EDUCACAO, categoria_servico=CategoriaServico.TRANSPORTE_CARGA, situacao_local=None, destino=ANAPOLIS)
    a = avaliar(op, pacote, CLASS_000001)
    assert "situacao_local" not in campos(a)
    assert a.local_operacao.regra == "transporte-carga"
    assert a.documentos_sugeridos[0].documento == "cte"


def test_transporte_de_passageiros_usa_o_inicio_do_trajeto(pacote):
    op = replace(SERVICO_EDUCACAO, categoria_servico=CategoriaServico.TRANSPORTE_PASSAGEIROS, situacao_local=None)
    a = avaliar(op, pacote, CLASS_000001)
    assert a.local_operacao.regra == "transporte-passageiros"
    assert a.local_operacao.papel == "origem"
    assert [s.documento for s in a.documentos_sugeridos] == ["bpe", "cte-os"]


def test_comunicacao_pergunta_se_e_por_meio_fisico(pacote):
    op = replace(SERVICO_EDUCACAO, categoria_servico=CategoriaServico.COMUNICACAO, situacao_local=None)
    a = avaliar(op, pacote, CLASS_000001)
    pergunta = next(p for p in a.perguntas if p.campo == "situacao_local")
    assert {o["valor"] for o in pergunta.opcoes} == {"comunicacao-fisica", "servico-demais"}


def test_energia_eletrica_para_porque_o_local_nao_esta_modelado(pacote):
    op = replace(SERVICO_EDUCACAO, categoria_servico=CategoriaServico.ENERGIA, situacao_local=None)
    a = avaliar(op, pacote, CLASS_000001)
    assert "local-nao-modelado" in codigos(a)
    assert a.local_operacao is None
    assert [s.documento for s in a.documentos_sugeridos] == ["nf3e"]


# --- impedimentos ----------------------------------------------------------------------------------


def test_simples_nacional_fica_fora_do_mvp_com_a_razao_legal(pacote):
    a = avaliar(replace(VENDA_BEM, regime=Regime.SIMPLES), pacote, CLASS_000001)
    assert "simples-nacional" in codigos(a)
    impedimento = next(i for i in a.impedimentos if i.codigo == "simples-nacional")
    assert "art. 348" in impedimento.texto
    assert "lc214" in impedimento.fontes
    assert not a.pronta


def test_data_anterior_a_2026_nao_tem_ibs_nem_cbs(pacote):
    a = avaliar(replace(VENDA_BEM, data=date(2025, 12, 31)), pacote, CLASS_000001)
    assert "antes-da-reforma" in codigos(a)


def test_cclasstrib_de_servico_numa_venda_de_bem_e_barrada(pacote):
    a = avaliar(replace(VENDA_BEM, cst="200", cclasstrib="200028"), pacote, CLASS_200028)
    assert "classificacao-natureza" in codigos(a)


def test_cclasstrib_de_mercadoria_num_servico_e_barrada(pacote):
    so_ncm = {**CLASS_000001, "nomenclatura": "NCM"}
    a = avaliar(SERVICO_EDUCACAO, pacote, so_ncm)
    assert "classificacao-natureza" in codigos(a)


def test_classificacao_sem_nomenclatura_nao_barra_a_natureza(pacote):
    sem = {**CLASS_000001, "nomenclatura": "Não possui"}
    a = avaliar(VENDA_BEM, pacote, sem)
    assert "classificacao-natureza" not in codigos(a)


def test_cclasstrib_que_nao_vale_no_documento_e_barrada_pela_tabela_oficial(pacote):
    # 200028 (educação) só vale na NFS-e pela tabela oficial; numa NF-e é barrada.
    op = replace(SERVICO_EDUCACAO, documento="nfe")
    a = avaliar(op, pacote, CLASS_200028)
    impedimento = next(i for i in a.impedimentos if i.codigo == "classificacao-documento")
    assert "NFS-e" in impedimento.texto
    assert "calc-rr" in impedimento.fontes


def test_cst_diferente_da_classificacao_oficial_e_barrado(pacote):
    a = avaliar(replace(VENDA_BEM, cst="200"), pacote, CLASS_000001)
    assert "cst-classificacao" in codigos(a)


def test_classificacao_desconhecida_pela_tabela_oficial_e_barrada(pacote):
    a = avaliar(replace(VENDA_BEM, cclasstrib="999999"), pacote, None)
    assert "classificacao-inexistente" in codigos(a)


def test_mdfe_escolhido_para_venda_fica_fora_do_escopo(pacote):
    a = avaliar(replace(VENDA_BEM, documento="mdfe"), pacote, CLASS_000001)
    assert "documento-fora-escopo" in codigos(a)


def test_documento_desconhecido_e_perguntado(pacote):
    a = avaliar(replace(VENDA_BEM, documento="nfx"), pacote, CLASS_000001)
    assert campos(a) == {"documento"}


# --- documento sugerido ----------------------------------------------------------------------------


def test_venda_para_empresa_sugere_nfe(pacote):
    a = avaliar(VENDA_BEM, pacote, CLASS_000001)
    assert [s.documento for s in a.documentos_sugeridos] == ["nfe"]
    assert a.documento == "nfe"
    assert a.documentos_sugeridos[0].cobertura["calculo"]["status"] == "coberto"


def test_venda_no_balcao_a_consumidor_sugere_nfce_e_nfe(pacote):
    op = replace(VENDA_BEM, destinatario=Destinatario.CONSUMIDOR_FINAL, presencial=True)
    a = avaliar(op, pacote, CLASS_000001)
    assert [s.documento for s in a.documentos_sugeridos] == ["nfce", "nfe"]


def test_escolher_documento_diferente_do_usual_gera_aviso_e_nao_bloqueia(pacote):
    a = avaliar(replace(VENDA_BEM, documento="nfce"), pacote, CLASS_000001)
    assert a.documento == "nfce"
    assert any("NF-e" in aviso for aviso in a.avisos)
    assert a.pronta


def test_sem_data_sugere_o_documento_mas_nao_afirma_cobertura(pacote):
    a = avaliar(replace(VENDA_BEM, data=None), pacote, CLASS_000001)
    assert a.documento == "nfe"
    assert a.cobertura_documento == {}
    assert a.documentos_sugeridos[0].cobertura == {}
    assert "data" in campos(a)


def test_documento_escolhido_antes_da_natureza_nao_gera_aviso(pacote):
    a = avaliar(Operacao(documento="nfse"), pacote, None)
    assert a.documento == "nfse"
    assert a.avisos == []


def test_cobertura_do_documento_considera_a_localidade(pacote):
    op = replace(SERVICO_EDUCACAO)
    a = avaliar(op, pacote, CLASS_200028)
    assert a.cobertura_documento["regras-locais"]["nivel"] == "municipio"


# --- vigência e alíquotas -------------------------------------------------------------------------


def test_em_2026_o_resultado_e_oficial_e_traz_os_marcos(pacote):
    a = avaliar(VENDA_BEM, pacote, CLASS_000001)
    assert a.tipo_resultado == "oficial"
    assert {"cbs-2026", "ibs-2026", "dispensa-2026"} <= {m["id"] for m in a.marcos}


def test_em_2026_informar_aliquota_e_barrado(pacote):
    op = replace(VENDA_BEM, aliquotas=AliquotasInformadas(Decimal("0.9"), Decimal("0.1"), Decimal("0")))
    assert "aliquota-em-2026" in codigos(avaliar(op, pacote, CLASS_000001))


def test_a_partir_de_2027_sem_aliquota_a_trilha_pede_e_avisa_que_e_simulacao(pacote):
    a = avaliar(replace(VENDA_BEM, data=date(2027, 3, 10)), pacote, CLASS_000001)
    assert campos(a) == {"aliquotas"}
    assert "art. 347" in a.perguntas[0].motivo
    assert a.tipo_resultado == "simulacao"


def test_a_partir_de_2027_com_aliquota_informada_fica_pronta_como_simulacao(pacote):
    op = replace(VENDA_BEM, data=date(2027, 3, 10), aliquotas=AliquotasInformadas(Decimal("8.8"), Decimal("0.05"), Decimal("0.05")))
    a = avaliar(op, pacote, CLASS_000001)
    assert a.pronta
    assert a.tipo_resultado == "simulacao"


@pytest.mark.parametrize("cbs", [Decimal("-1"), Decimal("100.01")])
def test_aliquota_informada_fora_de_0_a_100_e_perguntada(pacote, cbs):
    op = replace(VENDA_BEM, data=date(2027, 3, 10), aliquotas=AliquotasInformadas(cbs, Decimal("0.05"), Decimal("0.05")))
    assert campos(avaliar(op, pacote, CLASS_000001)) == {"aliquotas"}


# --- evidência para a regra do CST ------------------------------------------------------------------


def test_na_tabela_oficial_todo_cclasstrib_comeca_pelo_seu_cst():
    """A Trilha usa os três primeiros dígitos da cClassTrib como CST. Esta é a prova, na tabela oficial gravada."""
    grupos = contrato("situacoes-cbs-ibs")["resposta"]
    pares = [(g["codigo"], c["codigo"]) for g in grupos for c in g["classificacoesTributarias"]]
    assert len(pares) > 100
    assert all(cclasstrib[:3] == cst for cst, cclasstrib in pares)


# --- limites e mensagens (lacunas apontadas pelos testes de mutação) --------------------------------


def test_primeiro_dia_da_reforma_ja_tem_ibs_e_cbs(pacote):
    a = avaliar(replace(VENDA_BEM, data=date(2026, 1, 1)), pacote, CLASS_000001)
    assert a.pronta
    assert a.tipo_resultado == "oficial"


def test_primeiro_dia_da_reforma_nao_aceita_aliquota_informada(pacote):
    op = replace(VENDA_BEM, data=date(2026, 1, 1), aliquotas=AliquotasInformadas(Decimal("0.9"), Decimal("0.1"), Decimal("0")))
    impedimento = next(i for i in avaliar(op, pacote, CLASS_000001).impedimentos if i.codigo == "aliquota-em-2026")
    assert impedimento.fontes == ["lc214", "calc-rr"]


def test_primeiro_dia_de_2027_ja_pede_as_aliquotas(pacote):
    a = avaliar(replace(VENDA_BEM, data=date(2027, 1, 1)), pacote, CLASS_000001)
    assert campos(a) == {"aliquotas"}
    assert a.tipo_resultado == "simulacao"


@pytest.mark.parametrize("cbs", [Decimal("0"), Decimal("100")])
def test_aliquota_informada_nos_limites_0_e_100_e_aceita(pacote, cbs):
    op = replace(VENDA_BEM, data=date(2027, 3, 10), aliquotas=AliquotasInformadas(cbs, Decimal("0.05"), Decimal("0.05")))
    assert avaliar(op, pacote, CLASS_000001).pronta


def test_valor_de_centavos_e_aceito(pacote):
    assert avaliar(replace(VENDA_BEM, valor=Decimal("0.50")), pacote, CLASS_000001).pronta


@pytest.mark.parametrize(("municipio", "aceito"), [(999_999, False), (1_000_000, True), (9_999_999, True), (10_000_000, False)])
def test_codigo_de_municipio_tem_exatamente_7_digitos(pacote, municipio, aceito):
    a = avaliar(replace(VENDA_BEM, destino=Local(uf="GO", municipio=municipio)), pacote, CLASS_000001)
    assert ("destino.municipio" not in campos(a)) is aceito


@pytest.mark.parametrize("destino", [Local(uf=None, municipio=5201108), Local(uf="GO", municipio=None)])
def test_local_incompleto_nao_conclui_o_local_da_operacao(pacote, destino):
    a = avaliar(replace(VENDA_BEM, destino=destino), pacote, CLASS_000001)
    assert a.local_operacao is None


def test_local_concluido_traz_texto_dispositivo_e_fonte(pacote):
    lo = avaliar(VENDA_BEM, pacote, CLASS_000001).local_operacao
    assert lo.texto == pacote.regra_local("bem-nao-presencial")["texto"]
    assert (lo.dispositivo, lo.fonte) == ("art. 11, I e § 1º, I", "lc214")


def test_perguntas_de_escolha_trazem_as_opcoes_que_a_interface_mostra(pacote):
    def opcoes(op, classificacao=None):
        return {p.campo: [o["valor"] for o in p.opcoes] for p in avaliar(op, pacote, classificacao).perguntas}

    inicio = opcoes(Operacao(data=date(2026, 12, 2)))
    assert inicio["regime"] == ["regular", "simples-nacional"]
    assert inicio["natureza"] == ["bem", "servico"]
    bem = opcoes(replace(VENDA_BEM, destinatario=None, presencial=None), CLASS_000001)
    assert bem["destinatario"] == ["contribuinte", "consumidor-final"]
    assert bem["presencial"] == ["true", "false"]
    servico = opcoes(replace(SERVICO_EDUCACAO, categoria_servico=None), CLASS_200028)
    assert servico["categoria_servico"] == [c.value for c in CategoriaServico]
    documento = opcoes(replace(VENDA_BEM, documento="xpto"), CLASS_000001)
    assert documento["documento"] == [d["id"] for d in pacote.documentos]


OPERACOES_COM_PERGUNTAS = [
    Operacao(),
    replace(VENDA_BEM, ncm=None, destinatario=None, presencial=None),
    replace(VENDA_BEM, destino=Local()),
    replace(SERVICO_EDUCACAO, nbs=None, categoria_servico=None),
    replace(SERVICO_EDUCACAO, situacao_local=None),
    replace(VENDA_BEM, data=date(2027, 3, 10)),
    replace(VENDA_BEM, documento="xpto"),
]


@pytest.mark.parametrize("op", OPERACOES_COM_PERGUNTAS)
def test_toda_pergunta_tem_texto_e_motivo(pacote, op):
    a = avaliar(op, pacote, CLASS_200028 if op.natureza is Natureza.SERVICO else CLASS_000001)
    assert a.perguntas
    for p in a.perguntas:
        assert p.texto.endswith("?"), p
        assert len(p.motivo) > 20, p


@pytest.mark.parametrize(("op", "classificacao", "codigo"), [
    (replace(VENDA_BEM, data=date(2025, 12, 31)), CLASS_000001, "antes-da-reforma"),
    (replace(VENDA_BEM, cclasstrib="999999"), None, "classificacao-inexistente"),
    (replace(VENDA_BEM, cst="200"), CLASS_000001, "cst-classificacao"),
    (replace(VENDA_BEM, cst="200", cclasstrib="200028"), CLASS_200028, "classificacao-natureza"),
    (replace(VENDA_BEM, documento="mdfe"), CLASS_000001, "documento-fora-escopo"),
])
def test_todo_impedimento_explica_e_cita_fontes_do_pacote(pacote, op, classificacao, codigo):
    impedimento = next(i for i in avaliar(op, pacote, classificacao).impedimentos if i.codigo == codigo)
    assert len(impedimento.texto) > 20
    assert impedimento.fontes
    assert set(impedimento.fontes) <= {f["id"] for f in pacote.fontes}


def test_classificacao_de_natureza_errada_diz_o_que_a_operacao_pede(pacote):
    bem = avaliar(replace(VENDA_BEM, cst="200", cclasstrib="200028"), pacote, CLASS_200028)
    servico = avaliar(SERVICO_EDUCACAO, pacote, {**CLASS_000001, "nomenclatura": "NCM"})
    assert "pede NCM (mercadoria)" in next(i.texto for i in bem.impedimentos if i.codigo == "classificacao-natureza")
    assert "pede NBS (serviço)" in next(i.texto for i in servico.impedimentos if i.codigo == "classificacao-natureza")


def test_documento_sugerido_explica_o_motivo(pacote):
    sugestao = avaliar(VENDA_BEM, pacote, CLASS_000001).documentos_sugeridos[0]
    assert sugestao.documento == "nfe"
    assert len(sugestao.texto) > 20


# --- tributos atuais fora da base (transição) ------------------------------------------------------
# Achado com uma NF-e autorizada em homologação: R$ 22,90 de produto, R$ 4,12 de ICMS e vBC do IBS/CBS
# de R$ 18,78. A base não é o valor digitado: o componente oficial tira ICMS, ISS, PIS e Cofins.


def test_nfe_pergunta_icms_pis_e_cofins_destacados(pacote):
    a = avaliar(replace(VENDA_BEM, tributos_atuais=None), pacote, CLASS_000001)
    pergunta = next(p for p in a.perguntas if p.campo == "tributos_atuais")
    assert "ICMS, PIS e Cofins" in pergunta.texto
    assert "componente oficial" in pergunta.motivo
    assert [o["valor"] for o in pergunta.opcoes] == ["icms", "pis", "cofins"]


def test_nfse_pergunta_iss_pis_e_cofins_e_nao_icms(pacote):
    a = avaliar(replace(SERVICO_EDUCACAO, tributos_atuais=None), pacote, CLASS_200028)
    pergunta = next(p for p in a.perguntas if p.campo == "tributos_atuais")
    assert "ISS, PIS e Cofins" in pergunta.texto
    assert [o["valor"] for o in pergunta.opcoes] == ["iss", "pis", "cofins"]


def test_tributos_atuais_so_sao_perguntados_depois_do_valor_e_do_documento(pacote):
    a = avaliar(replace(VENDA_BEM, tributos_atuais=None, valor=None), pacote, CLASS_000001)
    assert "tributos_atuais" not in campos(a)
    a = avaliar(Operacao(), pacote, None)
    assert "tributos_atuais" not in campos(a)


def test_tributos_atuais_que_somam_o_valor_inteiro_barram(pacote):
    op = replace(VENDA_BEM, valor=Decimal("100.00"), tributos_atuais=TributosAtuais(icms=Decimal("60"), pis=Decimal("40")))
    a = avaliar(op, pacote, CLASS_000001)
    impedimento = next(i for i in a.impedimentos if i.codigo == "tributos-atuais-invalidos")
    assert "menor que o valor da operação" in impedimento.texto
    assert impedimento.fontes == ["calc-rr"]


def test_tributo_atual_negativo_barra(pacote):
    op = replace(VENDA_BEM, tributos_atuais=TributosAtuais(icms=Decimal("-0.01")))
    assert "tributos-atuais-invalidos" in codigos(avaliar(op, pacote, CLASS_000001))


def test_tributos_atuais_abaixo_do_valor_seguem(pacote):
    op = replace(VENDA_BEM, valor=Decimal("100.00"), tributos_atuais=TributosAtuais(icms=Decimal("99.99")))
    assert avaliar(op, pacote, CLASS_000001).pronta


def test_documento_sem_base_oficial_usa_o_valor_e_avisa_a_hipotese(pacote):
    op = replace(SERVICO_EDUCACAO, categoria_servico=CategoriaServico.TRANSPORTE_CARGA, situacao_local=None,
                 destino=ANAPOLIS, tributos_atuais=None)
    a = avaliar(op, pacote, CLASS_200028)
    assert a.documento == "cte"
    assert "tributos_atuais" not in campos(a)
    assert any("informe-o já sem ICMS, ISS, PIS e Cofins" in h for h in a.hipoteses)
