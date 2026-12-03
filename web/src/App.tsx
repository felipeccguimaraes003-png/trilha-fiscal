import { useEffect, useState } from 'react';
import { api } from './api';
import { PacoteContexto } from './componentes/comum';
import { FaixaMarcos, MarcaLosango } from './componentes/Ilustracoes';
import Cobertura from './telas/Cobertura';
import Comparar from './telas/Comparar';
import Fontes from './telas/Fontes';
import Simular from './telas/Simular';
import Sobre from './telas/Sobre';
import type { DadosPacote, Recibo, Saude } from './tipos';

const TELAS = [
  { id: 'simular', rotulo: 'Simular' },
  { id: 'comparar', rotulo: 'Comparar cenários' },
  { id: 'cobertura', rotulo: 'Cobertura' },
  { id: 'fontes', rotulo: 'Fontes e limites' },
  { id: 'sobre', rotulo: 'Sobre' },
] as const;
type Tela = (typeof TELAS)[number]['id'];

const telaDoEndereco = (): Tela | null => {
  const id = window.location.hash.replace('#/', '');
  return TELAS.some((t) => t.id === id) ? (id as Tela) : null;
};

export default function App() {
  const [tela, setTela] = useState<Tela>(() => telaDoEndereco() ?? 'simular');
  const [saude, setSaude] = useState<Saude | null>(null);
  const [erroSaude, setErroSaude] = useState<string | null>(null);
  const [pacote, setPacote] = useState<DadosPacote | null>(null);
  const [historico, setHistorico] = useState<Recibo[]>([]);

  useEffect(() => {
    api.saude().then(setSaude).catch((e) => setErroSaude(e.message));
    api.pacote().then(setPacote).catch(() => setPacote(null));
    const aoMudar = () => {
      const t = telaDoEndereco();
      if (t) setTela(t);
    };
    window.addEventListener('hashchange', aoMudar);
    return () => window.removeEventListener('hashchange', aoMudar);
  }, []);

  const ir = (t: Tela) => {
    window.history.replaceState(null, '', `#/${t}`);
    setTela(t);
    document.getElementById('conteudo')?.focus();
  };
  const guardar = (r: Recibo) => setHistorico((h) => [...h, r]);

  return (
    <PacoteContexto.Provider value={pacote}>
      <a className="pular" href="#conteudo" onClick={(e) => (e.preventDefault(), document.getElementById('conteudo')?.focus())}>
        Pular para o conteúdo
      </a>
      <header className="topo">
        <div className="marca">
          <MarcaLosango />
          <div>
            <h1>Trilha Fiscal</h1>
            <p>da operação à nota · IBS e CBS explicados</p>
          </div>
        </div>
        <StatusCalculadora saude={saude} erro={erroSaude} />
      </header>
      <nav className="navegacao" aria-label="Telas">
        {TELAS.map((t) => (
          <button key={t.id} type="button" aria-current={tela === t.id ? 'page' : undefined} onClick={() => ir(t.id)}>
            {t.rotulo}
            {t.id === 'comparar' && historico.length > 0 && <span className="contador"> {historico.length}</span>}
          </button>
        ))}
      </nav>
      <main id="conteudo" tabIndex={-1}>
        {/* As telas ficam montadas para não perder o que foi preenchido ao trocar de aba. */}
        <div hidden={tela !== 'simular'}>
          <Simular onRecibo={guardar} />
        </div>
        <div hidden={tela !== 'comparar'}>
          <Comparar historico={historico} onAbrir={guardar} />
        </div>
        <div hidden={tela !== 'cobertura'}>{tela === 'cobertura' && <Cobertura />}</div>
        <div hidden={tela !== 'fontes'}>{tela === 'fontes' && <Fontes />}</div>
        <div hidden={tela !== 'sobre'}>{tela === 'sobre' && <Sobre />}</div>
      </main>
      <footer className="rodape">
        <FaixaMarcos quantos={9} />
        <p className="aviso">
          Ferramenta educacional, sem vínculo com a Receita Federal ou qualquer órgão público. Não garante conformidade fiscal nem substitui
          orientação profissional.
        </p>
        {pacote && (
          <p className="versao">
            Pacote de dados {pacote.versao} · Trilha {saude?.trilha ?? ''}
          </p>
        )}
        <p className="palavra-rodape" aria-hidden="true">
          Da operação à nota
        </p>
      </footer>
    </PacoteContexto.Provider>
  );
}

function StatusCalculadora({ saude, erro }: { saude: Saude | null; erro: string | null }) {
  if (erro) return <p className="status status-fora" role="status">API fora do ar: {erro}</p>;
  if (!saude) return <p className="status" role="status">Verificando a calculadora…</p>;
  if (!saude.calculadora_no_ar) {
    return (
      <p className="status status-fora" role="status">
        Calculadora oficial fora do ar. {saude.mensagem}
      </p>
    );
  }
  return (
    <p className="status status-ok" role="status">
      <span className="pulso" aria-hidden="true" /> Calculadora oficial {saude.calculadora?.versaoApp} · base {saude.calculadora?.versaoDb} no ar
    </p>
  );
}
