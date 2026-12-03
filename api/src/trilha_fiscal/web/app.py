"""API HTTP da Trilha Fiscal. Também serve a interface construída (React), se ela existir.

Privacidade: a API não guarda operações, recibos nem XML. Ela não registra o corpo das
requisições, e o XML só vai para o componente oficial local para validar.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal

from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from trilha_fiscal import __version__
from trilha_fiscal.adaptadores.oficial import CalculadoraIndisponivel, CalculadoraOficial, ErroCalculadora
from trilha_fiscal.nucleo.pacote import Pacote
from trilha_fiscal.nucleo.simulacao import comparar, operacao_de_dict, simular
from trilha_fiscal.nucleo.trilha import avaliar


class LocalEntrada(BaseModel):
    uf: str | None = Field(None, pattern=r"^[A-Z]{2}$")
    municipio: int | None = None


class AliquotasEntrada(BaseModel):
    cbs: Decimal
    ibs_uf: Decimal
    ibs_mun: Decimal


class TributosAtuaisEntrada(BaseModel):
    """ICMS, PIS, Cofins e ISS destacados, em R$. O que não vier conta como zero."""

    icms: Decimal = Field(Decimal(0), ge=0)
    pis: Decimal = Field(Decimal(0), ge=0)
    cofins: Decimal = Field(Decimal(0), ge=0)
    iss: Decimal = Field(Decimal(0), ge=0)


class OperacaoEntrada(BaseModel):
    """A operação descrita na trilha. Tudo é opcional: o que faltar vira pergunta."""

    model_config = ConfigDict(extra="forbid")

    data: date | None = None
    regime: Literal["regular", "simples-nacional"] | None = None
    natureza: Literal["bem", "servico"] | None = None
    categoria_servico: Literal["geral", "transporte-carga", "transporte-passageiros", "comunicacao", "energia-eletrica"] | None = None
    situacao_local: str | None = None
    presencial: bool | None = None
    destinatario: Literal["contribuinte", "consumidor-final"] | None = None
    descricao: str | None = Field(None, max_length=200)
    ncm: str | None = None
    nbs: str | None = None
    cst: str | None = None
    cclasstrib: str | None = None
    valor: Decimal | None = None
    origem: LocalEntrada = LocalEntrada()
    destino: LocalEntrada = LocalEntrada()
    prestacao: LocalEntrada = LocalEntrada()
    documento: str | None = None
    aliquotas: AliquotasEntrada | None = None
    tributos_atuais: TributosAtuaisEntrada | None = None

    def para_operacao(self):
        return operacao_de_dict(self.model_dump(mode="json"))


class Comparacao(BaseModel):
    a: OperacaoEntrada
    b: OperacaoEntrada


class PedidoGrupoXml(BaseModel):
    requisicao_oficial: dict[str, Any]
    tipo: str


def criar_app(pacote: Pacote, calc: CalculadoraOficial, *, relogio: Callable[[], datetime],
              interface: Path | None = None) -> FastAPI:
    app = FastAPI(title="Trilha Fiscal", version=__version__,
                  description="Da operação à nota: simulação explicada de IBS e CBS sobre o componente oficial da Receita Federal.")

    @app.exception_handler(CalculadoraIndisponivel)
    async def _indisponivel(_: Request, erro: CalculadoraIndisponivel):
        return JSONResponse(status_code=503, content={"detail": str(erro)})

    @app.exception_handler(ErroCalculadora)
    async def _recusada(_: Request, erro: ErroCalculadora):
        return JSONResponse(status_code=502, content={"detail": f"O componente oficial recusou a requisição: {erro.detalhe}", "erros": erro.erros})

    def hoje() -> date:
        return relogio().date()

    # --- informação ----------------------------------------------------------------------------------

    @app.get("/api/saude")
    def saude() -> dict[str, Any]:
        resposta: dict[str, Any] = {"trilha": __version__, "pacote": pacote.resumo()}
        try:
            return resposta | {"calculadora_no_ar": True, "calculadora": calc.versao()}
        except CalculadoraIndisponivel as erro:
            return resposta | {"calculadora_no_ar": False, "mensagem": str(erro)}

    @app.get("/api/pacote")
    def dados_do_pacote() -> dict[str, Any]:
        return {**pacote.resumo(), "fontes": pacote.fontes, "fora_do_mvp": pacote.fora_do_mvp,
                "legenda_status": pacote.legenda_status, "aspectos": pacote.aspectos, "marcos": pacote.regras["marcos"]}

    @app.get("/api/cobertura")
    def cobertura(uf: str | None = None, municipio: str | None = None, data: date | None = None) -> dict[str, Any]:
        dia = data or hoje()
        return {"data": dia.isoformat(), "uf": uf, "municipio": municipio,
                "matriz": pacote.matriz(uf=uf, municipio=municipio, data=dia)}

    @app.get("/api/documentos")
    def documentos() -> list[dict[str, Any]]:
        return pacote.documentos

    @app.get("/api/localidades/ufs")
    def ufs() -> list[dict[str, Any]]:
        return calc.ufs()

    @app.get("/api/localidades/municipios")
    def municipios(uf: str) -> list[dict[str, Any]]:
        return calc.municipios(uf)

    @app.get("/api/classificacoes")
    def classificacoes(data: date | None = None, documento: str | None = None, q: str | None = None) -> list[dict[str, Any]]:
        sigla = pacote.documento(documento)["sigla_classificacao"] if documento else None
        termo = (q or "").casefold()
        saida = []
        for c in calc.classificacoes(data or hoje()):
            docs = [t["sigla"] for t in c["tiposDfeClassificacao"]]
            if sigla and sigla not in docs:
                continue
            if termo and termo not in f"{c['codigo']} {c['descricao']}".casefold():
                continue
            saida.append({"codigo": c["codigo"], "cst": c["codigo"][:3], "descricao": c["descricao"],
                          "tratamento": c["descricaoTratamentoTributario"], "nomenclatura": c["nomenclatura"],
                          "reducao": c["percentualReducaoCbs"], "documentos": docs})
        return saida

    # --- trilha e simulação --------------------------------------------------------------------------

    @app.post("/api/trilha/avaliar")
    def avaliar_operacao(entrada: OperacaoEntrada) -> dict[str, Any]:
        from dataclasses import asdict

        op = entrada.para_operacao()
        classificacao = calc.classificacao(op.cclasstrib, op.data) if op.cclasstrib and op.data else None
        av = avaliar(op, pacote, classificacao)
        return asdict(av) | {"pronta": av.pronta}

    @app.post("/api/simulacoes")
    def nova_simulacao(entrada: OperacaoEntrada) -> dict[str, Any]:
        return simular(entrada.para_operacao(), pacote, calc, agora=relogio())

    @app.post("/api/simulacoes/comparar")
    def comparar_cenarios(pedido: Comparacao) -> dict[str, Any]:
        a = simular(pedido.a.para_operacao(), pacote, calc, agora=relogio())
        b = simular(pedido.b.para_operacao(), pacote, calc, agora=relogio())
        return {"a": a, "b": b, "diferencas": comparar(a, b)}

    @app.post("/api/simulacoes/reproduzir")
    def reproduzir(recibo: dict[str, Any] = Body(..., embed=True)) -> dict[str, Any]:
        novo = simular(operacao_de_dict(recibo["entrada"]), pacote, calc, agora=relogio())
        mesmas_versoes = novo["versoes"] == recibo["versoes"]
        mesmo_resultado = novo["resultado"] == recibo["resultado"]
        aviso = None
        if not mesmas_versoes and recibo["versoes"]["calculadora"]:
            aviso = (f"O recibo foi feito com {recibo['versoes']['calculadora']['imagem']} e o pacote {recibo['versoes']['pacote']['versao']}. "
                     "Para reproduzir exatamente, suba essa imagem e esse pacote.")
        return {"mesmas_versoes": mesmas_versoes, "mesmo_resultado": mesmo_resultado, "aviso": aviso,
                "hash_original": recibo["hash"], "hash_novo": novo["hash"], "recibo_novo": novo}

    # --- documento ----------------------------------------------------------------------------------

    @app.post("/api/documento/grupo-xml")
    def grupo_xml(pedido: PedidoGrupoXml) -> dict[str, Any]:
        tipos = {t["mnemonico"]: t for t in calc.tipos_xml()}
        if pedido.tipo not in tipos:
            raise HTTPException(400, f"O componente oficial não gera o grupo do tipo '{pedido.tipo}'. Gera: {', '.join(tipos)}.")
        return calc.grupo_xml(pedido.requisicao_oficial, pedido.tipo) | {"versao_nt": tipos[pedido.tipo]["versaoNotaTecnica"]}

    @app.post("/api/documento/validar-xml")
    async def validar_xml(request: Request, tipo: str, subtipo: Literal["grupo", "nota"] = "grupo") -> dict[str, Any]:
        return calc.validar_xml((await request.body()).decode("utf-8"), tipo, subtipo)

    # --- interface -----------------------------------------------------------------------------------

    if interface is not None:
        raiz = interface.resolve()

        @app.get("/{caminho:path}", include_in_schema=False)
        def front(caminho: str):
            if caminho.startswith("api/"):
                raise HTTPException(404)
            arquivo = (raiz / caminho).resolve()
            if caminho and arquivo.is_file() and raiz in arquivo.parents:
                return FileResponse(arquivo)
            return FileResponse(raiz / "index.html")

    return app
