#!/bin/sh
# Testes de mutação do núcleo, num container Linux (o mutmut 3 usa fork).
#   MSYS_NO_PATHCONV=1 docker run --rm -v "$PWD:/repo" python:3.13-slim sh /repo/tools/mutacao.sh
set -e
rm -rf /work && mkdir -p /work && cp -r /repo/api /work/api && cd /work/api
pip install -q --root-user-action=ignore fastapi httpx jsonschema uvicorn pytest pytest-cov hypothesis respx "mutmut>=3,<4"
export TRILHA_DADOS=/repo/dados PYTHONPATH=src
python -m pytest -q -p no:cacheprovider tests/unidade tests/propriedades | tail -1
mutmut run --max-children 4 > /dev/null 2>&1 || true
mkdir -p /repo/relatorios/mutacao
{
  echo "mutmut $(pip show mutmut | sed -n 's/^Version: //p') · $(date -u +%Y-%m-%dT%H:%MZ)"
  mutmut results --all true 2>/dev/null || mutmut results
} > /repo/relatorios/mutacao/resultado.txt
for m in $(mutmut results 2>/dev/null | awk -F: '/survived|no tests|timeout|suspicious/ {print $1}'); do
  echo "=== $m"; mutmut show "$m"
done > /repo/relatorios/mutacao/sobreviventes.diff 2>&1 || true
grep -c ': killed' /repo/relatorios/mutacao/resultado.txt || true
grep -vc ': killed' /repo/relatorios/mutacao/resultado.txt || true
