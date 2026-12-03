"""API da Trilha (FastAPI) com o adaptador real falando com respostas oficiais gravadas."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from tests.conftest import CONTRATOS, contrato
from tests.unidade.test_trilha import SERVICO_EDUCACAO, VENDA_BEM
from trilha_fiscal.adaptadores.oficial import CalculadoraOficial
from trilha_fiscal.nucleo.simulacao import operacao_para_dict
from trilha_fiscal.web.app import criar_app

BASE = "http://oficial.teste/api/calculadora"
AGORA = datetime(2026, 12, 2, 15, 0, tzinfo=timezone.utc)
BEM = operacao_para_dict(VENDA_BEM)
SERVICO = operacao_para_dict(SERVICO_EDUCACAO)


def _gravado(nome: str) -> httpx.Response:
    g = contrato(nome)
    return httpx.Response(g["status"], json=g["resposta"], headers=g["cabecalhos"])


def _calculo_por_item(request: httpx.Request) -> httpx.Response:
    """Devolve, da resposta oficial gravada, só o item com a mesma cClassTrib da requisição."""
    corpo = json.loads(request.content)
    gravada = contrato("calculo-2026-goiania")["resposta"]
    objeto = next(o for o in gravada["objetos"] if o["tribCalc"]["IBSCBS"]["cClassTrib"] == corpo["itens"][0]["cClassTrib"])
    g = objeto["tribCalc"]["IBSCBS"]["gIBSCBS"]
    total = {"IBSCBSTot": {"vBCIBSCBS": g["vBC"], "gCBS": {"vCBS": g["gCBS"]["vCBS"]},
                           "gIBS": {"gIBSUF": {"vIBSUF": g["gIBSUF"]["vIBSUF"]}, "gIBSMun": {"vIBSMun": g["gIBSMun"]["vIBSMun"]}, "vIBS": g["vIBS"]}}}
    return httpx.Response(200, json={"objetos": [{**objeto, "nObj": 1}], "total": {"tribCalc": total}})


def _base_sem_deducao(request: httpx.Request) -> httpx.Response:
    """Os exemplos dos testes de API não têm tributo atual destacado: a base é o próprio valor."""
    corpo = json.loads(request.content)
    return httpx.Response(200, json={"baseRG": corpo.get("vProd", corpo.get("vServ")), "avisos": []})


def _classtrib(request: httpx.Request) -> httpx.Response:
    codigo = request.url.path.rsplit("/", 1)[-1]
    nome = f"classtrib-{codigo}"
    return _gravado(nome) if (CONTRATOS / f"{nome}.json").exists() else _gravado("classtrib-999999")


@pytest.fixture
def oficial():
    with respx.mock(base_url=BASE, assert_all_called=False) as r:
        r.get("/dados-abertos/versao").mock(return_value=_gravado("versao"))
        r.get("/dados-abertos/ufs").mock(return_value=_gravado("ufs"))
        r.get("/dados-abertos/ufs/municipios").mock(return_value=_gravado("municipios-go"))
        r.get("/dados-abertos/classificacoes-tributarias/cbs-ibs").mock(return_value=_gravado("classificacoes-cbs-ibs"))
        r.get(url__regex=r".*/class-trib/\d+.*").mock(side_effect=_classtrib)
        r.post("/observabilidade/regime-geral").mock(side_effect=_calculo_por_item)
        r.post("/base-calculo/base-calculo-unificada").mock(side_effect=_base_sem_deducao)
        r.post("/base-calculo/base-calculo-unificada-nfse").mock(side_effect=_base_sem_deducao)
        r.get("/xml/generate").mock(return_value=_gravado("xml-tipos-geracao"))
        r.post("/regime-geral").mock(return_value=_gravado("regime-geral-2026-goiania"))
        r.post("/xml/generate").mock(return_value=httpx.Response(200, text=(CONTRATOS / "xml-grupo-nfe-2026.xml").read_text(encoding="utf-8")))
        r.post("/xml/validate", name="validar").mock(return_value=httpx.Response(200, json=True))
        yield r


@pytest.fixture
def cliente(pacote, oficial):
    calc = CalculadoraOficial(BASE)
    with TestClient(criar_app(pacote, calc, relogio=lambda: AGORA)) as c:
        yield c
    calc.fechar()


# --- informação ---------------------------------------------------------------------------------------


def test_saude_mostra_as_versoes(cliente, pacote):
    r = cliente.get("/api/saude").json()
    assert r["calculadora_no_ar"] is True
    assert r["calculadora"]["versaoApp"] == "1.7.3"
    assert r["pacote"] == pacote.resumo()


def test_saude_com_componente_fora_do_ar(cliente, oficial):
    oficial.get("/dados-abertos/versao").mock(side_effect=httpx.ConnectError("recusada"))
    r = cliente.get("/api/saude")
    assert r.status_code == 200
    assert r.json()["calculadora_no_ar"] is False
    assert "docker compose" in r.json()["mensagem"]


def test_pacote_traz_fontes_e_limites(cliente):
    r = cliente.get("/api/pacote").json()
    assert {f["id"] for f in r["fontes"]} >= {"lc214", "calc-rr"}
    assert r["fora_do_mvp"]
    assert set(r["legenda_status"]) == {"coberto", "parcial", "pendente-fonte", "fora-escopo"}


def test_cobertura_da_localidade(cliente):
    r = cliente.get("/api/cobertura", params={"uf": "GO", "municipio": "5208707", "data": "2026-12-02"}).json()
    nfse = next(l for l in r["matriz"] if l["documento"] == "nfse")
    assert nfse["aspectos"]["regras-locais"]["nivel"] == "municipio"
    assert r["data"] == "2026-12-02"


def test_cobertura_sem_data_usa_o_dia_de_hoje(cliente):
    assert cliente.get("/api/cobertura").json()["data"] == "2026-12-02"


def test_documentos(cliente):
    assert [d["id"] for d in cliente.get("/api/documentos").json()][:2] == ["nfe", "nfce"]


def test_localidades(cliente):
    assert any(u["sigla"] == "GO" for u in cliente.get("/api/localidades/ufs").json())
    municipios = cliente.get("/api/localidades/municipios", params={"uf": "GO"}).json()
    assert {"codigo": 5208707, "nome": "Goiânia"} in municipios


def test_classificacoes_filtradas_pelo_documento_e_pela_busca(cliente):
    todas = cliente.get("/api/classificacoes", params={"data": "2026-12-02"}).json()
    nfse = cliente.get("/api/classificacoes", params={"data": "2026-12-02", "documento": "nfse"}).json()
    educacao = cliente.get("/api/classificacoes", params={"data": "2026-12-02", "documento": "nfse", "q": "educação"}).json()
    assert len(todas) == 170
    assert 0 < len(nfse) < len(todas)
    assert all("NFS-e" in c["documentos"] for c in nfse)
    assert "200028" in {c["codigo"] for c in educacao}
    assert set(educacao[0]) == {"codigo", "cst", "descricao", "tratamento", "nomenclatura", "reducao", "documentos"}


def test_classificacoes_sem_data_usam_hoje(cliente, oficial):
    cliente.get("/api/classificacoes")
    assert oficial.routes[3].calls.last.request.url.params["data"] == "2026-12-02"


# --- trilha e simulação --------------------------------------------------------------------------------


def test_avaliar_operacao_parcial_devolve_perguntas(cliente):
    r = cliente.post("/api/trilha/avaliar", json={**BEM, "ncm": None}).json()
    assert r["pronta"] is False
    assert [p["campo"] for p in r["perguntas"]] == ["ncm"]


def test_avaliar_usa_a_classificacao_oficial(cliente):
    r = cliente.post("/api/trilha/avaliar", json={**SERVICO, "documento": "nfe"}).json()
    assert "classificacao-documento" in {i["codigo"] for i in r["impedimentos"]}


def test_simular_operacao_completa(cliente):
    r = cliente.post("/api/simulacoes", json=BEM)
    assert r.status_code == 200
    recibo = r.json()
    assert recibo["status"] == "calculado"
    assert recibo["resultado"]["tributos"]["CBS"]["valor"] == "9.00"
    assert recibo["conferencia"]["ok"] is True
    assert recibo["explicacao"]["negocio"]["manchete"] == "R$ 10,00 de IBS e CBS sobre R$ 1.000,00"
    assert any("Anápolis/GO" in f for f in recibo["explicacao"]["negocio"]["frases"])


def test_entrada_com_valor_fora_do_dominio_e_recusada(cliente):
    assert cliente.post("/api/simulacoes", json={**BEM, "natureza": "imovel"}).status_code == 422


def test_componente_recusou_a_requisicao(cliente, oficial):
    oficial.post("/observabilidade/regime-geral").mock(return_value=_gravado("calculo-requisicao-invalida"))
    r = cliente.post("/api/simulacoes", json=BEM)
    assert r.status_code == 502
    assert "VAL-001" in {e["code"] for e in r.json()["erros"]}


def test_componente_fora_do_ar_na_simulacao(cliente, oficial):
    oficial.post("/observabilidade/regime-geral").mock(side_effect=httpx.ConnectError("recusada"))
    r = cliente.post("/api/simulacoes", json=BEM)
    assert r.status_code == 503
    assert "docker compose" in r.json()["detail"]


def test_comparar_dois_cenarios(cliente):
    r = cliente.post("/api/simulacoes/comparar", json={"a": BEM, "b": SERVICO}).json()
    assert r["a"]["status"] == r["b"]["status"] == "calculado"
    assert r["diferencas"]["total"] == {"a": "10.00", "b": "4.80", "diferenca": "-5.20"}


def test_reproduzir_recibo_com_as_mesmas_versoes(cliente):
    recibo = cliente.post("/api/simulacoes", json=BEM).json()
    r = cliente.post("/api/simulacoes/reproduzir", json={"recibo": recibo}).json()
    assert r["mesmas_versoes"] is True
    assert r["mesmo_resultado"] is True
    assert r["hash_original"] == r["hash_novo"] == recibo["hash"]


def test_reproduzir_recibo_de_outra_versao_avisa_qual_imagem_usar(cliente):
    recibo = cliente.post("/api/simulacoes", json=BEM).json()
    recibo["versoes"]["calculadora"] = {"versaoApp": "1.6.1", "versaoDb": "V0060", "imagem": "trilha-fiscal/calculadora-oficial:1.6.1"}
    r = cliente.post("/api/simulacoes/reproduzir", json={"recibo": recibo}).json()
    assert r["mesmas_versoes"] is False
    assert r["mesmo_resultado"] is True
    assert "trilha-fiscal/calculadora-oficial:1.6.1" in r["aviso"]


def test_reproduzir_recibo_incompleto(cliente):
    recibo = cliente.post("/api/simulacoes", json={**BEM, "ncm": None}).json()
    r = cliente.post("/api/simulacoes/reproduzir", json={"recibo": recibo}).json()
    assert r["mesmo_resultado"] is True
    assert r["mesmas_versoes"] is True


# --- documento -----------------------------------------------------------------------------------------


def test_grupo_xml_da_simulacao(cliente):
    recibo = cliente.post("/api/simulacoes", json=BEM).json()
    r = cliente.post("/api/documento/grupo-xml", json={"requisicao_oficial": recibo["requisicao_oficial"], "tipo": "nfe"}).json()
    assert r["valido"] is True
    assert "<IBSCBS>" in r["xml"]
    assert r["versao_nt"] == "v1.36"


def test_grupo_xml_de_documento_que_o_componente_nao_gera(cliente):
    r = cliente.post("/api/documento/grupo-xml", json={"requisicao_oficial": {}, "tipo": "nfse"})
    assert r.status_code == 400
    assert "não gera" in r.json()["detail"]


def test_validar_xml_no_componente_local(cliente):
    xml = (CONTRATOS / "xml-grupo-nfe-2026.xml").read_text(encoding="utf-8")
    r = cliente.post("/api/documento/validar-xml", params={"tipo": "nfe", "subtipo": "grupo"}, content=xml.encode("utf-8"),
                     headers={"Content-Type": "application/xml"}).json()
    assert r == {"valido": True, "erro": None}


# --- interface publicada ------------------------------------------------------------------------------


def test_serve_a_interface_quando_ela_foi_construida(pacote, oficial, tmp_path: Path):
    (tmp_path / "index.html").write_text("<!doctype html><title>Trilha</title>", encoding="utf-8")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
    calc = CalculadoraOficial(BASE)
    with TestClient(criar_app(pacote, calc, relogio=lambda: AGORA, interface=tmp_path)) as c:
        assert "Trilha" in c.get("/").text
        assert c.get("/assets/app.js").status_code == 200
        assert "Trilha" in c.get("/simular").text  # rotas do front caem no index
        assert c.get("/api/nao-existe").status_code == 404
    calc.fechar()


def test_index_nao_fica_em_cache_e_os_assets_com_hash_ficam(pacote, oficial, tmp_path: Path):
    # Achado: depois de atualizar a Trilha, o navegador seguia com o index.html antigo (sem Cache-Control) e,
    # por ele, com o CSS antigo. O index precisa ser revalidado; os assets têm hash no nome e podem ficar.
    (tmp_path / "index.html").write_text("<!doctype html><title>Trilha</title>", encoding="utf-8")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "index-abc123.css").write_text("body{}", encoding="utf-8")
    (tmp_path / "favicon.svg").write_text("<svg/>", encoding="utf-8")
    calc = CalculadoraOficial(BASE)
    with TestClient(criar_app(pacote, calc, relogio=lambda: AGORA, interface=tmp_path)) as c:
        assert c.get("/").headers["cache-control"] == "no-cache"
        assert c.get("/simular").headers["cache-control"] == "no-cache"
        assert c.get("/assets/index-abc123.css").headers["cache-control"] == "public, max-age=31536000, immutable"
        assert c.get("/favicon.svg").headers["cache-control"] == "no-cache"
    calc.fechar()


def test_tributo_atual_negativo_e_recusado_na_entrada(cliente):
    r = cliente.post("/api/simulacoes", json={**BEM, "tributos_atuais": {"icms": "-1"}})
    assert r.status_code == 422


def test_simulacao_com_icms_manda_o_icms_para_a_base_oficial(cliente, oficial):
    r = cliente.post("/api/simulacoes", json={**BEM, "tributos_atuais": {"icms": "180"}}).json()
    assert r["requisicao_base"]["corpo"]["vICMS"] == 180.0
    assert r["resposta_base"]["baseRG"] == 1000.0  # a rota falsa não deduz: confere só que a base veio do componente


# --- robustez da API (achados da revisão de QA de 03/12/2026) ----------------------------------------


def test_xml_que_nao_esta_em_utf8_volta_400_e_nao_500(cliente, oficial):
    r = cliente.post("/api/documento/validar-xml?tipo=nfe", content="<a>ção</a>".encode("latin-1"),
                     headers={"Content-Type": "application/xml"})
    assert r.status_code == 400
    assert "UTF-8" in r.json()["detail"]
    assert not oficial["validar"].called


def test_xml_com_doctype_e_recusado_antes_de_ir_ao_componente(cliente, oficial):
    xxe = '<?xml version="1.0"?><!DOCTYPE a [<!ENTITY x SYSTEM "file:///etc/passwd">]><a>&x;</a>'
    r = cliente.post("/api/documento/validar-xml?tipo=nfe", content=xxe, headers={"Content-Type": "application/xml"})
    assert r.status_code == 400
    assert "DOCTYPE" in r.json()["detail"]
    assert not oficial["validar"].called


def test_xml_acima_de_1_mib_volta_413(cliente, oficial):
    r = cliente.post("/api/documento/validar-xml?tipo=nfe", content=b"<a>" + b"x" * (1024 * 1024) + b"</a>",
                     headers={"Content-Type": "application/xml"})
    assert r.status_code == 413
    assert not oficial["validar"].called


@pytest.mark.parametrize("recibo", [{}, {"entrada": {"data": "ontem"}, "versoes": {}, "hash": "x"}, {"entrada": "texto"}])
def test_reproduzir_recibo_malformado_volta_400_e_nao_500(cliente, recibo):
    r = cliente.post("/api/simulacoes/reproduzir", json={"recibo": recibo})
    assert r.status_code == 400
    assert "recibo" in r.json()["detail"].lower()


@pytest.mark.parametrize("valor", ["1e999999", "10000000000000.00", "1000.005", "-0"])
def test_valor_fora_do_formato_da_nota_e_recusado(cliente, valor):
    """vProd na NF-e tem até 13 dígitos inteiros e 2 decimais. Sem limite, 1e999999 virava infinito no JSON."""
    r = cliente.post("/api/simulacoes", json={**BEM, "valor": valor})
    assert r.status_code == 422 if valor != "-0" else r.status_code == 200


def test_tributo_atual_com_tres_casas_e_recusado(cliente):
    assert cliente.post("/api/simulacoes", json={**BEM, "tributos_atuais": {"icms": "1.005"}}).status_code == 422


# --- achados do Schemathesis (fuzz pelo OpenAPI da própria API, 03/12/2026) --------------------------


@pytest.mark.parametrize("documento", ["null", "0", "", "nfe2"])
def test_classificacoes_com_documento_desconhecido_volta_400(cliente, documento):
    r = cliente.get("/api/classificacoes", params={"documento": documento})
    assert r.status_code == 400
    assert "nfe" in r.json()["detail"]


@pytest.mark.parametrize("campo,valor", [
    ("cclasstrib", "a" * 65000), ("cclasstrib", "../versao"), ("cclasstrib", "00000"), ("cclasstrib", "000001?x=1"),
    ("cst", "0000"), ("ncm", "1" * 100), ("nbs", "1" * 100), ("situacao_local", "x" * 100), ("documento", "x" * 100),
])
def test_campos_de_codigo_com_formato_errado_voltam_422_sem_chamar_o_componente(cliente, oficial, campo, valor):
    """Antes, a cClassTrib entrava sem validação no caminho da URL do componente: 65 mil caracteres davam
    'URL too long' (500), e '../versao' mudava o endpoint chamado."""
    antes = len(oficial.calls)
    for rota in ("/api/trilha/avaliar", "/api/simulacoes"):
        assert cliente.post(rota, json={**BEM, campo: valor}).status_code == 422
    assert len(oficial.calls) == antes


def test_ncm_curta_continua_virando_pergunta_e_nao_erro(cliente):
    r = cliente.post("/api/trilha/avaliar", json={**BEM, "ncm": "123"}).json()
    assert "ncm" in [p["campo"] for p in r["perguntas"]]


def test_openapi_documenta_o_400_das_rotas_que_recusam_pedido(cliente):
    caminhos = cliente.get("/openapi.json").json()["paths"]
    for caminho, metodo in [("/api/classificacoes", "get"), ("/api/simulacoes/reproduzir", "post"),
                            ("/api/documento/grupo-xml", "post"), ("/api/documento/validar-xml", "post"),
                            ("/api/simulacoes", "post"), ("/api/trilha/avaliar", "post"), ("/api/simulacoes/comparar", "post")]:
        assert "400" in caminhos[caminho][metodo]["responses"], caminho
    assert "413" in caminhos["/api/documento/validar-xml"]["post"]["responses"]
