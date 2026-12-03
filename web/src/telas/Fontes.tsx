import { useContext } from 'react';
import { PacoteContexto, Rolagem } from '../componentes/comum';
import { dataBr } from '../formato';
import type { Fonte } from '../tipos';

const VERIFICACAO: Record<Fonte['verificacao'], string> = {
  lida: 'Lida (trechos citados conferidos no texto)',
  executada: 'Executada localmente',
  localizada: 'Localizada, não lida na íntegra',
};

export default function Fontes() {
  const pacote = useContext(PacoteContexto);
  if (!pacote) return <p className="dica">Carregando o pacote de dados…</p>;
  return (
    <section aria-labelledby="titulo-fontes">
      <h2 id="titulo-fontes">Fontes e limites</h2>
      <p className="lead">
        Pacote de dados <strong>{pacote.versao}</strong>, gerado em {dataBr(pacote.gerado_em)}. Checksum sha256{' '}
        <code className="hash">{pacote.sha256}</code>. Se um arquivo do pacote mudar sem novo selo, a API não sobe.
      </p>

      <h3>Fontes consultadas</h3>
      <Rolagem rotulo="Fontes consultadas">
        <table>
          <thead>
            <tr>
              <th scope="col">Fonte</th>
              <th scope="col">Órgão</th>
              <th scope="col">Como foi verificada</th>
              <th scope="col">Consultada em</th>
            </tr>
          </thead>
          <tbody>
            {pacote.fontes.map((f) => (
              <tr key={f.id}>
                <th scope="row">
                  <a href={f.url} target="_blank" rel="noreferrer">
                    {f.titulo}
                  </a>
                  {f.observacao && <small className="bloco">{f.observacao}</small>}
                </th>
                <td>{f.orgao}</td>
                <td>{VERIFICACAO[f.verificacao]}</td>
                <td>{dataBr(f.consultado_em)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Rolagem>

      <h3>Marcos de vigência usados</h3>
      <ul>
        {pacote.marcos.map((m) => (
          <li key={m.id}>
            <strong>
              {dataBr(m.inicio)} a {dataBr(m.fim)}:
            </strong>{' '}
            {m.texto} <span className="fonte">LC 214, {m.dispositivo}</span>
          </li>
        ))}
      </ul>

      <h3>Fora desta versão</h3>
      <ul>
        {pacote.fora_do_mvp.map((l) => (
          <li key={l.id}>
            <strong>{l.titulo}</strong> ({l.fase}): {l.motivo}
          </li>
        ))}
      </ul>
    </section>
  );
}
