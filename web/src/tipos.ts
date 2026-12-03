// Tipos da API da Trilha Fiscal (espelham o que o back-end devolve).

export type Status = 'coberto' | 'parcial' | 'pendente-fonte' | 'fora-escopo';

export interface Local {
  uf: string | null;
  municipio: number | null;
}

export interface Operacao {
  data: string | null;
  regime: 'regular' | 'simples-nacional' | null;
  natureza: 'bem' | 'servico' | null;
  categoria_servico: string | null;
  situacao_local: string | null;
  presencial: boolean | null;
  destinatario: 'contribuinte' | 'consumidor-final' | null;
  descricao: string | null;
  ncm: string | null;
  nbs: string | null;
  cst: string | null;
  cclasstrib: string | null;
  valor: string | null;
  origem: Local;
  destino: Local;
  prestacao: Local;
  documento: string | null;
  aliquotas: { cbs: string; ibs_uf: string; ibs_mun: string } | null;
  tributos_atuais: TributosAtuais | null;
}

/** ICMS, ISS, PIS e Cofins destacados: na transição saem da base do IBS e da CBS. */
export interface TributosAtuais {
  icms: string;
  pis: string;
  cofins: string;
  iss: string;
}

export interface Pergunta {
  campo: string;
  texto: string;
  motivo: string;
  opcoes: { valor: string; rotulo: string; dispositivo?: string }[];
}

export interface Impedimento {
  codigo: string;
  texto: string;
  fontes: string[];
}

export interface CelulaCobertura {
  status: Status;
  motivo: string;
  fontes: string[];
  nivel: 'municipio' | 'uf' | 'geral' | 'nenhuma';
}

export interface Avaliacao {
  perguntas: Pergunta[];
  impedimentos: Impedimento[];
  avisos: string[];
  hipoteses: string[];
  documentos_sugeridos: { documento: string; nome: string; texto: string; cobertura: Record<string, CelulaCobertura> }[];
  documento: string | null;
  cobertura_documento: Record<string, CelulaCobertura>;
  local_operacao: { regra: string; texto: string; dispositivo: string; fonte: string; papel: string; local: Local } | null;
  marcos: { id: string; texto: string; dispositivo: string }[];
  tipo_resultado: 'oficial' | 'simulacao';
  pronta: boolean;
}

export interface TributoResultado {
  base: string;
  aliquota: string;
  reducao: string | null;
  aliquota_efetiva: string;
  valor: string;
  memoria: string;
}

export interface Checagem {
  id: string;
  descricao: string;
  esperado: string;
  obtido: string;
  ok: boolean;
}

export interface Recibo {
  status: 'calculado' | 'simulado' | 'incompleta' | 'barrada' | 'erro-de-entrada' | 'nao-implementado' | 'falha-tecnica';
  criado_em: string;
  entrada: Operacao;
  avaliacao: Avaliacao;
  requisicao_oficial: Record<string, unknown> | null;
  resposta_oficial: Record<string, unknown> | null;
  requisicao_base?: Record<string, unknown> | null;
  resposta_base?: Record<string, unknown> | null;
  resultado: {
    estado: string;
    origem: string;
    tributos: Record<string, TributoResultado>;
    total: string | null;
    erros: { code: string; title: string; detail: string }[];
    cst: string | null;
    cclasstrib: string | null;
  } | null;
  conferencia: { ok: boolean; checagens: Checagem[] } | null;
  explicacao: {
    negocio: { rotulo: string; manchete: string; frases: string[]; total: string; base: string };
    tecnico: {
      codigos: Record<string, string>;
      etapas: { passo: string; formula: string; resultado: string; fonte: string }[];
      memoria_oficial: Record<string, string>;
      campos_xml: { tag: string; valor: string }[];
    };
    sensibilidade: { parametro: string; efeito: string; fonte: string }[];
  } | null;
  versoes: {
    calculadora: { versaoApp: string; versaoDb: string; imagem: string } | null;
    pacote: { versao: string; gerado_em: string; sha256: string };
    trilha: string;
  };
  hipoteses: string[];
  limites: { id: string; titulo: string; motivo: string; fase: string }[];
  aviso_legal: string;
  hash: string;
}

export interface Fonte {
  id: string;
  titulo: string;
  orgao: string;
  tipo: string;
  url: string;
  consultado_em: string;
  verificacao: 'lida' | 'executada' | 'localizada';
  observacao?: string;
  versao?: string;
  url_canonica?: string;
}

export interface DadosPacote {
  versao: string;
  gerado_em: string;
  sha256: string;
  fontes: Fonte[];
  fora_do_mvp: { id: string; titulo: string; motivo: string; fase: string; fontes: string[] }[];
  legenda_status: Record<Status, string>;
  aspectos: Record<string, string>;
  marcos: { id: string; inicio: string; fim: string; texto: string; dispositivo: string }[];
}

export interface LinhaMatriz {
  documento: string;
  nome: string;
  aspectos: Record<string, CelulaCobertura>;
}

export interface Classificacao {
  codigo: string;
  cst: string;
  descricao: string;
  tratamento: string;
  nomenclatura: string;
  reducao: number;
  documentos: string[];
}

export interface Saude {
  trilha: string;
  pacote: { versao: string; gerado_em: string; sha256: string };
  calculadora_no_ar: boolean;
  calculadora?: { versaoApp: string; versaoDb: string; dataVersaoDb: string };
  mensagem?: string;
}

export interface Documento {
  id: string;
  nome: string;
  titulo: string;
  modelo: string;
  codigo_oficial: string | null;
}

export interface Municipio {
  codigo: number;
  nome: string;
}

export interface Diferencas {
  entrada: { campo: string; a: unknown; b: unknown }[];
  tributos: { tributo: string; a: string | null; b: string | null; diferenca: string | null }[];
  total: { a: string | null; b: string | null; diferenca: string | null };
}
