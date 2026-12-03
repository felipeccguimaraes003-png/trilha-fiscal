import { useEffect, useId, useRef, useState } from 'react';
import { api } from '../api';
import { digitos } from '../formato';
import { valorDigitado } from '../lib/operacao';
import type { Classificacao, Municipio, Operacao, Pergunta, TributosAtuais } from '../tipos';

interface Props {
  pergunta: Pergunta;
  op: Operacao;
  restantes: number;
  documento: string | null;
  onResponder: (campo: string, valor: string) => void;
  onAliquotas: (a: { cbs: string; ibs_uf: string; ibs_mun: string }) => void;
  onMunicipios: (lista: Municipio[]) => void;
  onTributos?: (t: TributosAtuais) => void;
  /** Quantas respostas já foram dadas (só para desenhar o progresso). */
  progresso?: number;
  /** Leva o foco (e a tela) para esta pergunta ao aparecer: só depois de uma ação da pessoa, nunca ao abrir a página. */
  focar?: boolean;
}

/** Mostra uma pergunta por vez, com o motivo dela e a resposta adequada ao campo. */
export default function PerguntaAtual(props: Props) {
  const { pergunta, restantes, progresso = 0, focar = false } = props;
  const id = useId();
  const titulo = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    if (!focar || !titulo.current) return;
    titulo.current.focus({ preventScroll: true });
    titulo.current.closest('section')?.scrollIntoView({ block: 'nearest' });
  }, [focar]);
  const feitos = Math.min(progresso, 12);
  const faltam = Math.min(restantes, 12);
  return (
    <section className="cartao pergunta" aria-labelledby={id}>
      <div className="progresso">
        {Array.from({ length: feitos }, (_, i) => (
          <span key={`f${i}`} className="marco feito" aria-hidden="true" />
        ))}
        <span className="marco agora" aria-hidden="true" />
        {Array.from({ length: faltam }, (_, i) => (
          <span key={`r${i}`} className="marco" aria-hidden="true" />
        ))}
        <p className="passo rotulo">
          Próxima pergunta{restantes > 0 ? ` · depois desta, mais ${restantes}` : ' · é a última'}
        </p>
      </div>
      <h3 id={id} ref={titulo} tabIndex={-1}>
        {pergunta.texto}
      </h3>
      <p className="motivo">
        <strong className="rotulo">Por que a Trilha pergunta:</strong> <span>{pergunta.motivo}</span>
      </p>
      <Resposta {...props} rotuloId={id} />
    </section>
  );
}

function Resposta({ pergunta, op, documento, onResponder, onAliquotas, onMunicipios, onTributos, rotuloId }: Props & { rotuloId: string }) {
  const { campo, opcoes } = pergunta;
  if (campo === 'tributos_atuais') return <TributosDestacados campos={opcoes} onOk={(t) => onTributos?.(t)} />;
  if (opcoes.length) {
    return (
      <div className="opcoes" role="group" aria-labelledby={rotuloId}>
        {opcoes.map((o) => (
          <button key={o.valor} type="button" className="opcao" onClick={() => onResponder(campo, o.valor)}>
            {o.rotulo}
            {o.dispositivo && <small>LC 214, {o.dispositivo}</small>}
          </button>
        ))}
      </div>
    );
  }
  if (campo === 'data') return <CampoTexto rotulo="Data" tipo="date" validar={(v) => (v ? { valor: v } : { erro: 'Informe a data.' })} onOk={(v) => onResponder(campo, v)} />;
  if (campo === 'valor')
    return (
      <CampoTexto
        rotulo="Valor da operação (R$)"
        modo="decimal"
        dica="Ex.: 1.200,00"
        validar={(v) => {
          const valor = valorDigitado(v);
          return valor ? { valor } : { erro: 'Digite um valor maior que zero, como 1.200,00.' };
        }}
        onOk={(v) => onResponder(campo, v)}
      />
    );
  if (campo === 'ncm' || campo === 'nbs') {
    const tamanho = campo === 'ncm' ? 8 : 9;
    return (
      <CampoTexto
        rotulo={`${campo.toUpperCase()} (${tamanho} dígitos)`}
        modo="numeric"
        filtrar={(v) => digitos(v, tamanho)}
        validar={(v) => (v.length === tamanho ? { valor: v } : { erro: `A ${campo.toUpperCase()} tem ${tamanho} dígitos.` })}
        onOk={(v) => onResponder(campo, v)}
      />
    );
  }
  if (campo.endsWith('.uf')) return <EscolherUf onOk={(v) => onResponder(campo, v)} />;
  if (campo.endsWith('.municipio')) {
    const papel = campo.split('.')[0] as 'origem' | 'destino' | 'prestacao';
    return <EscolherMunicipio uf={op[papel].uf ?? ''} onMunicipios={onMunicipios} onOk={(v) => onResponder(campo, v)} />;
  }
  if (campo === 'cclasstrib') return <SeletorClassificacao data={op.data ?? ''} documento={documento ?? ''} onOk={(v) => onResponder(campo, v)} />;
  if (campo === 'aliquotas') return <Aliquotas onOk={onAliquotas} />;
  return <CampoTexto rotulo="Resposta" validar={(v) => (v.trim() ? { valor: v.trim() } : { erro: 'Responda para continuar.' })} onOk={(v) => onResponder(campo, v)} />;
}

