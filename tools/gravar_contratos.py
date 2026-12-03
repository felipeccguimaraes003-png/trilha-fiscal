"""Grava respostas reais da calculadora oficial para os testes de contrato.

Uso (com a calculadora oficial no ar, por exemplo via `docker compose up calculadora-oficial`):

    python tools/gravar_contratos.py http://localhost:8089/api/calculadora

Cada arquivo em api/tests/contratos/ guarda a requisição, o status, a resposta e a versão
da calculadora que respondeu. Os testes de contrato rodam sem rede contra esses arquivos;
os testes marcados com `oficial` comparam de novo com a calculadora de verdade.
Nada aqui usa dado real de cliente: as operações são exemplos montados para o teste.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx

DESTINO = Path(__file__).resolve().parents[1] / "api" / "tests" / "contratos"

GOIANIA = 5208707

ITEM_BEM_2026 = {
    "numero": 1, "ncm": "84713012", "cst": "000", "cClassTrib": "000001",
    "baseCalculo": 1000.00, "quantidade": 1, "unidade": "UN",
}
ITEM_SERVICO_EDUCACAO = {
    "numero": 2, "nbs": "122011200", "cst": "200", "cClassTrib": "200028", "baseCalculo": 1200.00,
}

CASOS: list[tuple[str, str, str, object]] = [
    ("versao", "GET", "/dados-abertos/versao", None),
    ("ufs", "GET", "/dados-abertos/ufs", None),
    ("municipios-go", "GET", "/dados-abertos/ufs/municipios?siglaUf=GO", None),
    ("situacoes-cbs-ibs", "GET", "/dados-abertos/situacoes-tributarias/cbs-ibs?data=2026-12-02", None),
    ("classificacoes-cbs-ibs", "GET", "/dados-abertos/classificacoes-tributarias/cbs-ibs?data=2026-12-02", None),
    ("classtrib-000001", "GET", "/dados-abertos/classificacoes-tributarias/cbs-ibs/class-trib/000001?data=2026-12-02", None),
    ("classtrib-200028", "GET", "/dados-abertos/classificacoes-tributarias/cbs-ibs/class-trib/200028?data=2026-12-02", None),
    ("classtrib-999999", "GET", "/dados-abertos/classificacoes-tributarias/cbs-ibs/class-trib/999999?data=2026-12-02", None),
    ("calculo-requisicao-invalida", "POST", "/observabilidade/regime-geral", {"id": "contrato-invalido"}),
    ("dfe-grupos", "GET", "/dados-abertos/dfe/grupos", None),
    ("xml-tipos-geracao", "GET", "/xml/generate", None),
    ("xml-tipos-validacao", "GET", "/xml/validate", None),
    ("aliquota-uniao-2026", "GET", "/dados-abertos/aliquota-uniao?data=2026-12-02", None),
    ("aliquota-uf-go-2026", "GET", "/dados-abertos/aliquota-uf?codigoUf=52&data=2026-12-02", None),
    ("aliquota-municipio-goiania-2026", "GET", f"/dados-abertos/aliquota-municipio?codigoMunicipio={GOIANIA}&data=2026-12-02", None),
    ("aliquota-uniao-2027", "GET", "/dados-abertos/aliquota-uniao?data=2027-03-10", None),
    (
        "calculo-2026-goiania",
        "POST",
        "/observabilidade/regime-geral",
        {
            "id": "contrato-2026-goiania", "versao": "1.0.0",
            "dhFatoGerador": "2026-12-02T10:00:00-03:00", "municipio": GOIANIA, "uf": "GO",
            "itens": [ITEM_BEM_2026, ITEM_SERVICO_EDUCACAO],
        },
    ),
    (
        "calculo-2026-item-inconsistente",
        "POST",
        "/observabilidade/regime-geral",
        {
            "id": "contrato-2026-erro", "versao": "1.0.0",
            "dhFatoGerador": "2026-12-02T10:00:00-03:00", "municipio": GOIANIA, "uf": "GO",
            "itens": [{**ITEM_BEM_2026, "ncm": "02013000", "cst": "200", "cClassTrib": "200035"}],
        },
    ),
    (
        "calculo-2026-com-aliquota-informada",
        "POST",
        "/observabilidade/regime-geral",
        {
            "id": "contrato-2026-aliq", "versao": "1.0.0",
            "dhFatoGerador": "2026-12-02T10:00:00-03:00", "municipio": GOIANIA, "uf": "GO",
            "itens": [{**ITEM_BEM_2026, "aliquotasNominais": {"cbs": 0.9, "ibsEstadual": 0.1, "ibsMunicipal": 0}}],
        },
    ),
    (
        "calculo-2027-sem-aliquota",
        "POST",
        "/observabilidade/regime-geral",
        {
            "id": "contrato-2027-sem", "versao": "1.0.0",
            "dhFatoGerador": "2027-03-10T10:00:00-03:00", "municipio": GOIANIA, "uf": "GO",
            "itens": [ITEM_BEM_2026],
        },
    ),
    (
        "calculo-2027-aliquota-informada",
        "POST",
        "/observabilidade/regime-geral",
        {
            "id": "contrato-2027-sim", "versao": "1.0.0",
            "dhFatoGerador": "2027-03-10T10:00:00-03:00", "municipio": GOIANIA, "uf": "GO",
            "itens": [{**ITEM_BEM_2026, "aliquotasNominais": {"cbs": 8.8, "ibsEstadual": 0.05, "ibsMunicipal": 0.05}}],
        },
    ),
    (
        "regime-geral-2026-goiania",
        "POST",
        "/regime-geral",
        {
            "id": "contrato-rg-2026", "versao": "1.0.0",
            "dhFatoGerador": "2026-12-02T10:00:00-03:00", "municipio": GOIANIA, "uf": "GO",
            "itens": [ITEM_BEM_2026],
        },
    ),
    # Base de cálculo pelo componente oficial: ICMS, ISS, PIS e Cofins saem da base na transição.
    # "nota-publica" usa os números de uma NF-e de homologação divulgada como exemplo (emitente e
    # destinatário fictícios): R$ 22,90 de produto e R$ 4,12 de ICMS. Nenhum dado real de cliente.
    ("base-nfe-2026-nota-publica", "POST", "/base-calculo/base-calculo-unificada",
     {"anoFatoGerador": 2026, "tipoDocumento": 55, "natureza": "BEM", "vProd": 22.90, "vICMS": 4.12}),
    ("base-nfe-2026-sem-tributos", "POST", "/base-calculo/base-calculo-unificada",
     {"anoFatoGerador": 2026, "tipoDocumento": 55, "natureza": "BEM", "vProd": 1000.00, "vICMS": 0, "vPIS": 0, "vCOFINS": 0}),
    ("base-nfce-2027-pis-ignorado", "POST", "/base-calculo/base-calculo-unificada",
     {"anoFatoGerador": 2027, "tipoDocumento": 65, "natureza": "BEM", "vProd": 100.00, "vICMS": 10, "vPIS": 1.65, "vCOFINS": 7.6}),
    ("base-nfse-2026", "POST", "/base-calculo/base-calculo-unificada-nfse",
     {"anoFatoGerador": 2026, "opSimpNac": "1", "situacao": "comum", "vServ": 1200.00, "vISSQN": 60, "vPIS": 7.8, "vCOFINS": 36}),
    ("base-tipo-documento-invalido", "POST", "/base-calculo/base-calculo-unificada",
     {"anoFatoGerador": 2026, "tipoDocumento": 57, "natureza": "SERVICO", "vProd": 100.00}),
    (
        "calculo-2026-nota-publica",
        "POST",
        "/observabilidade/regime-geral",
        {
            "id": "contrato-nota-publica", "versao": "1.0.0",
            "dhFatoGerador": "2026-11-06T12:00:00-03:00", "municipio": 3550308, "uf": "SP",
            "itens": [{"numero": 1, "ncm": "60033000", "cst": "000", "cClassTrib": "000001",
                       "baseCalculo": 18.78, "quantidade": 1, "unidade": "UN"}],
        },
    ),
]


def gravar(base: str, apenas: set[str] | None = None) -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    with httpx.Client(base_url=base, timeout=30) as cliente:
        versao = cliente.get("/dados-abertos/versao").json()
        for nome, metodo, caminho, corpo in CASOS:
            if apenas and nome not in apenas:
                continue
            resposta = cliente.request(metodo, caminho, json=corpo)
            try:
                conteudo: object = resposta.json()
            except ValueError:
                conteudo = resposta.text
            registro = {
                "gravado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "calculadora": {"versaoApp": versao["versaoApp"], "versaoDb": versao["versaoDb"]},
                "requisicao": {"metodo": metodo, "caminho": caminho, "corpo": corpo},
                "status": resposta.status_code,
                "cabecalhos": {k: v for k, v in resposta.headers.items() if k.lower().startswith("x-warning")},
                "resposta": conteudo,
            }
            (DESTINO / f"{nome}.json").write_text(
                json.dumps(registro, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            print(f"{resposta.status_code} {nome}")

        if apenas:
            return
        # XML: gera o grupo a partir do regime geral e valida no XSD oficial.
        rg = json.loads((DESTINO / "regime-geral-2026-goiania.json").read_text(encoding="utf-8"))["resposta"]
        xml = cliente.post("/xml/generate", params={"tipo": "nfe"}, json=rg)
        validacao = cliente.post(
            "/xml/validate", params={"tipo": "nfe", "subtipo": "grupo"},
            content=xml.text.encode("utf-8"), headers={"Content-Type": "application/xml"},
        )
        (DESTINO / "xml-grupo-nfe-2026.xml").write_text(xml.text, encoding="utf-8")
        (DESTINO / "xml-grupo-nfe-2026.validacao.json").write_text(
            json.dumps({"status": validacao.status_code, "resposta": validacao.text}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"{xml.status_code} xml-grupo-nfe-2026 / validação {validacao.status_code} {validacao.text[:80]}")


if __name__ == "__main__":
    # python tools/gravar_contratos.py URL [nome ...]  grava só os contratos nomeados
    gravar(sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8089/api/calculadora", set(sys.argv[2:]) or None)
