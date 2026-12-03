import { useId, useState } from 'react';
import { api } from '../api';
import { Mensagem, Rolagem } from '../componentes/comum';
import { Reproduzir } from '../componentes/Resultado';
import { brl } from '../formato';
import { lerTexto } from '../lib/arquivo';
import type { Diferencas, Recibo } from '../tipos';

const rotulo = (r: Recibo, i: number) =>
  `#${i + 1} · ${r.entrada.descricao ?? 'Operação'} · ${r.explicacao?.negocio.manchete ?? r.status}`;

const sinal = (v: string | null) => (v === null ? '–' : `${Number(v) > 0 ? '+' : ''}${brl(v)}`);

export default function Comparar({ historico, onAbrir }: { historico: Recibo[]; onAbrir: (r: Recibo) => void }) {
  const [a, setA] = useState(0);
  const [b, setB] = useState(1);
  const [dif, setDif] = useState<Diferencas | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const ids = { a: useId(), b: useId(), arquivo: useId() };

  const abrir = async (arquivos: FileList | null) => {
    setErro(null);
    for (const arquivo of Array.from(arquivos ?? [])) {
      try {
        const r = JSON.parse(await lerTexto(arquivo));
        if (!r || typeof r.hash !== 'string' || !r.entrada || !r.versoes) throw new Error();
        onAbrir(r as Recibo);
      } catch {
        setErro(`${arquivo.name} não é um recibo da Trilha Fiscal.`);
      }
    }
  };

  const comparar = async () => {
    try {
      const res = await api.comparar(historico[a].entrada, historico[b].entrada);
      setDif(res.diferencas);
      setErro(null);
    } catch (e) {
      setErro((e as Error).message);
    }
  };

  return (
    <section aria-labelledby="titulo-comparar">
      <h2 id="titulo-comparar">Comparar cenários</h2>
      <p className="lead">
        Cada cálculo desta sessão fica aqui, só na memória do navegador. Escolha dois para ver o que mudou na entrada e no imposto.
      </p>
      <div className="campo-linha">
        <label htmlFor={ids.arquivo}>Abrir recibos salvos (.json)</label>
        <input id={ids.arquivo} type="file" accept=".json,application/json" multiple onChange={(e) => abrir(e.target.files)} />
      </div>
      {erro && <Mensagem tipo="erro">{erro}</Mensagem>}

      {historico.length === 0 && <p className="dica">Nenhum cálculo ainda. Faça um na tela Simular ou abra um recibo salvo.</p>}
      {historico.length > 0 && (
        <ol className="historico">
          {historico.map((r, i) => (
            <li key={`${r.hash}-${i}`}>
              <span>{rotulo(r, i)}</span>
              <Reproduzir recibo={r} />
            </li>
          ))}
        </ol>
      )}

      {historico.length >= 2 && (
        <div className="filtros">
          <div className="campo-linha">
            <label htmlFor={ids.a}>Cenário A</label>
            <select id={ids.a} value={a} onChange={(e) => setA(Number(e.target.value))}>
              {historico.map((r, i) => (
                <option key={i} value={i}>
                  {rotulo(r, i)}
                </option>
              ))}
            </select>
          </div>
          <div className="campo-linha">
            <label htmlFor={ids.b}>Cenário B</label>
            <select id={ids.b} value={b} onChange={(e) => setB(Number(e.target.value))}>
              {historico.map((r, i) => (
                <option key={i} value={i}>
                  {rotulo(r, i)}
                </option>
              ))}
            </select>
          </div>
          <button type="button" className="primario" onClick={comparar} disabled={a === b}>
            Comparar
          </button>
        </div>
      )}

      {dif && (
        <div className="cartao">
          <h3>O que mudou na entrada</h3>
          {dif.entrada.length === 0 ? (
            <p>Nada: as entradas são iguais.</p>
          ) : (
            <ul>
              {dif.entrada.map((d) => (
                <li key={d.campo}>
                  <code>{d.campo}</code>: {JSON.stringify(d.a)} → {JSON.stringify(d.b)}
                </li>
              ))}
            </ul>
          )}
          <h3>Diferença nos tributos (B − A)</h3>
          <Rolagem rotulo="Diferença nos tributos">
            <table>
              <thead>
                <tr>
                  <th scope="col">Tributo</th>
                  <th scope="col">A</th>
                  <th scope="col">B</th>
                  <th scope="col">Diferença</th>
                </tr>
              </thead>
              <tbody>
                {dif.tributos.map((t) => (
                  <tr key={t.tributo}>
                    <th scope="row">{t.tributo}</th>
                    <td className="num">{t.a === null ? '–' : brl(t.a)}</td>
                    <td className="num">{t.b === null ? '–' : brl(t.b)}</td>
                    <td className="num">{sinal(t.diferenca)}</td>
                  </tr>
                ))}
                <tr className="total">
                  <th scope="row">Total</th>
                  <td className="num">{dif.total.a === null ? '–' : brl(dif.total.a)}</td>
                  <td className="num">{dif.total.b === null ? '–' : brl(dif.total.b)}</td>
                  <td className="num">{sinal(dif.total.diferenca)}</td>
                </tr>
              </tbody>
            </table>
          </Rolagem>
        </div>
      )}
    </section>
  );
}
