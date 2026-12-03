import { createContext, useContext } from 'react';
import { ROTULO_STATUS } from '../formato';
import type { DadosPacote, Status } from '../tipos';

export const PacoteContexto = createContext<DadosPacote | null>(null);

const ICONE: Record<Status, string> = { coberto: '✓', parcial: '◐', 'pendente-fonte': '?', 'fora-escopo': '–' };

/** Selo de status. O texto sempre acompanha a cor (não depende só da cor). */
export function Selo({ status }: { status: Status }) {
  return (
    <span className={`selo selo-${status}`}>
      <span aria-hidden="true">{ICONE[status]}</span> {ROTULO_STATUS[status]}
    </span>
  );
}

/** Lista as fontes citadas, com link, a partir dos ids do pacote. */
export function FontesCitadas({ ids }: { ids: string[] }) {
  const pacote = useContext(PacoteContexto);
  if (!ids.length) return null;
  return (
    <span className="fontes-citadas">
      Fonte{ids.length > 1 ? 's' : ''}:{' '}
      {ids.map((id, i) => {
        const fonte = pacote?.fontes.find((f) => f.id === id);
        return (
          <span key={id}>
            {i > 0 && '; '}
            {fonte ? (
              <a href={fonte.url} target="_blank" rel="noreferrer">
                {fonte.titulo}
              </a>
            ) : (
              id
            )}
          </span>
        );
      })}
    </span>
  );
}

export function Mensagem({ tipo, children }: { tipo: 'erro' | 'aviso' | 'ok' | 'info'; children: React.ReactNode }) {
  return (
    <div className={`mensagem mensagem-${tipo}`} role={tipo === 'erro' ? 'alert' : undefined}>
      {children}
    </div>
  );
}

/** Caixa com rolagem horizontal para tabelas largas. Focável, para quem usa teclado conseguir rolar (WCAG 2.1.1). */
export function Rolagem({ rotulo, children }: { rotulo: string; children: React.ReactNode }) {
  return (
    <div className="rolagem" role="region" aria-label={rotulo} tabIndex={0}>
      {children}
    </div>
  );
}
