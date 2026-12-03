import { useEffect, useId, useRef, useState } from 'react';
import { api } from '../api';
import { dataBr } from '../formato';
import { baixar, lerTexto } from '../lib/arquivo';
import { conferirTotais, conferirXml, lerGrupoIbsCbs, type GrupoLido, type LinhaConferencia } from '../lib/xml';
import type { Recibo } from '../tipos';
import { Mensagem, Rolagem } from './comum';

const ABAS = [
  { id: 'negocio', rotulo: 'Negócio' },
  { id: 'tecnico', rotulo: 'Técnico' },
  { id: 'documento', rotulo: 'Documento' },
  { id: 'recibo', rotulo: 'Recibo' },
] as const;
type Aba = (typeof ABAS)[number]['id'];

const STATUS: Record<Recibo['status'], string> = {
  calculado: 'Cálculo do componente oficial',
  simulado: 'Estimativa com alíquotas informadas',
  incompleta: 'Faltam respostas',
  barrada: 'Cálculo barrado pela trilha',
  'erro-de-entrada': 'O componente oficial recusou a entrada',
  'nao-implementado': 'Caso ainda não implementado no componente oficial',
  'falha-tecnica': 'Falha técnica no componente oficial',
};

export default function Resultado({ recibo }: { recibo: Recibo }) {
  const [aba, setAba] = useState<Aba>('negocio');
  const base = useId();
  const secao = useRef<HTMLElement>(null);
  // O resultado aparece abaixo da grade: leva a tela e o foco até ele, para ninguém clicar em "Calcular" e achar que nada aconteceu.
  useEffect(() => {
    secao.current?.scrollIntoView({ block: 'start' });
    secao.current?.focus({ preventScroll: true });
  }, [recibo.hash, recibo.criado_em]);
  const refs = useRef<(HTMLButtonElement | null)[]>([]);
  const teclado = (e: React.KeyboardEvent, i: number) => {
    const passo = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
    if (!passo) return;
    const proximo = (i + passo + ABAS.length) % ABAS.length;
    setAba(ABAS[proximo].id);
    refs.current[proximo]?.focus();
  };
  const ok = recibo.status === 'calculado' || recibo.status === 'simulado';

  return (
    <section ref={secao} tabIndex={-1} className="cartao resultado" aria-labelledby={`${base}-titulo`}>
      <div className="resultado-topo">
        <p className={`etiqueta etiqueta-${recibo.status}`}>{STATUS[recibo.status]}</p>
        <Manchete id={`${base}-titulo`} texto={recibo.explicacao?.negocio.manchete ?? null} />
      </div>
      <div className="resultado-corpo">
      {!ok && <SemResultado recibo={recibo} />}
      <div role="tablist" aria-label="Visões do resultado" className="abas">
        {ABAS.map((a, i) => (
          <button
            key={a.id}
            ref={(el) => (refs.current[i] = el)}
            role="tab"
            id={`${base}-aba-${a.id}`}
            aria-selected={aba === a.id}
            aria-controls={`${base}-painel-${a.id}`}
            tabIndex={aba === a.id ? 0 : -1}
            onClick={() => setAba(a.id)}
            onKeyDown={(e) => teclado(e, i)}
          >
            {a.rotulo}
          </button>
        ))}
      </div>
      {ABAS.map((a) => (
        <div key={a.id} role="tabpanel" id={`${base}-painel-${a.id}`} aria-labelledby={`${base}-aba-${a.id}`} hidden={aba !== a.id} tabIndex={0}>
          {aba === a.id && a.id === 'negocio' && <VisaoNegocio recibo={recibo} />}
          {aba === a.id && a.id === 'tecnico' && <VisaoTecnica recibo={recibo} />}
          {aba === a.id && a.id === 'documento' && <VisaoDocumento recibo={recibo} />}
          {aba === a.id && a.id === 'recibo' && <VisaoRecibo recibo={recibo} />}
        </div>
      ))}
      </div>
    </section>
  );
}

