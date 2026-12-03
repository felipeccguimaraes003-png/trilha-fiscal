"""Adaptador HTTP para a Calculadora de Tributos oficial da Receita Federal, rodando localmente.

Só conversa com a instância local (docker compose). Nenhum dado da operação sai da máquina.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import httpx

ROTA_CALCULO = "/observabilidade/regime-geral"
ROTA_BASE = {"nfse": "/base-calculo/base-calculo-unificada-nfse"}
ROTA_BASE_PADRAO = "/base-calculo/base-calculo-unificada"


class CalculadoraIndisponivel(Exception):
    """O componente oficial não respondeu."""


class ErroCalculadora(Exception):
    """O componente oficial recusou a requisição (4xx/5xx), com os códigos de erro dele."""

    def __init__(self, status: int, detalhe: str, erros: list[dict[str, Any]]):
        super().__init__(detalhe)
        self.status = status
        self.detalhe = detalhe
        self.erros = erros


class CalculadoraOficial:
    def __init__(self, base_url: str, *, timeout: float = 30.0) -> None:
        self.base_url = base_url.rstrip("/")
        self._cliente = httpx.Client(base_url=self.base_url, timeout=timeout)
        self._municipios: dict[str, list[dict[str, Any]]] = {}

    def fechar(self) -> None:
        self._cliente.close()

    def _enviar(self, metodo: str, caminho: str, **kwargs: Any) -> httpx.Response:
        try:
            return self._cliente.request(metodo, caminho, **kwargs)
        except httpx.TransportError as erro:
            raise CalculadoraIndisponivel(
                f"A calculadora oficial não respondeu em {self.base_url} ({erro}). "
                "Ela está no ar? Suba com: docker compose up"
            ) from erro

    def _json(self, metodo: str, caminho: str, **kwargs: Any) -> Any:
        resposta = self._enviar(metodo, caminho, **kwargs)
        if resposta.status_code >= 400:
            corpo = resposta.json()
            raise ErroCalculadora(resposta.status_code, corpo.get("detail", ""), corpo.get("errors", []))
        return resposta.json()

    # --- dados abertos -----------------------------------------------------------------------------

    def versao(self) -> dict[str, Any]:
        return self._json("GET", "/dados-abertos/versao")

    def classificacao(self, cclasstrib: str, data: date) -> dict[str, Any] | None:
        resposta = self._enviar("GET", f"/dados-abertos/classificacoes-tributarias/cbs-ibs/class-trib/{cclasstrib}",
                                params={"data": data.isoformat()})
        return None if resposta.status_code == 404 else resposta.json()

    def classificacoes(self, data: date) -> list[dict[str, Any]]:
        return self._json("GET", "/dados-abertos/classificacoes-tributarias/cbs-ibs", params={"data": data.isoformat()})

    def ufs(self) -> list[dict[str, Any]]:
        return self._json("GET", "/dados-abertos/ufs")

    def municipios(self, uf: str) -> list[dict[str, Any]]:
        if uf not in self._municipios:
            self._municipios[uf] = self._json("GET", "/dados-abertos/ufs/municipios", params={"siglaUf": uf})
        return self._municipios[uf]

    def nome_municipio(self, uf: str, codigo: int) -> str | None:
        return next((m["nome"] for m in self.municipios(uf) if m["codigo"] == codigo), None)

    # --- cálculo e documento ------------------------------------------------------------------------

    def calcular(self, requisicao: dict[str, Any]) -> dict[str, Any]:
        return self._json("POST", ROTA_CALCULO, json=requisicao)

    def base_calculo(self, documento: str, corpo: dict[str, Any]) -> dict[str, Any]:
        """Base do IBS e da CBS calculada pelo componente oficial (tira ICMS, ISS, PIS e Cofins na transição)."""
        return self._json("POST", ROTA_BASE.get(documento, ROTA_BASE_PADRAO), json=corpo)

    def tipos_xml(self) -> list[dict[str, Any]]:
        return self._json("GET", "/xml/generate")

    def validar_xml(self, xml: str, tipo: str, subtipo: str) -> dict[str, Any]:
        resposta = self._enviar("POST", "/xml/validate", params={"tipo": tipo, "subtipo": subtipo},
                                content=xml.encode("utf-8"), headers={"Content-Type": "application/xml"})
        if resposta.status_code == 200:
            return {"valido": True, "erro": None}
        return {"valido": False, "erro": resposta.json().get("detail", resposta.text)}

    def grupo_xml(self, requisicao: dict[str, Any], tipo: str) -> dict[str, Any]:
        """Gera o grupo de tributação do documento pelo componente oficial e valida no esquema oficial."""
        roc = self._json("POST", "/regime-geral", json=requisicao)
        xml = self._enviar("POST", "/xml/generate", params={"tipo": tipo}, json=roc).text
        return {"tipo": tipo, "xml": xml, **self.validar_xml(xml, tipo, "grupo")}
