import { useId } from 'react';
import { ROTULO_ASPECTO } from '../formato';
import type { Avaliacao, Documento } from '../tipos';
import { FontesCitadas, Mensagem, Selo } from './comum';

interface Props {
  av: Avaliacao | null;
  documentos: Documento[];
  documentoEscolhido: string | null;
  calculando: boolean;
  onDocumento: (id: string | null) => void;
  onCalcular: () => void;
}

/** O que a Trilha já concluiu, sempre com o dispositivo legal e a fonte. */
export default function PainelTrilha({ av, documentos, documentoEscolhido, calculando, onDocumento, onCalcular }: Props) {
  const tituloId = useId();
  const docId = useId();
  if (!av) {
    return (
      <section className="painel" aria-labelledby={tituloId} aria-busy="true">
        <h3 id={tituloId}>O que a Trilha já sabe</h3>
        <p className="dica">Consultando a trilha…</p>
      </section>
    );
  }
  const simulacao = av.tipo_resultado === 'simulacao';
  return (
    <section className="painel" aria-labelledby={tituloId}>
      <h3 id={tituloId}>O que a Trilha já sabe</h3>

      {av.impedimentos.map((i) => (
        <Mensagem key={i.codigo} tipo="erro">
          <strong>Não dá para calcular assim.</strong> {i.texto} <FontesCitadas ids={i.fontes} />
        </Mensagem>
      ))}
      {av.avisos.map((a) => (
        <Mensagem key={a} tipo="aviso">
          {a}
        </Mensagem>
      ))}

      <section>
        <h4>Local da operação</h4>
        {av.local_operacao ? (
          <p>
            {av.local_operacao.texto} <span className="fonte">LC 214, {av.local_operacao.dispositivo}</span>
          </p>
        ) : (
          <p className="dica">Ainda falta informação para aplicar o art. 11 da LC 214.</p>
        )}
      </section>

      <section>
        <h4>Documento fiscal</h4>
        <label htmlFor={docId} className="sr">
          Documento fiscal
        </label>
        <select id={docId} value={documentoEscolhido ?? ''} onChange={(e) => onDocumento(e.target.value || null)}>
          <option value="">{av.documentos_sugeridos.length ? 'Usar a sugestão da Trilha' : 'Deixar a Trilha sugerir'}</option>
          {documentos.map((d) => (
            <option key={d.id} value={d.id}>
              {d.nome} · {d.titulo}
            </option>
          ))}
        </select>
        {av.documentos_sugeridos.length > 0 && (
          <p>
            Sugestão: <strong>{av.documentos_sugeridos.map((d) => d.nome).join(' ou ')}</strong>. {av.documentos_sugeridos[0].texto}
          </p>
        )}
        {Object.keys(av.cobertura_documento).length > 0 && (
          <ul className="cobertura-lista" aria-label="Cobertura para este documento">
            {Object.entries(av.cobertura_documento).map(([aspecto, c]) => (
              <li key={aspecto}>
                <Selo status={c.status} /> <strong>{ROTULO_ASPECTO[aspecto] ?? aspecto}:</strong> {c.motivo}
              </li>
            ))}
          </ul>
        )}
      </section>

      {av.marcos.length > 0 && (
        <section>
          <h4>Regras vigentes na data</h4>
          <ul>
            {av.marcos.map((m) => (
              <li key={m.id}>
                {m.texto} <span className="fonte">LC 214, {m.dispositivo}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {av.hipoteses.length > 0 && (
        <section>
          <h4>Hipóteses assumidas</h4>
          <ul>
            {av.hipoteses.map((h) => (
              <li key={h}>{h}</li>
            ))}
          </ul>
        </section>
      )}

      {simulacao && (
        <Mensagem tipo="aviso">
          A partir de 2027 o componente oficial 1.7.3 não traz as alíquotas. O resultado será uma <strong>estimativa</strong> com as alíquotas
          que você informar.
        </Mensagem>
      )}

      <button type="button" className="primario" disabled={!av.pronta || calculando} onClick={onCalcular}>
        {calculando ? 'Calculando…' : simulacao ? 'Simular a estimativa' : 'Calcular com o componente oficial'}
      </button>
      {!av.pronta && (
        <p className="dica">
          {av.impedimentos.length ? 'Resolva o impedimento acima para liberar o cálculo.' : `Faltam ${av.perguntas.length} resposta${av.perguntas.length > 1 ? 's' : ''} para calcular.`}
        </p>
      )}
    </section>
  );
}
