export default function Sobre() {
  return (
    <section aria-labelledby="titulo-sobre" className="texto">
      <h2 id="titulo-sobre">Sobre a Trilha Fiscal</h2>
      <p className="lead">
        Uma ferramenta educacional que leva uma operação comercial, passo a passo, até o IBS e a CBS que vão na nota, explicando cada regra
        com a fonte e a vigência.
      </p>

      <h3>O que ela faz</h3>
      <ul>
        <li>Pergunta só o necessário e não conclui sem dados: enquanto falta resposta, não há cálculo.</li>
        <li>Aplica o local da operação (LC 214, art. 11) e sugere o documento fiscal, sempre citando o dispositivo.</li>
        <li>
          Calcula com o <strong>componente oficial da Receita Federal</strong> (calculadora de tributos, regime geral), rodando na sua máquina em
          Docker, e confere a resposta com um recálculo independente.
        </li>
        <li>Explica o resultado em duas visões: negócio (em reais e frases) e técnica (códigos, memória de cálculo, campos do XML).</li>
        <li>Gera um recibo com as versões usadas e um hash, para reproduzir o mesmo cálculo depois.</li>
      </ul>

      <h3>O que ela não é</h3>
      <ul>
        <li>Não é ferramenta oficial e não tem vínculo com a Receita Federal, o Comitê Gestor do IBS, estados ou municípios.</li>
        <li>Não garante conformidade fiscal e não substitui a leitura da legislação nem a orientação de um profissional.</li>
        <li>Não trata Simples Nacional, Imposto Seletivo, créditos, split payment nem regimes específicos (veja Fontes e limites).</li>
      </ul>

      <h3>Privacidade</h3>
      <ul>
        <li>A API não guarda operações, recibos nem arquivos. O recibo só existe se você baixar.</li>
        <li>O XML que você abre é lido no navegador. Ele só sai dali se você pedir a validação no componente local.</li>
        <li>Os exemplos usam dados inventados. Não use dados reais de clientes em repositórios ou lugares públicos.</li>
      </ul>
    </section>
  );
}
