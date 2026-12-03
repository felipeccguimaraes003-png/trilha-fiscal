// Ilustrações originais da Trilha Fiscal, em SVG: gravura monocromática (hachura) dentro do losango.
// Não reproduzem bandeira, brasão nem marca de órgão público: o losango é só a forma.
import { useId } from 'react';

const AMARELO = 'var(--amarelo)';
const VERDE = 'var(--verde)';
const AZUL = 'var(--azul)';
const PRETO = 'var(--preto)';
const PAPEL = 'var(--papel)';

/** Marca: losango amarelo com a trilha (linha tracejada que sobe até um marco). */
export function MarcaLosango({ tamanho = 44 }: { tamanho?: number }) {
  return (
    <svg width={tamanho} height={tamanho} viewBox="0 0 48 48" aria-hidden="true" focusable="false" className="marca-losango">
      <polygon points="24,2 46,24 24,46 2,24" fill={AMARELO} stroke={PRETO} strokeWidth="2.5" />
      <path d="M11 30 L19 24 L25 28 L35 17" fill="none" stroke={PRETO} strokeWidth="3" strokeLinecap="square" strokeLinejoin="miter" />
      <polygon points="35,12 40,17 35,22 30,17" fill={VERDE} stroke={PRETO} strokeWidth="2" />
    </svg>
  );
}

/** Ilustração principal: serra em gravura verde dentro do losango, ondas azuis atrás e a nota no alto da trilha. */
export function HeroTrilha() {
  const id = useId().replace(/:/g, '');
  const hachura = `h-${id}`;
  const hachuraFina = `hf-${id}`;
  const recorte = `r-${id}`;
  const ondas = Array.from({ length: 11 }, (_, i) => 250 + i * 15);
  return (
    <svg viewBox="0 0 560 440" className="hero-ilustracao" aria-hidden="true" focusable="false">
      <defs>
        <pattern id={hachura} width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(-35)">
          <rect width="7" height="7" fill={AMARELO} />
          <line x1="0" y1="0" x2="0" y2="7" stroke={VERDE} strokeWidth="4.2" />
        </pattern>
        <pattern id={hachuraFina} width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(20)">
          <rect width="5" height="5" fill={AMARELO} />
          <line x1="0" y1="0" x2="0" y2="5" stroke={VERDE} strokeWidth="1.6" />
        </pattern>
        <clipPath id={recorte}>
          <polygon points="280,22 520,232 280,420 40,232" />
        </clipPath>
      </defs>

      {/* ondas em gravura azul, atrás do losango */}
      <g fill="none" stroke={AZUL} strokeWidth="3.2" strokeLinecap="round">
        {ondas.map((y, i) => (
          <path
            key={y}
            d={`M0 ${y} C 60 ${y - 14 - (i % 3) * 4}, 120 ${y + 14}, 180 ${y} S 300 ${y - 16}, 360 ${y} S 480 ${y + 14}, 560 ${y - 4}`}
            opacity={1 - i * 0.045}
          />
        ))}
        <path d="M455 214 c 18 -30 52 -34 70 -12 c -22 -6 -40 4 -44 22 c 18 -10 36 -6 44 8" strokeWidth="2.6" />
        <path d="M30 220 c 20 -24 50 -24 64 -4 c -18 -4 -32 4 -36 18" strokeWidth="2.6" />
      </g>

      {/* losango */}
      <polygon points="280,22 520,232 280,420 40,232" fill={AMARELO} />
      <g clipPath={`url(#${recorte})`}>
        {/* serra ao fundo, em hachura fina */}
        <path d="M40 300 L120 210 L165 236 L230 150 L270 190 L330 112 L392 186 L430 160 L520 260 L520 440 L40 440 Z" fill={`url(#${hachuraFina})`} />
        <path d="M120 210 L165 236 L230 150 L270 190 L330 112 L392 186 L430 160" fill="none" stroke={VERDE} strokeWidth="3" strokeLinejoin="round" />
        {/* morros da frente, em hachura grossa */}
        <path d="M40 330 C 120 270, 180 300, 240 286 C 300 272, 340 300, 400 288 C 450 278, 490 300, 520 296 L520 440 L40 440 Z" fill={`url(#${hachura})`} />
        {/* mata: copas em gravura */}
        {[[96, 318], [140, 300], [206, 306], [356, 304], [420, 296], [470, 312]].map(([x, y]) => (
          <g key={`${x}-${y}`} fill={VERDE}>
            <circle cx={x} cy={y} r="14" />
            <circle cx={x + 12} cy={y + 6} r="11" />
            <circle cx={x - 11} cy={y + 7} r="10" />
            <rect x={x - 1.5} y={y + 12} width="3" height="16" />
          </g>
        ))}
        {/* trilha tracejada até a nota, com marcos em losango */}
        <path d="M150 412 C 190 372, 170 350, 230 336 S 300 318, 290 268" fill="none" stroke={PRETO} strokeWidth="4" strokeDasharray="10 8" />
        {[[150, 404], [222, 338], [288, 276]].map(([x, y]) => (
          <polygon key={`${x}`} points={`${x},${y - 9} ${x + 9},${y} ${x},${y + 9} ${x - 9},${y}`} fill={PRETO} />
        ))}
      </g>

      {/* a nota fiscal, no alto da trilha */}
      <g transform="translate(262 120) rotate(6)">
        <path d="M0 0 H92 V128 l-9.2 -8 -9.2 8 -9.2 -8 -9.2 8 -9.2 -8 -9.2 8 -9.2 -8 -9.2 8 -9.2 -8 -9.2 8 Z" fill={PAPEL} stroke={PRETO} strokeWidth="3" />
        <rect x="10" y="12" width="50" height="9" fill={PRETO} />
        {[34, 46, 58, 70].map((y, i) => (
          <line key={y} x1="10" x2={i % 2 ? 66 : 82} y1={y} y2={y} stroke={PRETO} strokeWidth="3" />
        ))}
        <rect x="10" y="84" width="72" height="22" fill={VERDE} stroke={PRETO} strokeWidth="2.5" />
        <path d="M16 96 l7 6 l12 -13" fill="none" stroke={PRETO} strokeWidth="3.2" strokeLinecap="square" />
        <line x1="42" x2="74" y1="95" y2="95" stroke={PRETO} strokeWidth="3" />
      </g>

      {/* contorno do losango por cima de tudo */}
      <polygon points="280,22 520,232 280,420 40,232" fill="none" stroke={PRETO} strokeWidth="4" />
    </svg>
  );
}

