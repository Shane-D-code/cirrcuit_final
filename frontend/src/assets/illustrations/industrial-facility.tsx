import type { SVGProps } from 'react';

/**
 * Industrial Facility - single-site engraving.
 *
 * A factory building with a water tower, stack, gate and surrounding trees,
 * used on facility detail pages and the network facilities tab. Coloured
 * through `currentColor`.
 */
export function IndustrialFacility(props: SVGProps<SVGSVGElement>) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 560 360"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.1"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-label="Industrial facility engraving"
      role="img"
      {...props}
    >
      <defs>
        <filter id="facSoft" x="-5%" y="-5%" width="110%" height="110%">
          <feGaussianBlur stdDeviation="0.5" />
        </filter>
      </defs>

      {/* Ground */}
      <path d="M 60 340 Q 280 330 500 340" strokeWidth="1.3" />
      <g strokeWidth="0.8" opacity="0.7">
        <path d="M 70 328 Q 90 304 110 328" />
        <path d="M 170 332 Q 190 308 210 332" />
        <path d="M 320 330 Q 340 306 360 330" />
        <path d="M 440 326 Q 460 302 480 326" />
      </g>

      {/* Trees left */}
      <g strokeWidth="1">
        <path d="M 70 340 Q 40 280 80 220 Q 120 180 160 220 Q 200 280 170 340 Q 140 400 70 340 Z" fill="none" />
        <path d="M 80 230 Q 95 200 110 230" />
        <path d="M 100 240 Q 115 210 130 240" />
        <path d="M 115 340 Q 113 390 117 400" />
        <path d="M 117 400 L 85 400 L 83 390 Q 85 340 115 340" fill="none" />
      </g>

      {/* Trees right */}
      <g strokeWidth="1">
        <path d="M 490 340 Q 520 280 480 220 Q 440 180 400 220 Q 360 280 390 340 Q 420 400 490 340 Z" fill="none" />
        <path d="M 480 230 Q 465 200 450 230" />
        <path d="M 460 240 Q 445 210 430 240" />
        <path d="M 450 340 Q 452 390 448 400" />
        <path d="M 448 400 L 480 400 L 478 390 Q 480 340 450 340" fill="none" />
      </g>

      {/* Facility complex */}
      <g strokeWidth="1.2" filter="url(#facSoft)">
        {/* Office */}
        <rect x="190" y="220" width="130" height="50" rx="3" fill="none" />
        <rect x="210" y="232" width="26" height="38" fill="none" />
        <rect x="260" y="232" width="26" height="38" fill="none" />
        <rect x="310" y="232" width="26" height="38" fill="none" />
        {/* Main hall */}
        <rect x="330" y="190" width="180" height="70" rx="3" fill="none" />
        <path d="M 330 190 L 420 150 L 510 190" />
        <path d="M 420 150 L 420 190" />
        <rect x="350" y="204" width="24" height="56" fill="none" />
        <rect x="400" y="204" width="24" height="56" fill="none" />
        <rect x="450" y="204" width="24" height="56" fill="none" />
        <rect x="490" y="230" width="32" height="30" fill="none" />
        {/* Water tower */}
        <rect x="230" y="150" width="8" height="70" fill="none" />
        <ellipse cx="234" cy="144" rx="18" ry="12" fill="none" />
        <path d="M 216 144 Q 234 132 252 144" />
        {/* Stack */}
        <rect x="365" y="120" width="7" height="70" fill="none" />
        <rect x="365" y="120" width="7" height="3" fill="none" />
        <path d="M 368.5 114 Q 345 90 310 90 Q 280 90 260 106" fill="none" opacity="0.35" strokeWidth="0.7" />
        {/* Gate */}
        <rect x="250" y="270" width="60" height="40" fill="none" />
        <path d="M 250 290 L 310 290" />
        <path d="M 280 270 L 280 310" />
      </g>

      {/* Conveyor to river (right) */}
      <path d="M 510 260 Q 540 250 560 260" strokeWidth="0.9" opacity="0.7" />
      <path d="M 540 250 L 540 270" strokeWidth="0.9" opacity="0.7" />
    </svg>
  );
}