/** "R$ 9,72 de IBS e CBS sobre R$ 1.080,00": o total em tamanho de cartaz, o resto em tamanho de leitura. */
function Manchete({ id, texto }: { id: string; texto: string | null }) {
  if (!texto) return <h2 id={id}>Resultado</h2>;
  const corte = texto.indexOf(' de ');
  if (corte < 0) return <h2 id={id}>{texto}</h2>;
  return (
    <h2 id={id}>
      <span className="total-grande">{texto.slice(0, corte)}</span> <span className="total-sobre">{texto.slice(corte + 1)}</span>
    </h2>
  );
}

function SemResultado({ recibo }: { recibo: Recibo }) {
  const erros = recibo.resultado?.erros ?? [];
  const impedimentos = recibo.avaliacao.impedimentos;
  return (
    <Mensagem tipo="erro">
      {impedimentos.map((i) => (
        <p key={i.codigo}>{i.texto}</p>
      ))}
      {erros.map((e) => (
        <p key={e.code}>
          <code>{e.code}</code> {e.title}: {e.detail}
        </p>
      ))}
      {!impedimentos.length && !erros.length && <p>Não houve resultado para esta operação.</p>}
    </Mensagem>
  );
}

function VisaoNegocio({ recibo }: { recibo: Recibo }) {
  const e = recibo.explicacao;
  if (!e) return <p className="dica">Sem explicação: não houve cálculo.</p>;
  return (
    <div>
      <p className="rotulo-origem">{e.negocio.rotulo}</p>
      <ul className="frases">
        {e.negocio.frases.map((f) => (
          <li key={f}>{f}</li>
        ))}
      </ul>
      <h3>O que mudaria este resultado</h3>
      <dl className="sensibilidade">
        {e.sensibilidade.map((s) => (
          <div key={s.parametro}>
            <dt>{s.parametro}</dt>
            <dd>
              {s.efeito} <span className="fonte">{s.fonte}</span>
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

function VisaoTecnica({ recibo }: { recibo: Recibo }) {
  const e = recibo.explicacao;
  const conf = recibo.conferencia;
  return (
    <div>
      {e && (
        <>
          <h3>Códigos</h3>
          <dl className="codigos">
            {Object.entries(e.tecnico.codigos).map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>
                  <code>{v}</code>
                </dd>
              </div>
            ))}
          </dl>
          <h3>Memória de cálculo</h3>
          <Rolagem rotulo="Memória de cálculo">
            <table>
              <thead>
                <tr>
                  <th scope="col">Etapa</th>
                  <th scope="col">Fórmula</th>
                  <th scope="col">Resultado</th>
                  <th scope="col">Fonte</th>
                </tr>
              </thead>
              <tbody>
                {e.tecnico.etapas.map((p) => (
                  <tr key={p.passo}>
                    <th scope="row">{p.passo}</th>
                    <td>{p.formula}</td>
                    <td className="num">{p.resultado}</td>
                    <td>{p.fonte}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Rolagem>
        </>
      )}
      {conf && (
        <>
          <h3>Conferência independente</h3>
          <p>
            A Trilha recalcula o que o componente oficial devolveu, sem usar o código dele:{' '}
            <strong>
              {conf.checagens.filter((c) => c.ok).length} de {conf.checagens.length} checagens batem
            </strong>
            .
          </p>
          <Rolagem rotulo="Conferência independente">
            <table>
              <thead>
                <tr>
                  <th scope="col">Checagem</th>
                  <th scope="col">Esperado</th>
                  <th scope="col">Oficial</th>
                  <th scope="col">Situação</th>
                </tr>
              </thead>
              <tbody>
                {conf.checagens.map((c) => (
                  <tr key={c.id}>
                    <th scope="row">{c.descricao}</th>
                    <td className="num">{c.esperado}</td>
                    <td className="num">{c.obtido}</td>
                    <td>{c.ok ? '✓ bate' : '✗ diverge'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Rolagem>
        </>
      )}
      {e && (
        <details>
          <summary>Memória devolvida pelo componente oficial</summary>
          <dl>
            {Object.entries(e.tecnico.memoria_oficial).map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{v}</dd>
              </div>
            ))}
          </dl>
        </details>
      )}
    </div>
  );
}

// Só o que foi testado contra o componente oficial ao vivo (ver a matriz de cobertura).
const GERA_GRUPO: Record<string, string> = { nfe: 'nfe', nfce: 'nfce' };
const VALIDA: Record<string, string> = { ...GERA_GRUPO, nfse: 'nfse' };

function VisaoDocumento({ recibo }: { recibo: Recibo }) {
  const doc = recibo.avaliacao.documento;
  const campos = recibo.explicacao?.tecnico.campos_xml ?? [];
  return (
    <div>
      <p>
        Documento: <strong>{recibo.explicacao?.tecnico.codigos.documento ?? doc ?? 'não definido'}</strong>
      </p>
      {campos.length > 0 && (
        <>
          <h3>Campos do grupo IBSCBS que esta operação preenche</h3>
          <Rolagem rotulo="Campos do grupo IBSCBS">
            <table>
              <thead>
                <tr>
                  <th scope="col">Campo</th>
                  <th scope="col">Valor</th>
                </tr>
              </thead>
              <tbody>
                {campos.map((c) => (
                  <tr key={c.tag}>
                    <th scope="row">
                      <code>{c.tag}</code>
                    </th>
                    <td className="num">{c.valor}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Rolagem>
        </>
      )}
      <GrupoXml recibo={recibo} />
      <LeitorXml recibo={recibo} />
    </div>
  );
}

function GrupoXml({ recibo }: { recibo: Recibo }) {
  const doc = recibo.avaliacao.documento;
  const tipo = doc ? GERA_GRUPO[doc] : undefined;
  const [estado, setEstado] = useState<{ xml: string; valido: boolean; erro: string | null; versao_nt: string } | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [gerando, setGerando] = useState(false);
  if (!recibo.requisicao_oficial || recibo.status !== 'calculado') return null;
  if (!tipo) {
    return (
      <Mensagem tipo="info">
        Nesta versão a Trilha gera o grupo XML só para NF-e e NFC-e, os casos testados contra o componente oficial. Veja a tela Cobertura.
      </Mensagem>
    );
  }
  const gerar = async () => {
    setGerando(true);
    try {
      setEstado(await api.grupoXml(recibo.requisicao_oficial!, tipo));
      setErro(null);
    } catch (e) {
      setErro((e as Error).message);
    } finally {
      setGerando(false);
    }
  };
  return (
    <section>
      <h3>Grupo XML pelo componente oficial</h3>
      <button type="button" onClick={gerar} disabled={gerando}>
        {gerando ? 'Gerando…' : 'Gerar o grupo IBSCBS e validar no esquema oficial'}
      </button>
      {erro && <Mensagem tipo="erro">{erro}</Mensagem>}
      {estado && (
        <>
          <Mensagem tipo={estado.valido ? 'ok' : 'erro'}>
            {estado.valido ? `Válido no esquema oficial (NT ${estado.versao_nt}).` : `Inválido: ${estado.erro}`}
          </Mensagem>
          <pre className="xml" tabIndex={0} aria-label="Grupo XML gerado">
            {estado.xml}
          </pre>
          <button type="button" className="secundario" onClick={() => baixar(`grupo-ibscbs-${tipo}.xml`, estado.xml, 'application/xml')}>
            Baixar o XML
          </button>
        </>
      )}
    </section>
  );
}

function LeitorXml({ recibo }: { recibo: Recibo }) {
  const id = useId();
  const [texto, setTexto] = useState<string | null>(null);
  const [lido, setLido] = useState<GrupoLido | null>(null);
  const [item, setItem] = useState(0);
  const [erro, setErro] = useState<string | null>(null);
  const [validacao, setValidacao] = useState<{ valido: boolean; erro: string | null } | null>(null);
  const r = recibo.resultado;
  if (!r || !recibo.explicacao) return null;

  const abrir = async (arquivo: File | undefined) => {
    setLido(null);
    setValidacao(null);
    setErro(null);
    if (!arquivo) return;
    try {
      const conteudo = await lerTexto(arquivo);
      setTexto(conteudo);
      setLido(lerGrupoIbsCbs(conteudo));
      setItem(0);
    } catch (e) {
      setErro((e as Error).message);
    }
  };

  const linhas: LinhaConferencia[] = lido
    ? conferirXml(lido.itens[item], {
        cst: r.cst,
        cclasstrib: r.cclasstrib,
        base: recibo.explicacao.negocio.base,
        tributos: r.tributos,
      })
    : [];
  const tipo = recibo.avaliacao.documento ? VALIDA[recibo.avaliacao.documento] : undefined;
  const validar = async () => {
    try {
      const subtipo = /<(NFe|CTe|BPe|NF3e|NFSe|DPS)[\s>]/.test(texto ?? '') ? 'nota' : 'grupo';
      setValidacao(await api.validarXml(texto!, tipo!, subtipo));
    } catch (e) {
      setErro((e as Error).message);
    }
  };

  return (
    <section>
      <h3>Conferir um XML seu</h3>
      <p className="dica">
        O arquivo é lido <strong>só no seu navegador</strong>: nada é enviado. Use XML de teste; não coloque dados de clientes em
        lugares públicos.
      </p>
      <label htmlFor={id}>Arquivo XML (nota ou só o grupo IBSCBS)</label>
      <input id={id} type="file" accept=".xml,text/xml,application/xml" onChange={(e) => abrir(e.target.files?.[0])} />
      {erro && <Mensagem tipo="erro">{erro}</Mensagem>}
      {lido && (
        <>
          {lido.itens.length > 1 && (
            <label>
              Item da nota{' '}
              <select value={item} onChange={(e) => setItem(Number(e.target.value))}>
                {lido.itens.map((it, i) => (
                  <option key={i} value={i}>
                    nItem {it.nItem || i + 1}
                  </option>
                ))}
              </select>
            </label>
          )}
          <p>
            <strong>
              {linhas.filter((l) => l.ok).length} de {linhas.length} campos batem
            </strong>{' '}
            com esta simulação.
          </p>
          <Rolagem rotulo="Conferência do XML com a simulação">
            <table>
              <thead>
                <tr>
                  <th scope="col">Campo</th>
                  <th scope="col">No seu XML</th>
                  <th scope="col">Na simulação</th>
                  <th scope="col">Situação</th>
                </tr>
              </thead>
              <tbody>
                {linhas.map((l) => (
                  <tr key={l.campo}>
                    <th scope="row">
                      <code>{l.campo}</code>
                    </th>
                    <td className="num">{l.xml ?? '(ausente)'}</td>
                    <td className="num">{l.esperado ?? '–'}</td>
                    <td>{l.ok ? '✓ bate' : '✗ diverge'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Rolagem>
          <TotaisDoXml lido={lido} />
          {tipo && (
            <div className="privacidade">
              <p className="dica">
                Opcional: validar no esquema oficial. O arquivo vai para o componente oficial que roda <strong>na sua máquina</strong>{' '}
                (Docker), não para a internet.
              </p>
              <button type="button" className="secundario" onClick={validar}>
                Validar no componente local
              </button>
              {validacao && (
                <Mensagem tipo={validacao.valido ? 'ok' : 'erro'}>
                  {validacao.valido ? 'Válido no esquema oficial.' : `Inválido: ${validacao.erro}`}
                </Mensagem>
              )}
            </div>
          )}
        </>
      )}
    </section>
  );
}

function VisaoRecibo({ recibo }: { recibo: Recibo }) {
  const v = recibo.versoes;
  return (
    <div>
      <p>
        O recibo guarda a entrada, as versões usadas e a resposta oficial. Com as mesmas versões, a mesma entrada dá o mesmo hash.
      </p>
      <dl className="codigos">
        <div>
          <dt>Calculadora oficial</dt>
          <dd>{v.calculadora ? `${v.calculadora.versaoApp}, base ${v.calculadora.versaoDb} (${v.calculadora.imagem})` : 'não consultada'}</dd>
        </div>
        <div>
          <dt>Pacote de dados</dt>
          <dd>
            {v.pacote.versao} · <code title={v.pacote.sha256}>sha256 {v.pacote.sha256.slice(0, 12)}…</code>
          </dd>
        </div>
        <div>
          <dt>Trilha</dt>
          <dd>{v.trilha}</dd>
        </div>
        <div>
          <dt>Criado em</dt>
          <dd>{dataBr(recibo.criado_em)} {recibo.criado_em.slice(11, 19)} UTC</dd>
        </div>
        <div>
          <dt>Hash do recibo</dt>
          <dd>
            <code className="hash">{recibo.hash}</code>
          </dd>
        </div>
      </dl>
      {recibo.hipoteses.length > 0 && (
        <>
          <h3>Hipóteses</h3>
          <ul>
            {recibo.hipoteses.map((h) => (
              <li key={h}>{h}</li>
            ))}
          </ul>
        </>
      )}
      <h3>Fora desta simulação</h3>
      <ul>
        {recibo.limites.map((l) => (
          <li key={l.id}>
            <strong>{l.titulo}:</strong> {l.motivo}
          </li>
        ))}
      </ul>
      <Mensagem tipo="info">{recibo.aviso_legal}</Mensagem>
      <div className="linha">
        <button type="button" className="secundario" onClick={() => baixar(`recibo-${recibo.hash.slice(0, 12)}.json`, JSON.stringify(recibo, null, 2), 'application/json')}>
          Baixar o recibo (.json)
        </button>
      </div>
      <Reproduzir recibo={recibo} />
    </div>
  );
}

export function Reproduzir({ recibo }: { recibo: Recibo }) {
  const [res, setRes] = useState<Awaited<ReturnType<typeof api.reproduzir>> | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [rodando, setRodando] = useState(false);
  const rodar = async () => {
    setRodando(true);
    try {
      setRes(await api.reproduzir(recibo));
      setErro(null);
    } catch (e) {
      setErro((e as Error).message);
    } finally {
      setRodando(false);
    }
  };
  return (
    <div className="reproduzir">
      <button type="button" onClick={rodar} disabled={rodando}>
        {rodando ? 'Reproduzindo…' : 'Reproduzir este recibo agora'}
      </button>
      {erro && <Mensagem tipo="erro">{erro}</Mensagem>}
      {res && (
        <Mensagem tipo={res.mesmo_resultado ? 'ok' : 'aviso'}>
          <p>
            Mesmas versões: <strong>{res.mesmas_versoes ? 'sim' : 'não'}</strong> · Mesmo resultado: <strong>{res.mesmo_resultado ? 'sim' : 'não'}</strong>
          </p>
          {res.aviso && <p>{res.aviso}</p>}
          <p className="dica">
            Hash original <code>{res.hash_original.slice(0, 16)}…</code> · novo <code>{res.hash_novo.slice(0, 16)}…</code>
          </p>
        </Mensagem>
      )}
    </div>
  );
}

/** O total do grupo (IBSCBSTot) tem que ser a soma dos itens. Achado numa nota pública de homologação. */
function TotaisDoXml({ lido }: { lido: GrupoLido }) {
  const linhas = conferirTotais(lido);
  if (!linhas.length) return null;
  const divergentes = linhas.filter((l) => !l.ok);
  return (
    <>
      <h4>Totais da nota × soma dos itens</h4>
      {divergentes.length > 0 ? (
        <Mensagem tipo="erro">
          <strong>O total do grupo IBSCBSTot não é a soma dos itens</strong> em {divergentes.map((l) => l.campo).join(', ')}. Confira antes de
          transmitir.
        </Mensagem>
      ) : (
        <Mensagem tipo="ok">Os totais do grupo IBSCBSTot batem com a soma dos itens.</Mensagem>
      )}
      <Rolagem rotulo="Totais da nota e soma dos itens">
        <table>
          <thead>
            <tr>
              <th scope="col">Total</th>
              <th scope="col">Na nota</th>
              <th scope="col">Soma dos itens</th>
              <th scope="col">Situação</th>
            </tr>
          </thead>
          <tbody>
            {linhas.map((l) => (
              <tr key={l.campo}>
                <th scope="row">
                  <code>{l.campo}</code>
                </th>
                <td className="num">{l.total}</td>
                <td className="num">{l.somaItens}</td>
                <td className={l.ok ? 'ok-sim' : 'ok-nao'}>{l.ok ? '✓ bate' : '✗ diverge'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Rolagem>
    </>
  );
}
