"""Sela o pacote de dados (dados/manifesto.json) depois de qualquer mudança nos arquivos.

    python tools/selar_pacote.py 2026.12.02-1

Depois de selar, o carregador recusa qualquer arquivo alterado sem selar de novo, e o CI confere
que o pacote do repositório continua íntegro e dentro do esquema.
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

from trilha_fiscal.nucleo.pacote import carregar_pacote, selar_pacote

DADOS = Path(__file__).resolve().parents[1] / "dados"

if __name__ == "__main__":
    versao = sys.argv[1] if len(sys.argv) > 1 else date.today().strftime("%Y.%m.%d")
    selar_pacote(DADOS, versao=versao, gerado_em=date.today())
    pacote = carregar_pacote(DADOS)
    print(f"pacote {pacote.versao} selado: {pacote.sha256}")