type Pictograma = 'notebook' | 'escola' | 'balcao' | 'calendario' | 'nota' | 'zero';

/** Pictogramas monocromáticos dos exemplos, num traço só (a cor vem de currentColor). */
export function Pictograma({ nome }: { nome: Pictograma }) {
  const comum = { fill: 'none', stroke: 'currentColor', strokeWidth: 3.5, strokeLinejoin: 'miter' as const, strokeLinecap: 'square' as const };
  return (
    <svg viewBox="0 0 64 64" width="56" height="56" aria-hidden="true" focusable="false" className="pictograma">
      <polygon points="32,2 62,32 32,62 2,32" fill="none" stroke="currentColor" strokeWidth="2" opacity="0.35" />
      {nome === 'notebook' && (
        <g {...comum}>
          <rect x="17" y="19" width="30" height="20" />
          <path d="M11 45 H53 L49 39 H15 Z" />
          <line x1="22" y1="25" x2="34" y2="25" />
        </g>
      )}
      {nome === 'escola' && (
        <g {...comum}>
          <path d="M12 26 L32 17 L52 26 L32 35 Z" />
          <path d="M20 30 V40 C 26 45, 38 45, 44 40 V30" />
          <line x1="52" y1="26" x2="52" y2="38" />
        </g>
      )}
      {nome === 'balcao' && (
        <g {...comum}>
          <path d="M18 24 H46 L43 48 H21 Z" />
          <path d="M25 24 V20 C 25 13, 39 13, 39 20 V24" />
        </g>
      )}
      {nome === 'calendario' && (
        <g {...comum}>
          <rect x="15" y="18" width="34" height="30" />
          <line x1="15" y1="27" x2="49" y2="27" />
          <line x1="23" y1="14" x2="23" y2="21" />
          <line x1="41" y1="14" x2="41" y2="21" />
          <path d="M24 34 H30 V42 H24" />
          <path d="M35 34 H41 L36 42" />
        </g>
      )}
      {nome === 'nota' && (
        <g {...comum}>
          <path d="M20 13 H44 V51 L40 48 L36 51 L32 48 L28 51 L24 48 L20 51 Z" />
          <line x1="26" y1="22" x2="38" y2="22" />
          <path d="M25 35 L30 40 L39 30" />
        </g>
      )}
      {nome === 'zero' && (
        <g {...comum}>
          <path d="M20 44 L28 34 L35 39 L45 22" />
          <polygon points="45,16 50,21 45,26 40,21" fill="currentColor" />
        </g>
      )}
    </svg>
  );
}

/** Faixa decorativa de losangos (marcos da trilha), usada como divisor. */
export function FaixaMarcos({ quantos = 7 }: { quantos?: number }) {
  return (
    <svg viewBox={`0 0 ${quantos * 28} 20`} className="faixa-marcos" aria-hidden="true" focusable="false" preserveAspectRatio="xMinYMid meet">
      {Array.from({ length: quantos }, (_, i) => (
        <polygon key={i} points={`${i * 28 + 10},1 ${i * 28 + 19},10 ${i * 28 + 10},19 ${i * 28 + 1},10`} fill={[AMARELO, VERDE, AZUL][i % 3]} stroke={PRETO} strokeWidth="1.5" />
      ))}
    </svg>
  );
}
