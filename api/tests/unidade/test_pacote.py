"""Pacote de dados regulatórios: integridade, esquema, vigência e matriz de cobertura."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from trilha_fiscal.nucleo.pacote import (
    PacoteInvalido,
    carregar_pacote,
    selar_pacote,
)
from tests.conftest import DADOS


def _editar(caminho: Path, alterar) -> None:
    doc = json.loads(caminho.read_text(encoding="utf-8"))
    alterar(doc)
    caminho.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")


# --- integridade -------------------------------------------------------------------------------


def test_o_pacote_publicado_no_repositorio_e_valido():
    pacote = carregar_pacote(DADOS)
    assert pacote.versao
    assert len(pacote.sha256) == 64


def test_selar_grava_um_checksum_por_arquivo(dir_dados):
    manifesto = json.loads((dir_dados / "manifesto.json").read_text(encoding="utf-8"))
    assert manifesto["versao"] == "teste"
    assert manifesto["gerado_em"] == "2026-12-02"
    assert set(manifesto["arquivos"]) == {"fontes.json", "documentos.json", "cobertura.json", "regras.json", "escopo.json"}
    assert all(len(a["sha256"]) == 64 for a in manifesto["arquivos"].values())


def test_arquivo_alterado_depois_de_selado_e_recusado(dir_dados):
    _editar(dir_dados / "fontes.json", lambda d: d["fontes"][0].update(titulo="Outro título"))
    with pytest.raises(PacoteInvalido, match="checksum.*fontes.json"):
        carregar_pacote(dir_dados)


def test_sem_manifesto_o_pacote_e_recusado(dir_dados):
    (dir_dados / "manifesto.json").unlink()
    with pytest.raises(PacoteInvalido, match="manifesto"):
        carregar_pacote(dir_dados)


def test_arquivo_listado_no_manifesto_que_sumiu_e_recusado(dir_dados):
    (dir_dados / "escopo.json").unlink()
    with pytest.raises(PacoteInvalido, match="escopo.json"):
        carregar_pacote(dir_dados)


def test_arquivo_fora_do_esquema_e_recusado_mesmo_selado(dir_dados):
    _editar(dir_dados / "cobertura.json", lambda d: d["linhas"][0].update(status="quase-coberto"))
    selar_pacote(dir_dados, versao="teste", gerado_em=date(2026, 12, 2))
    with pytest.raises(PacoteInvalido, match="esquema.*cobertura.json"):
        carregar_pacote(dir_dados)


def test_fonte_citada_que_nao_existe_e_recusada(dir_dados):
    _editar(dir_dados / "cobertura.json", lambda d: d["linhas"][0].update(fontes=["fonte-fantasma"]))
    selar_pacote(dir_dados, versao="teste", gerado_em=date(2026, 12, 2))
    with pytest.raises(PacoteInvalido, match="fonte-fantasma"):
        carregar_pacote(dir_dados)


def test_documento_citado_na_cobertura_que_nao_existe_e_recusado(dir_dados):
    _editar(dir_dados / "cobertura.json", lambda d: d["linhas"][0].update(documento="nfx"))
    selar_pacote(dir_dados, versao="teste", gerado_em=date(2026, 12, 2))
    with pytest.raises(PacoteInvalido, match="nfx"):
        carregar_pacote(dir_dados)


def test_fontes_citadas_nas_regras_tambem_sao_conferidas(dir_dados):
    _editar(dir_dados / "regras.json", lambda d: d["marcos"][0].update(fonte="lei-inexistente"))
    selar_pacote(dir_dados, versao="teste", gerado_em=date(2026, 12, 2))
    with pytest.raises(PacoteInvalido, match="lei-inexistente"):
        carregar_pacote(dir_dados)


def test_o_sha_do_pacote_muda_quando_qualquer_arquivo_muda(dir_dados):
    antes = carregar_pacote(dir_dados).sha256
    _editar(dir_dados / "escopo.json", lambda d: d.update(observacao="nova"))
    selar_pacote(dir_dados, versao="teste", gerado_em=date(2026, 12, 2))
    assert carregar_pacote(dir_dados).sha256 != antes


# --- consultas ---------------------------------------------------------------------------------


def test_fonte_por_id(pacote):
    assert pacote.fonte("lc214")["verificacao"] == "lida"


def test_fonte_desconhecida_levanta_erro_claro(pacote):
    with pytest.raises(KeyError, match="nao-existe"):
        pacote.fonte("nao-existe")


def test_documento_por_id(pacote):
    assert pacote.documento("nfe")["modelo"] == "55"
    with pytest.raises(KeyError, match="nfx"):
        pacote.documento("nfx")


def test_marcos_vigentes_em_2026_e_2027(pacote):
    em_2026 = {m["id"] for m in pacote.marcos_vigentes(date(2026, 12, 2))}
    em_2027 = {m["id"] for m in pacote.marcos_vigentes(date(2027, 3, 10))}
    assert {"cbs-2026", "ibs-2026", "dispensa-2026"} <= em_2026
    assert "ibs-2027-2028" not in em_2026
    assert em_2027 == {"ibs-2027-2028", "cbs-2027-2028"}


def test_marco_vale_no_primeiro_e_no_ultimo_dia(pacote):
    assert "cbs-2026" in {m["id"] for m in pacote.marcos_vigentes(date(2026, 1, 1))}
    assert "cbs-2026" in {m["id"] for m in pacote.marcos_vigentes(date(2026, 12, 31))}
    assert "cbs-2026" not in {m["id"] for m in pacote.marcos_vigentes(date(2027, 1, 1))}


def test_regra_de_local_por_id(pacote):
    assert pacote.regra_local("bem-nao-presencial")["local"] == "destino"
    with pytest.raises(KeyError):
        pacote.regra_local("nao-existe")


# --- matriz de cobertura -----------------------------------------------------------------------


def test_cobertura_geral_quando_nao_ha_linha_local(pacote):
    c = pacote.cobertura("nfe", "calculo", uf="SP", municipio="3550308", data=date(2026, 12, 2))
    assert c.status == "coberto"
    assert c.nivel == "geral"
    assert "calc-rr" in c.fontes


def test_linha_do_municipio_vence_a_linha_geral(pacote):
    goiania = pacote.cobertura("nfse", "regras-locais", uf="GO", municipio="5208707", data=date(2026, 12, 2))
    outro = pacote.cobertura("nfse", "regras-locais", uf="GO", municipio="5201405", data=date(2026, 12, 2))
    assert goiania.nivel == "municipio"
    assert "Goiânia" in goiania.motivo
    assert outro.nivel == "geral"


def test_linha_da_uf_vence_a_geral_e_perde_para_o_municipio(dir_dados):
    def incluir(d):
        d["linhas"].append({"documento": "nfse", "aspecto": "regras-locais", "uf": "GO", "municipio": "*",
                            "status": "parcial", "vigencia_inicio": "2026-01-01", "fontes": [], "motivo": "Linha estadual de teste."})
    _editar(dir_dados / "cobertura.json", incluir)
    selar_pacote(dir_dados, versao="teste", gerado_em=date(2026, 12, 2))
    p = carregar_pacote(dir_dados)
    assert p.cobertura("nfse", "regras-locais", uf="GO", municipio="5201405", data=date(2026, 12, 2)).nivel == "uf"
    assert p.cobertura("nfse", "regras-locais", uf="GO", municipio="5208707", data=date(2026, 12, 2)).nivel == "municipio"
    assert p.cobertura("nfse", "regras-locais", uf="SP", municipio="3550308", data=date(2026, 12, 2)).nivel == "geral"


def test_combinacao_sem_linha_e_pendente_de_fonte_nunca_inventada(pacote):
    c = pacote.cobertura("mdfe", "trilha", uf="GO", municipio="5208707", data=date(2026, 12, 2))
    assert c.status == "pendente-fonte"
    assert c.nivel == "nenhuma"
    assert c.fontes == []


def test_goiania_nfse_regras_locais_vem_da_faq_oficial_lida(pacote):
    """Piloto: a FAQ da prefeitura foi lida. Ela confirma o leiaute ABRASF 2.04 e o SGISS,
    mas não fala do grupo IBS/CBS; por isso a célula é 'parcial', não 'coberto'."""
    c = pacote.cobertura("nfse", "regras-locais", uf="GO", municipio="5208707", data=date(2026, 12, 2))
    assert (c.status, c.nivel) == ("parcial", "municipio")
    assert c.fontes == ["goiania-faq-nfse"]
    fonte = pacote.fonte("goiania-faq-nfse")
    assert fonte["verificacao"] == "lida"
    assert "ABRASF 2.04" in c.motivo and "SGISS" in c.motivo and "IBS" in c.motivo


def test_outro_municipio_de_goias_continua_pendente_de_fonte(pacote):
    c = pacote.cobertura("nfse", "regras-locais", uf="GO", municipio="5201108", data=date(2026, 12, 2))
    assert (c.status, c.nivel) == ("pendente-fonte", "geral")


def test_toda_celula_coberta_ou_parcial_cita_fonte_lida_ou_executada(pacote):
    """Uma fonte só 'localizada' não sustenta conclusão de cobertura local."""
    for linha in json.loads((DADOS / "cobertura.json").read_text(encoding="utf-8"))["linhas"]:
        if linha["aspecto"] == "regras-locais" and linha["status"] in ("coberto", "parcial"):
            verificacoes = {pacote.fonte(f)["verificacao"] for f in linha["fontes"]}
            assert verificacoes & {"lida", "executada"}, linha


def test_linha_fora_da_vigencia_nao_vale(dir_dados):
    def limitar(d):
        for linha in d["linhas"]:
            if linha["documento"] == "nfe" and linha["aspecto"] == "calculo":
                linha["vigencia_fim"] = "2026-06-30"
    _editar(dir_dados / "cobertura.json", limitar)
    selar_pacote(dir_dados, versao="teste", gerado_em=date(2026, 12, 2))
    p = carregar_pacote(dir_dados)
    assert p.cobertura("nfe", "calculo", uf="GO", municipio="5208707", data=date(2026, 6, 30)).status == "coberto"
    assert p.cobertura("nfe", "calculo", uf="GO", municipio="5208707", data=date(2026, 7, 1)).status == "pendente-fonte"
    assert p.cobertura("nfe", "calculo", uf="GO", municipio="5208707", data=date(2025, 12, 31)).status == "pendente-fonte"


def test_matriz_traz_todos_os_documentos_e_aspectos(pacote):
    matriz = pacote.matriz(uf="GO", municipio="5208707", data=date(2026, 12, 2))
    assert [linha["documento"] for linha in matriz] == [d["id"] for d in pacote.documentos]
    nfse = next(linha for linha in matriz if linha["documento"] == "nfse")
    assert set(nfse["aspectos"]) == set(pacote.aspectos)
    assert nfse["aspectos"]["regras-locais"]["nivel"] == "municipio"


def test_matriz_sem_localidade_usa_so_as_linhas_gerais(pacote):
    matriz = pacote.matriz(uf=None, municipio=None, data=date(2026, 12, 2))
    nfse = next(linha for linha in matriz if linha["documento"] == "nfse")
    assert nfse["aspectos"]["regras-locais"]["nivel"] == "geral"


def test_fora_do_mvp_lista_os_limites(pacote):
    ids = {item["id"] for item in pacote.fora_do_mvp}
    assert {"simples-nacional", "imposto-seletivo", "tributos-atuais"} <= ids


def test_resumo_do_pacote_para_o_recibo(pacote):
    resumo = pacote.resumo()
    assert resumo == {"versao": "teste", "gerado_em": "2026-12-02", "sha256": pacote.sha256}
