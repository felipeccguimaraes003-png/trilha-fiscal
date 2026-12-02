"""Pacote de dados regulatórios: fontes, documentos, cobertura, regras e limites.

Nada de alíquota, código ou prazo fica fixo no código ou na interface: tudo vem daqui ou do
componente oficial. O pacote é selado com um checksum por arquivo e validado por esquema JSON,
e a sua versão e o seu hash vão no recibo de cada simulação, para que ela possa ser reproduzida.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

ARQUIVOS = ("fontes.json", "documentos.json", "cobertura.json", "regras.json", "escopo.json")
STATUS_SEM_FONTE = "pendente-fonte"


class PacoteInvalido(Exception):
    """O pacote de dados não pode ser usado: checksum, esquema ou referência quebrada."""


@dataclass(frozen=True)
class Cobertura:
    status: str
    motivo: str
    fontes: list[str]
    nivel: str  # municipio | uf | geral | nenhuma

    def como_dict(self) -> dict[str, Any]:
        return {"status": self.status, "motivo": self.motivo, "fontes": self.fontes, "nivel": self.nivel}


def _canonico(doc: Any) -> bytes:
    """JSON canônico: o hash não muda com indentação nem com quebra de linha do sistema."""
    return json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _ler(caminho: Path) -> Any:
    return json.loads(caminho.read_text(encoding="utf-8"))


def selar_pacote(diretorio: Path, *, versao: str, gerado_em: date) -> dict[str, Any]:
    """Grava manifesto.json com o checksum de cada arquivo do pacote."""
    arquivos = {
        nome: {"sha256": hashlib.sha256(_canonico(_ler(diretorio / nome))).hexdigest(),
               "esquema": f"esquemas/{nome.removesuffix('.json')}.schema.json"}
        for nome in ARQUIVOS
    }
    manifesto = {"versao": versao, "gerado_em": gerado_em.isoformat(), "arquivos": arquivos}
    (diretorio / "manifesto.json").write_text(json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifesto


def _vigente(linha: dict[str, Any], data: date, inicio: str, fim: str) -> bool:
    return date.fromisoformat(linha[inicio]) <= data and (fim not in linha or data <= date.fromisoformat(linha[fim]))


class Pacote:
    def __init__(self, manifesto: dict[str, Any], conteudo: dict[str, Any]) -> None:
        self.versao: str = manifesto["versao"]
        self.gerado_em: str = manifesto["gerado_em"]
        self.sha256 = hashlib.sha256(_canonico(manifesto["arquivos"])).hexdigest()
        self.fontes: list[dict[str, Any]] = conteudo["fontes.json"]["fontes"]
        self.documentos: list[dict[str, Any]] = conteudo["documentos.json"]["documentos"]
        cobertura = conteudo["cobertura.json"]
        self.aspectos: dict[str, str] = cobertura["aspectos"]
        self.legenda_status: dict[str, str] = cobertura["status"]
        self._linhas: list[dict[str, Any]] = cobertura["linhas"]
        self.regras: dict[str, Any] = conteudo["regras.json"]
        self.fora_do_mvp: list[dict[str, Any]] = conteudo["escopo.json"]["fora_do_mvp"]
        self._fontes = {f["id"]: f for f in self.fontes}
        self._documentos = {d["id"]: d for d in self.documentos}
        self._locais = {r["id"]: r for r in self.regras["local_operacao"]}

    # --- consultas simples ---------------------------------------------------------------------

    def fonte(self, id_fonte: str) -> dict[str, Any]:
        if id_fonte not in self._fontes:
            raise KeyError(f"fonte desconhecida: {id_fonte}")
        return self._fontes[id_fonte]

    def documento(self, id_documento: str) -> dict[str, Any]:
        if id_documento not in self._documentos:
            raise KeyError(f"documento desconhecido: {id_documento}")
        return self._documentos[id_documento]

    def regra_local(self, id_regra: str) -> dict[str, Any]:
        if id_regra not in self._locais:
            raise KeyError(f"regra de local desconhecida: {id_regra}")
        return self._locais[id_regra]

    def marcos_vigentes(self, data: date) -> list[dict[str, Any]]:
        return [m for m in self.regras["marcos"] if _vigente(m, data, "inicio", "fim")]

    def resumo(self) -> dict[str, str]:
        return {"versao": self.versao, "gerado_em": self.gerado_em, "sha256": self.sha256}

    # --- matriz de cobertura -------------------------------------------------------------------

    def cobertura(self, documento: str, aspecto: str, *, uf: str | None, municipio: str | None, data: date) -> Cobertura:
        """A linha mais específica vence: município > UF > geral. Sem linha, nunca se inventa nada."""
        candidatas = [
            linha for linha in self._linhas
            if linha["documento"] == documento and linha["aspecto"] == aspecto
            and _vigente(linha, data, "vigencia_inicio", "vigencia_fim")
        ]
        niveis = (
            ("municipio", lambda l: l["uf"] == uf and l["municipio"] == municipio),
            ("uf", lambda l: l["uf"] == uf and l["municipio"] == "*"),
            ("geral", lambda l: l["uf"] == "*" and l["municipio"] == "*"),
        )
        for nivel, casa in niveis:
            for linha in candidatas:
                if casa(linha):
                    return Cobertura(linha["status"], linha["motivo"], list(linha["fontes"]), nivel)
        return Cobertura(STATUS_SEM_FONTE, "Nenhuma fonte oficial confirmada no pacote para esta combinação.", [], "nenhuma")

    def matriz(self, *, uf: str | None, municipio: str | None, data: date) -> list[dict[str, Any]]:
        return [
            {
                "documento": doc["id"],
                "nome": doc["nome"],
                "aspectos": {
                    aspecto: self.cobertura(doc["id"], aspecto, uf=uf, municipio=municipio, data=data).como_dict()
                    for aspecto in self.aspectos
                },
            }
            for doc in self.documentos
        ]


def _conferir_referencias(conteudo: dict[str, Any]) -> None:
    fontes = {f["id"] for f in conteudo["fontes.json"]["fontes"]}
    documentos = {d["id"] for d in conteudo["documentos.json"]["documentos"]}
    regras = conteudo["regras.json"]
    citadas: list[tuple[str, str]] = []
    for doc in conteudo["documentos.json"]["documentos"]:
        citadas.append((doc["fonte"], "documentos.json"))
    for linha in conteudo["cobertura.json"]["linhas"]:
        citadas += [(f, "cobertura.json") for f in linha["fontes"]]
        if linha["documento"] not in documentos:
            raise PacoteInvalido(f"cobertura.json cita o documento desconhecido '{linha['documento']}'")
    for regra in [*regras["marcos"], regras["base"], *regras["local_operacao"]]:
        citadas.append((regra["fonte"], "regras.json"))
    for item in conteudo["escopo.json"]["fora_do_mvp"]:
        citadas += [(f, "escopo.json") for f in item["fontes"]]
    for fonte, arquivo in citadas:
        if fonte not in fontes:
            raise PacoteInvalido(f"{arquivo} cita a fonte desconhecida '{fonte}'")


def carregar_pacote(diretorio: Path) -> Pacote:
    caminho_manifesto = diretorio / "manifesto.json"
    if not caminho_manifesto.exists():
        raise PacoteInvalido(f"manifesto.json não encontrado em {diretorio}: rode tools/selar_pacote.py")
    manifesto = _ler(caminho_manifesto)
    conteudo: dict[str, Any] = {}
    for nome, meta in manifesto["arquivos"].items():
        caminho = diretorio / nome
        if not caminho.exists():
            raise PacoteInvalido(f"o manifesto lista {nome}, mas o arquivo não existe")
        doc = _ler(caminho)
        if hashlib.sha256(_canonico(doc)).hexdigest() != meta["sha256"]:
            raise PacoteInvalido(f"checksum diferente do manifesto em {nome}: o arquivo mudou depois de selado")
        erros = sorted(Draft202012Validator(_ler(diretorio / meta["esquema"])).iter_errors(doc), key=str)
        if erros:
            raise PacoteInvalido(f"esquema: {nome} não segue {meta['esquema']}: {erros[0].message}")
        conteudo[nome] = doc
    _conferir_referencias(conteudo)
    return Pacote(manifesto, conteudo)
