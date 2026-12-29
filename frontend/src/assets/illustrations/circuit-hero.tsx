import type { SVGProps } from 'react';

/**
 * CIRCUIT hero illustration - editorial industrial artwork.
 *
 * Coastal port gantry, cement silos, refinery tower, elevated conveyor bridge,
 * pipelines and vegetation. Rendered in the CIRCUIT pastel palette (sage,
 * cyan, terracotta, dusty blue) over a warm white background, with ink
 * engraving strokes for technical precision.
 */
export function CircuitHero(props: SVGProps<SVGSVGElement>) {
  const ink = '#1E2224';
  const cream = '#FBF7EF';
  const sage = '#B9D58F';
  const sageDark = '#6A863E';
  const cyan = '#A9DDE0';
  const terracotta = '#E6B49B';
  const dustyBlue = '#B8C9E8';

  return (
    <svg
      viewBox="0 0 520 340"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      aria-label="Coastal industrial port, cement silos, conveyor bridge and pipelines"
      {...props}
    >
      {/* Large dusty-blue half-circle behind hero artwork */}
      <path d="M80 280 A180 180 0 0 1 440 280 Z" fill={dustyBlue} />

      {/* Subtle contour horizon */}
      <path
        d="M20 280 H500"
        stroke={ink}
        strokeWidth="2"
      />
      <path
        d="M36 292 C110 288 180 296 260 292 C340 288 410 296 484 292"
        stroke={sageDark}
        strokeOpacity="0.35"
        strokeWidth="1.25"
      />

      {/* Flying birds */}
      <path d="M138 118 Q144 111 150 118 Q156 111 162 118" stroke={ink} strokeWidth="1.8" strokeLinecap="round" />
      <path d="M174 96 Q179 90 184 96 Q189 90 194 96" stroke={ink} strokeWidth="1.6" strokeLinecap="round" />
      <path d="M358 106 Q364 99 370 106 Q376 99 382 106" stroke={ink} strokeWidth="1.8" strokeLinecap="round" />

      {/* Cement plant silos (left-center) */}
      <rect x="132" y="148" width="32" height="132" fill={cream} stroke={ink} strokeWidth="2.2" />
      <rect x="164" y="132" width="34" height="148" fill={sage} stroke={ink} strokeWidth="2.2" />
      <rect x="198" y="156" width="28" height="124" fill={cream} stroke={ink} strokeWidth="2.2" />
      {/* Silo ribs & hatches */}
      <line x1="132" y1="176" x2="164" y2="176" stroke={ink} strokeWidth="1.5" />
      <line x1="132" y1="210" x2="164" y2="210" stroke={ink} strokeWidth="1.5" />
      <line x1="164" y1="164" x2="198" y2="164" stroke={cream} strokeWidth="1.5" />
      <line x1="164" y1="196" x2="198" y2="196" stroke={cream} strokeWidth="1.5" />
      <line x1="198" y1="184" x2="226" y2="184" stroke={ink} strokeWidth="1.5" />
      <line x1="164" y1="148" x2="164" y2="280" stroke={sageDark} strokeWidth="1" />

      {/* Refinery distillation stack & flare (terracotta tower) */}
      <rect x="248" y="102" width="14" height="178" fill={terracotta} stroke={ink} />
      <rect x="244" y="122" width="22" height="8" fill={cream} stroke={ink} strokeWidth="1.8" />
      <rect x="244" y="160" width="22" height="8" fill={cream} stroke={ink} strokeWidth="1.8" />
      <rect x="272" y="142" width="18" height="138" fill={cream} stroke={ink} strokeWidth="2.2" />
      <line x1="272" y1="172" x2="290" y2="172" stroke={ink} strokeWidth="1.5" />
      <line x1="272" y1="204" x2="290" y2="204" stroke={ink} strokeWidth="1.5" />

      {/* Elevated conveyor truss bridge (dusty blue) */}
      <path d="M196 206 L342 152 L342 164 L196 218 Z" fill={dustyBlue} stroke={ink} strokeWidth="2" />
      <line x1="220" y1="197" x2="220" y2="209" stroke={ink} strokeWidth="1.5" />
      <line x1="248" y1="187" x2="248" y2="199" stroke={ink} strokeWidth="1.5" />
      <line x1="276" y1="177" x2="276" y2="189" stroke={ink} strokeWidth="1.5" />
      <line x1="304" y1="167" x2="304" y2="179" stroke={ink} strokeWidth="1.5" />

      {/* Port gantry crane (right) */}
      <path d="M352 280 L364 118 L390 118 L402 280" stroke={ink} strokeWidth="2.4" fill="none" />
      <line x1="316" y1="128" x2="438" y2="110" stroke={ink} strokeWidth="3" />
      <line x1="364" y1="118" x2="438" y2="110" stroke={ink} strokeWidth="1.5" />
      <line x1="364" y1="118" x2="316" y2="128" stroke={ink} strokeWidth="1.5" />
      <line x1="358" y1="196" x2="396" y2="196" stroke={ink} strokeWidth="2" />
      {/* Crane cable & container */}
      <line x1="418" y1="113" x2="418" y2="184" stroke={ink} strokeWidth="1.6" />
      <rect x="404" y="184" width="28" height="16" fill={terracotta} stroke={ink} strokeWidth="1" />
      <rect x="422" y="113" width="10" height="10" fill={cyan} stroke={ink} strokeWidth="1" />

      {/* Foreground pipelines */}
      <path d="M52 252 H132" stroke={ink} strokeWidth="3" />
      <path d="M62 264 H132" stroke={ink} strokeWidth="2" />
      <path d="M290 248 H372 V280" stroke={terracotta} strokeWidth="2.5" fill="none" />
      <circle cx="320" cy="248" r="5" fill={cream} stroke={ink} strokeWidth="2" />

      {/* Moss & sage coastal vegetation */}
      <path d="M66 280 C66 262 84 254 94 266 C100 256 116 260 116 280 Z" fill={sage} />
      <path d="M84 280 C84 268 98 264 106 272 C112 266 124 270 124 280 Z" fill="#D9E9B5" />
      <path d="M418 280 C418 264 434 258 442 268 C450 260 464 266 464 280 Z" fill={sage} />
      <path d="M432 280 C432 270 444 266 452 274 C458 268 470 272 470 280 Z" fill="#D9E9B5" />
    </svg>
  );
}
