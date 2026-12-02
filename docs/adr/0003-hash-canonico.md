# ADR 0003: Hash sobre JSON canônico, não sobre bytes do arquivo

- Status: aceita (02/12/2026)

## Contexto

O repositório roda em Windows e Linux. O Git pode trocar CRLF por LF, e um editor pode reformatar o JSON. Um hash dos bytes mudaria sem que nenhuma regra mudasse.

## Decisão

O sha256 de cada arquivo do pacote, e o hash do recibo, são calculados sobre o JSON canônico: chaves ordenadas, separadores compactos e UTF-8. O hash do recibo cobre a entrada, as versões (calculadora, base, pacote, Trilha) e a resposta oficial. A data e a hora do recibo ficam de fora.

## Consequências

- A mesma operação, com as mesmas versões, dá sempre o mesmo hash, e a reprodução de um recibo pode ser conferida.
- Mudar só a formatação de um arquivo não muda o selo. Mudar um valor muda.
- O `.gitattributes` também fixa `eol=lf`, como segunda proteção.
