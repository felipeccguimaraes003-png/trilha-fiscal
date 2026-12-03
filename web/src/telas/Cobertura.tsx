import { useContext, useEffect, useId, useState } from 'react';
import { api } from '../api';
import { FontesCitadas, Mensagem, PacoteContexto, Rolagem, Selo } from '../componentes/comum';
import { dataBr, ROTULO_ASPECTO } from '../formato';
import type { CelulaCobertura, LinhaMatriz, Municipio, Status } from '../tipos';

const NIVEL: Record<CelulaCobertura['nivel'], string> = {
  municipio: 'regra do município',
  uf: 'regra da UF',
  geral: 'regra geral (vale para todo o país)',
  nenhuma: 'nenhuma regra no pacote',
};

export default function Cobertura() {
  const pacote = useContext(PacoteContexto);
  const [uf, setUf] = useState('');
  const [municipio, setMunicipio] = useState('');
  const [data, setData] = useState('');
  const [ufs, setUfs] = useState<{ sigla: string; nome: string }[]>([]);
  const [municipios, setMunicipios] = useState<Municipio[]>([]);
  const [matriz, setMatriz] = useState<{ data: string; matriz: LinhaMatriz[] } | null>(null);
  const [selecionada, setSelecionada] = useState<{ linha: LinhaMatriz; aspecto: string } | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const ids = { uf: useId(), mun: useId(), data: useId() };

  useEffect(() => {
    api.ufs().then((l) => setUfs([...l].sort((a, b) => a.sigla.localeCompare(b.sigla)))).catch(() => setUfs([]));
  }, []);
  useEffect(() => {
    setMunicipios([]);
    if (uf) api.municipios(uf).then(setMunicipios).catch(() => setMunicipios([]));
  }, [uf]);
  useEffect(() => {
    api
      .cobertura(uf, municipio, data)
      .then((m) => (setMatriz(m), setErro(null)))
      .catch((e) => setErro(e.message));
    setSelecionada(null);
  }, [uf, municipio, data]);

  const aspectos = matriz?.matriz[0] ? Object.keys(matriz.matriz[0].aspectos) : [];
  const nomeMun = municipios.find((m) => String(m.codigo) === municipio)?.nome;
  const contagem = matriz?.matriz
    .flatMap((l) => Object.values(l.aspectos))
    .reduce<Record<string, number>>((acc, c) => ({ ...acc, [c.status]: (acc[c.status] ?? 0) + 1 }), {});

  return (
    <section aria-labelledby="titulo-cobertura">
      <h2 id="titulo-cobertura">Cobertura por documento, UF e município</h2>
      <p className="lead">
        O que a Trilha trata em cada documento fiscal. Quando falta fonte oficial lida, a célula fica <strong>pendente de fonte</strong>: a
        Trilha não inventa regra local.
      </p>

      <div className="filtros">
        <div className="campo-linha">
          <label htmlFor={ids.uf}>UF</label>
          <select id={ids.uf} value={uf} onChange={(e) => (setUf(e.target.value), setMunicipio(''))}>
            <option value="">Todas (regra geral)</option>
            {ufs.map((u) => (
              <option key={u.sigla} value={u.sigla}>
                {u.sigla} · {u.nome}
              </option>
            ))}
          </select>
        </div>
        <div className="campo-linha">
          <label htmlFor={ids.mun}>Município</label>
          <select id={ids.mun} value={municipio} disabled={!uf} onChange={(e) => setMunicipio(e.target.value)}>
            <option value="">{uf ? 'Todos da UF' : 'Escolha a UF antes'}</option>
            {municipios.map((m) => (
              <option key={m.codigo} value={m.codigo}>
                {m.nome}
              </option>
            ))}
          </select>
        </div>
        <div className="campo-linha">
          <label htmlFor={ids.data}>Data</label>
          <input id={ids.data} type="date" value={data} onChange={(e) => setData(e.target.value)} />
        </div>
        <button type="button" className="secundario" onClick={() => (setUf('GO'), setMunicipio('5208707'))}>
          Piloto: Goiânia/GO
        </button>
      </div>

      {erro && <Mensagem tipo="erro">{erro}</Mensagem>}

      {matriz && (
        <>
          <p className="resumo-contagem" aria-live="polite">
            {Object.entries(contagem ?? {}).map(([s, n]) => (
              <span key={s}>
                <Selo status={s as Status} /> {n}
              </span>
            ))}
          </p>
          <Rolagem rotulo="Matriz de cobertura">
            <table className="matriz">
              <caption>
                Cobertura em {dataBr(matriz.data)}
                {uf ? ` · ${uf}` : ' · regra geral'}
                {nomeMun ? ` · ${nomeMun}` : ''}
              </caption>
              <thead>
                <tr>
                  <th scope="col">Documento</th>
                  {aspectos.map((a) => (
                    <th key={a} scope="col">
                      {ROTULO_ASPECTO[a] ?? a}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {matriz.matriz.map((linha) => (
                  <tr key={linha.documento}>
                    <th scope="row">{linha.nome}</th>
                    {aspectos.map((a) => {
                      const c = linha.aspectos[a];
                      const ativa = selecionada?.linha.documento === linha.documento && selecionada.aspecto === a;
                      return (
                        <td key={a}>
                          <button
                            type="button"
                            className={`celula${ativa ? ' ativa' : ''}`}
                            aria-pressed={ativa}
                            aria-label={`${linha.nome}, ${ROTULO_ASPECTO[a] ?? a}: ${c.status}. Ver motivo`}
                            onClick={() => setSelecionada({ linha, aspecto: a })}
                          >
                            <Selo status={c.status} />
                          </button>
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </Rolagem>
          <div aria-live="polite">
            {selecionada && (
              <div className="cartao detalhe">
                <h3>
                  {selecionada.linha.nome} · {ROTULO_ASPECTO[selecionada.aspecto] ?? selecionada.aspecto}
                </h3>
                <Selo status={selecionada.linha.aspectos[selecionada.aspecto].status} />
                <p>{selecionada.linha.aspectos[selecionada.aspecto].motivo}</p>
                <p className="dica">Origem: {NIVEL[selecionada.linha.aspectos[selecionada.aspecto].nivel]}.</p>
                <p>
                  <FontesCitadas ids={selecionada.linha.aspectos[selecionada.aspecto].fontes} />
                </p>
              </div>
            )}
          </div>
        </>
      )}

      {pacote && (
        <section>
          <h3>Legenda</h3>
          <dl className="legenda">
            {(Object.entries(pacote.legenda_status) as [Status, string][]).map(([s, texto]) => (
              <div key={s}>
                <dt>
                  <Selo status={s} />
                </dt>
                <dd>{texto}</dd>
              </div>
            ))}
          </dl>
        </section>
      )}
    </section>
  );
}