interface CampoTextoProps {
  rotulo: string;
  tipo?: string;
  modo?: 'decimal' | 'numeric';
  dica?: string;
  filtrar?: (v: string) => string;
  validar: (v: string) => { valor: string } | { erro: string };
  onOk: (v: string) => void;
}

function CampoTexto({ rotulo, tipo = 'text', modo, dica, filtrar, validar, onOk }: CampoTextoProps) {
  const [valor, setValor] = useState('');
  const [erro, setErro] = useState<string | null>(null);
  const id = useId();
  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    const resultado = validar(valor);
    if ('erro' in resultado) return setErro(resultado.erro);
    setErro(null);
    onOk(resultado.valor);
  };
  return (
    <form className="campo-linha" onSubmit={enviar} noValidate>
      <label htmlFor={id}>{rotulo}</label>
      <div className="linha">
        <input
          id={id}
          type={tipo}
          inputMode={modo}
          placeholder={dica}
          value={valor}
          aria-invalid={erro ? true : undefined}
          aria-describedby={erro ? `${id}-erro` : undefined}
          onChange={(e) => setValor(filtrar ? filtrar(e.target.value) : e.target.value)}
        />
        <button type="submit">Responder</button>
      </div>
      {erro && (
        <p id={`${id}-erro`} className="erro-campo">
          {erro}
        </p>
      )}
    </form>
  );
}

function EscolherUf({ onOk }: { onOk: (v: string) => void }) {
  const [ufs, setUfs] = useState<{ sigla: string; nome: string }[]>([]);
  const [erro, setErro] = useState<string | null>(null);
  const id = useId();
  useEffect(() => {
    api.ufs().then((l) => setUfs([...l].sort((a, b) => a.sigla.localeCompare(b.sigla)))).catch((e) => setErro(e.message));
  }, []);
  return (
    <div className="campo-linha">
      <label htmlFor={id}>UF</label>
      <select id={id} defaultValue="" onChange={(e) => e.target.value && onOk(e.target.value)}>
        <option value="">Escolha a UF</option>
        {ufs.map((u) => (
          <option key={u.sigla} value={u.sigla}>
            {u.sigla} · {u.nome}
          </option>
        ))}
      </select>
      {erro && <p className="erro-campo">{erro}</p>}
    </div>
  );
}

function EscolherMunicipio({ uf, onOk, onMunicipios }: { uf: string; onOk: (v: string) => void; onMunicipios: (l: Municipio[]) => void }) {
  const [lista, setLista] = useState<Municipio[]>([]);
  const [erro, setErro] = useState<string | null>(null);
  const id = useId();
  useEffect(() => {
    if (!uf) return;
    api
      .municipios(uf)
      .then((l) => {
        setLista(l);
        onMunicipios(l);
      })
      .catch((e) => setErro(e.message));
  }, [uf, onMunicipios]);
  return (
    <div className="campo-linha">
      <label htmlFor={id}>Município ({uf}), pela tabela do componente oficial</label>
      <select id={id} defaultValue="" onChange={(e) => e.target.value && onOk(e.target.value)}>
        <option value="">Escolha o município</option>
        {lista.map((m) => (
          <option key={m.codigo} value={m.codigo}>
            {m.nome} ({m.codigo})
          </option>
        ))}
      </select>
      {erro && <p className="erro-campo">{erro}</p>}
    </div>
  );
}

