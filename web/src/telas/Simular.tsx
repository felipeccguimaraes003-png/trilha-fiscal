import { useCallback, useEffect, useMemo, useState } from 'react';
import { api } from '../api';
import { Mensagem } from '../componentes/comum';
import PainelTrilha from '../componentes/PainelTrilha';
import PerguntaAtual from '../componentes/PerguntaAtual';
import Resultado from '../componentes/Resultado';
import { EXEMPLOS } from '../exemplos';
import { operacaoVazia } from '../formato';
import { aplicar, limpar, respostasDadas } from '../lib/operacao';
import type { Avaliacao, Documento, Municipio, Operacao, Recibo } from '../tipos';

export default function Simular({ onRecibo }: { onRecibo: (r: Recibo) => void }) {
  const [op, setOp] = useState<Operacao>(operacaoVazia);
  const [av, setAv] = useState<Avaliacao | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [recibo, setRecibo] = useState<Recibo | null>(null);
  const [calculando, setCalculando] = useState(false);
  const [nomes, setNomes] = useState<Record<number, string>>({});
  const [documentos, setDocumentos] = useState<Documento[]>([]);

  const mudar = (novo: Operacao) => {
    setOp(novo);
    setRecibo(null);
  };

  useEffect(() => {
    api.documentos().then(setDocumentos).catch(() => setDocumentos([]));
  }, []);

  // A cada mudança, a trilha reavalia a operação: perguntas, impedimentos e o que já se sabe.
  useEffect(() => {
    let vivo = true;
    const espera = setTimeout(() => {
      api
        .avaliar(op)
        .then((a) => vivo && (setAv(a), setErro(null)))
        .catch((e) => vivo && setErro(e.message));
    }, 150);
    return () => {
      vivo = false;
      clearTimeout(espera);
    };
  }, [op]);

  const guardarNomes = useCallback((lista: Municipio[]) => {
    setNomes((n) => ({ ...n, ...Object.fromEntries(lista.map((m) => [m.codigo, m.nome])) }));
  }, []);

  // Nomes dos municípios dos exemplos (a lista vem do componente oficial).
  const ufs = useMemo(() => [...new Set([op.origem.uf, op.destino.uf, op.prestacao.uf].filter(Boolean) as string[])], [op]);
  useEffect(() => {
    ufs.forEach((uf) => api.municipios(uf).then(guardarNomes).catch(() => undefined));
  }, [ufs, guardarNomes]);

  const calcular = async () => {
    setCalculando(true);
    try {
      const r = await api.simular(op);
      setRecibo(r);
      onRecibo(r);
      setErro(null);
    } catch (e) {
      setErro((e as Error).message);
    } finally {
      setCalculando(false);
    }
  };

  const pergunta = av?.perguntas[0];
  const respostas = respostasDadas(op, nomes);

  return (
    <section aria-labelledby="titulo-simular">
      <h2 id="titulo-simular">Simular uma operação</h2>
      <p className="lead">
        Responda às perguntas. A Trilha só calcula quando tem o que precisa, e mostra de onde veio cada regra. Nada do que você digita é guardado.
      </p>

      <div className="exemplos" role="group" aria-label="Exemplos prontos">
        {EXEMPLOS.map((e) => (
          <button key={e.id} type="button" className="exemplo" onClick={() => mudar(e.operacao)}>
            <strong>{e.titulo}</strong>
            <small>{e.resumo}</small>
          </button>
        ))}
        <button type="button" className="exemplo exemplo-zero" onClick={() => mudar(operacaoVazia())}>
          <strong>Começar do zero</strong>
          <small>Uma pergunta por vez.</small>
        </button>
      </div>

      {erro && <Mensagem tipo="erro">{erro}</Mensagem>}

      <div className="grade">
        <div className="coluna">
          {pergunta && (
            <PerguntaAtual
              key={`${pergunta.campo}-${respostas.length}`}
              pergunta={pergunta}
              op={op}
              restantes={(av?.perguntas.length ?? 1) - 1}
              documento={av?.documento ?? null}
              onResponder={(campo, valor) => mudar(aplicar(op, campo, valor))}
              onAliquotas={(aliquotas) => mudar({ ...op, aliquotas })}
              onMunicipios={guardarNomes}
            />
          )}
          {av && !pergunta && <Mensagem tipo="ok">Todas as perguntas foram respondidas.</Mensagem>}

          <section className="cartao" aria-labelledby="titulo-respostas">
            <h3 id="titulo-respostas">Suas respostas</h3>
            {respostas.length === 0 ? (
              <p className="dica">Nenhuma ainda. Escolha um exemplo ou responda à primeira pergunta.</p>
            ) : (
              <dl className="respostas">
                {respostas.map((r) => (
                  <div key={r.campo}>
                    <dt>{r.rotulo}</dt>
                    <dd>
                      {r.valor}{' '}
                      <button type="button" className="link" onClick={() => mudar(limpar(op, r.campo))} aria-label={`Alterar ${r.rotulo}`}>
                        alterar
                      </button>
                    </dd>
                  </div>
                ))}
              </dl>
            )}
          </section>
        </div>

        <PainelTrilha
          av={av}
          documentos={documentos}
          documentoEscolhido={op.documento}
          calculando={calculando}
          onDocumento={(documento) => mudar({ ...op, documento })}
          onCalcular={calcular}
        />
      </div>

      {recibo && <Resultado recibo={recibo} />}
    </section>
  );
}
