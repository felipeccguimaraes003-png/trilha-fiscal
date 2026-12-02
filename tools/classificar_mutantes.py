"""Classifica os mutantes sobreviventes do mutmut: texto (só mensagem) × lógica.

Uso: python tools/classificar_mutantes.py relatorios/mutacao/sobreviventes.diff
"""
import re
import sys
from collections import Counter

STR = re.compile(r'"(?:[^"\\]|\\.)*"|' + r"'(?:[^'\\]|\\.)*'")


def mudou(bloco: str) -> tuple[str, str]:
    menos = [l[1:] for l in bloco.splitlines() if l.startswith("-") and not l.startswith("---")]
    mais = [l[1:] for l in bloco.splitlines() if l.startswith("+") and not l.startswith("+++")]
    return " ".join(menos).strip(), " ".join(mais).strip()


def tipo(antes: str, depois: str) -> str:
    sem_a, sem_d = STR.sub('""', antes), STR.sub('""', depois)
    if sem_a == sem_d:
        return "texto"  # só o conteúdo de uma string mudou (XX..XX, maiúsculas, minúsculas)
    # string trocada por None em argumento de mensagem
    if STR.sub("None", antes).replace(" ", "") == depois.replace(" ", "") or re.sub(STR, "None", antes, count=1).replace(" ", "") == depois.replace(" ", ""):
        return "texto-none"
    return "logica"


def main(caminho: str) -> None:
    blocos = re.split(r"^=== ", open(caminho, encoding="utf-8").read(), flags=re.M)[1:]
    contagem = Counter()
    logicos = []
    for b in blocos:
        nome = b.split("\n", 1)[0].strip()
        antes, depois = mudou(b)
        t = tipo(antes, depois)
        modulo = nome.split(".")[2]
        contagem[(modulo, t)] += 1
        if t == "logica":
            logicos.append((nome, antes, depois))
    for (m, t), n in sorted(contagem.items()):
        print(f"{m:12} {t:11} {n}")
    print()
    for nome, a, d in logicos:
        print(f"{nome}\n  - {a[:160]}\n  + {d[:160]}")


if __name__ == "__main__":
    main(sys.argv[1])