function SeletorClassificacao({ data, documento, onOk }: { data: string; documento: string; onOk: (v: string) => void }) {
  const [busca, setBusca] = useState('');
  const [lista, setLista] = useState<Classificacao[] | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const id = useId();
  useEffect(() => {
    let vivo = true;
    const espera = setTimeout(() => {
      api
        .classificacoes(data, documento, busca)
        .then((l) => vivo && (setLista(l), setErro(null)))
        .catch((e) => vivo && setErro(e.message));
    }, 250);
    return () => {
      vivo = false;
      clearTimeout(espera);
    };
  }, [data, documento, busca]);
  const codigoDigitado = /^\d{6}$/.test(busca) ? busca : null;
  return (
    <div className="seletor-classificacao">
      <label htmlFor={id}>Buscar na lista oficial (código ou descrição)</label>
      <input id={id} type="search" value={busca} placeholder="Ex.: educação, 000001" onChange={(e) => setBusca(e.target.value)} />
      {erro && <p className="erro-campo">{erro}</p>}
      {lista && (
        <p className="dica" aria-live="polite">
          {lista.length} classificaç{lista.length === 1 ? 'ão' : 'ões'}
          {documento ? ' válidas para o documento sugerido' : ''}
          {lista.length > 30 ? ' (mostrando 30; refine a busca)' : ''}.
        </p>
      )}
      <ul className="lista-classificacoes">
        {lista?.slice(0, 30).map((c) => (
          <li key={c.codigo}>
            <button type="button" onClick={() => onOk(c.codigo)}>
              <code>{c.codigo}</code> <span>{c.descricao}</span>
              <small>
                CST {c.cst} · {c.tratamento}
              </small>
            </button>
          </li>
        ))}
      </ul>
      {codigoDigitado && !lista?.some((c) => c.codigo === codigoDigitado) && (
        <button type="button" className="secundario" onClick={() => onOk(codigoDigitado)}>
          Usar o código {codigoDigitado} mesmo assim
        </button>
      )}
    </div>
  );
}

function Aliquotas({ onOk }: { onOk: (a: { cbs: string; ibs_uf: string; ibs_mun: string }) => void }) {
  const [valores, setValores] = useState({ cbs: '', ibs_uf: '0,05', ibs_mun: '0,05' });
  const [erro, setErro] = useState<string | null>(null);
  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    const convertidos = Object.fromEntries(Object.entries(valores).map(([k, v]) => [k, v.replace(',', '.').trim()]));
    if (Object.values(convertidos).some((v) => !/^\d+(\.\d+)?$/.test(v) || Number(v) > 100)) {
      return setErro('Informe as três alíquotas em %, entre 0 e 100.');
    }
    setErro(null);
    onOk(convertidos as { cbs: string; ibs_uf: string; ibs_mun: string });
  };
  const campo = (chave: keyof typeof valores, rotulo: string) => (
    <label className="aliquota">
      {rotulo}
      <input inputMode="decimal" value={valores[chave]} onChange={(e) => setValores({ ...valores, [chave]: e.target.value })} />
    </label>
  );
  return (
    <form onSubmit={enviar} noValidate>
      <div className="linha">
        {campo('cbs', 'CBS (%)')}
        {campo('ibs_uf', 'IBS estadual (%)')}
        {campo('ibs_mun', 'IBS municipal (%)')}
      </div>
      <p className="dica">O IBS de 0,05% + 0,05% vem do art. 344 da LC 214. A CBS depende da alíquota de referência (art. 347), que você informa.</p>
      {erro && <p className="erro-campo">{erro}</p>}
      <button type="submit">Responder</button>
    </form>
  );
}

/** ICMS (ou ISS), PIS e Cofins destacados. Começa em zero; "Não há" responde tudo zero de uma vez. */
function TributosDestacados({ campos, onOk }: { campos: Pergunta['opcoes']; onOk: (t: TributosAtuais) => void }) {
  const [valores, setValores] = useState<Record<string, string>>(() => Object.fromEntries(campos.map((c) => [c.valor, '0,00'])));
  const [erro, setErro] = useState<string | null>(null);
  const idErro = useId();
  const zero: TributosAtuais = { icms: '0', pis: '0', cofins: '0', iss: '0' };
  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    const convertidos: Record<string, string> = {};
    for (const c of campos) {
      const texto = (valores[c.valor] ?? '').trim();
      const v = /^0+([,.]0*)?$/.test(texto) || texto === '' ? '0' : valorDigitado(texto);
      if (v === null) return setErro(`Valor de ${c.rotulo} inválido. Use 0,00 se não houver.`);
      convertidos[c.valor] = v;
    }
    setErro(null);
    onOk({ ...zero, ...convertidos });
  };
  return (
    <form onSubmit={enviar} noValidate>
      <div className="linha">
        {campos.map((c) => (
          <label key={c.valor} className="tributo">
            {c.rotulo} (R$)
            <input
              inputMode="decimal"
              value={valores[c.valor]}
              aria-invalid={erro ? true : undefined}
              aria-describedby={erro ? idErro : undefined}
              onFocus={(e) => e.target.select()}
              onChange={(e) => setValores({ ...valores, [c.valor]: e.target.value })}
            />
          </label>
        ))}
      </div>
      <p className="dica">Estão na nota ou no pedido. A base do IBS e da CBS é calculada pelo componente oficial.</p>
      {erro && (
        <p id={idErro} className="erro-campo">
          {erro}
        </p>
      )}
      <div className="linha">
        <button type="submit">Responder</button>
        <button type="button" className="secundario" onClick={() => onOk(zero)}>
          Não há (tudo zero)
        </button>
      </div>
    </form>
  );
}
