"""Regrava as fixtures dos testes de interface a partir da API real (docker compose up).

Uso: .venv/Scripts/python tools/gravar_fixtures_web.py [URL_DA_API]
As operações são as mesmas dos exemplos da tela (web/src/exemplos.ts): dados inventados, nenhum de cliente.
Municípios e UFs ficam com recortes pequenos, escritos à mão (municipios-go.json, ufs.json).
"""

from __future__ import annotations

import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "web" / "src" / "teste" / "fixtures"
URL = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080").rstrip("/")

VAZIA = {
    "data": None, "regime": None, "natureza": None, "categoria_servico": None, "situacao_local": None, "presencial": None,
    "destinatario": None, "descricao": None, "ncm": None, "nbs": None, "cst": None, "cclasstrib": None, "valor": None,
    "origem": {"uf": None, "municipio": None}, "destino": {"uf": None, "municipio": None},
    "prestacao": {"uf": None, "municipio": None}, "documento": None, "aliquotas": None, "tributos_atuais": None,
}
GOIANIA = {"uf": "GO", "municipio": 5208707}
ANAPOLIS = {"uf": "GO", "municipio": 5201108}
ZERO = {"icms": "0", "pis": "0", "cofins": "0", "iss": "0"}
ESCOLA = VAZIA | {
    "data": "2026-12-02", "regime": "regular", "natureza": "servico", "categoria_servico": "geral",
    "situacao_local": "servico-pessoa-presencial", "descricao": "Mensalidade escolar", "nbs": "122011200",
    "destinatario": "consumidor-final", "origem": GOIANIA, "prestacao": GOIANIA, "cclasstrib": "200028",
    "valor": "1200.00", "tributos_atuais": ZERO,
}
EM_2027 = VAZIA | {
    "data": "2027-03-10", "regime": "regular", "natureza": "bem", "descricao": "Notebook em 2027", "ncm": "84713012",
    "destinatario": "contribuinte", "presencial": False, "origem": GOIANIA, "destino": ANAPOLIS, "cclasstrib": "000001",
    "valor": "1000.00", "aliquotas": {"cbs": "8.8", "ibs_uf": "0.05", "ibs_mun": "0.05"}, "tributos_atuais": ZERO,
}


def pedir(metodo: str, caminho: str, corpo: dict | None = None, **params: str) -> object:
    url = URL + caminho + ("?" + urllib.parse.urlencode(params) if params else "")
    dados = json.dumps(corpo).encode() if corpo is not None else None
    req = urllib.request.Request(url, data=dados, method=metodo, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resposta:
        return json.load(resposta)


def gravar(nome: str, conteudo: object) -> None:
    caminho = DESTINO / f"{nome}.json"
    caminho.write_text(json.dumps(conteudo, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(f"gravado {caminho.relative_to(RAIZ)}")


def main() -> None:
    gravar("saude", pedir("GET", "/api/saude"))
    gravar("pacote", pedir("GET", "/api/pacote"))
    gravar("cobertura-goiania", pedir("GET", "/api/cobertura", uf="GO", municipio="5208707", data="2026-12-02"))
    gravar("avaliacao-inicio", pedir("POST", "/api/trilha/avaliar", VAZIA))
    gravar("avaliacao-escola", pedir("POST", "/api/trilha/avaliar", ESCOLA))
    gravar("classificacoes-educacao", pedir("GET", "/api/classificacoes", data="2026-12-02", documento="nfse", q="educa"))
    recibo = pedir("POST", "/api/simulacoes", ESCOLA)
    assert recibo["status"] == "calculado", recibo["status"]
    gravar("recibo-escola", recibo)
    recibo = pedir("POST", "/api/simulacoes", EM_2027)
    assert recibo["status"] == "simulado", recibo["status"]
    gravar("recibo-2027", recibo)


if __name__ == "__main__":
    main()
