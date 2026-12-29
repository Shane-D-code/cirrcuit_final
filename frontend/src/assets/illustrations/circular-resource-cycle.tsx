import type { SVGProps } from 'react';

/**
 * Circular Resource Cycle - engraved circular-economy diagram.
 *
 * A ring of material flow stages connected by arrows, with small industrial
 * and botanical icons at each point. Used on the Overview workflow and the
 * Industrial Network overview. Coloured through `currentColor`.
 */
export function CircularResourceCycle(props: SVGProps<SVGSVGElement>) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 520 520"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.1"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-label="Circular resource cycle"
      role="img"
      {...props}
    >
      <defs>
        <marker id="cycleArrow" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto">
          <path d="M 0 0 L 8 5 L 0 10" fill="currentColor" />
        </marker>
      </defs>

      {/* Outer cycle ring */}
      <circle cx="260" cy="260" r="200" strokeWidth="1.4" />
      <circle cx="260" cy="260" r="204" strokeWidth="0.5" opacity="0.3" />
      <circle cx="260" cy="260" r="196" strokeWidth="0.5" opacity="0.3" />

      {/* Directional arrows on the ring (4 points) */}
      <g marker-end="url(#cycleArrow)" strokeWidth="1.4">
        <path d="M 260 60 Q 300 60 340 98" />
        <path d="M 460 260 Q 460 300 422 340" />
        <path d="M 260 460 Q 220 460 180 422" />
        <path d="M 60 260 Q 60 220 98 180" />
      </g>

      {/* Stage nodes around the ring */}
      <g strokeWidth="1">
        {/* 1. Recover (top) */}
        <circle cx="260" cy="62" r="11" />
        <path d="M 254 56 L 266 56 L 260 68" />
        <path d="M 260 56 L 260 44" />
        <text x="260" y="86" textAnchor="middle" fontSize="10" fontFamily="monospace" fontWeight="600" fill="currentColor" letter-spacing="0.08em">
          RECOVER
        </text>

        {/* 2. Process (right) */}
        <circle cx="462" cy="260" r="11" />
        <path d="M 456 254 L 468 254 L 456 266" />
        <path d="M 462 260 L 474 260" />
        <text x="478" y="264" fontSize="10" fontFamily="monospace" fontWeight="600" fill="currentColor" letter-spacing="0.08em">
          PROCESS
        </text>

        {/* 3. Use (bottom) */}
        <circle cx="260" cy="458" r="11" />
        <path d="M 254 464 L 266 464 L 260 452" />
        <path d="M 260 464 L 260 476" />
        <text x="260" y="482" textAnchor="middle" fontSize="10" fontFamily="monospace" fontWeight="600" fill="currentColor" letter-spacing="0.08em">
          USE
        </text>

        {/* 4. Return (left) */}
        <circle cx="58" cy="260" r="11" />
        <path d="M 64 254 L 52 254 L 64 266" />
        <path d="M 58 260 L 46 260" />
        <text x="42" y="264" fontSize="10" fontFamily="monospace" fontWeight="600" fill="currentColor" letter-spacing="0.08em">
          RETURN
        </text>
      </g>

      {/* Small botanical accents between stages */}
      <g strokeWidth="0.8" opacity="0.7">
        <path d="M 320 104 Q 340 104 358 122" />
        <path d="M 358 122 Q 340 140 320 140" />
        <circle cx="338" cy="122" r="2" fill="currentColor" opacity="0.8" />
        <path d="M 180 396 Q 160 396 142 378" />
        <path d="M 142 378 Q 160 360 180 360" />
        <circle cx="162" cy="378" r="2" fill="currentColor" opacity="0.8" />
        <path d="M 390 318 Q 390 338 372 356" />
        <path d="M 372 356 Q 350 356 350 338" />
        <circle cx="372" cy="356" r="2" fill="currentColor" opacity="0.8" />
        <path d="M 150 202 Q 150 182 132 164" />
        <path d="M 132 164 Q 110 164 110 182" />
        <circle cx="132" cy="164" r="2" fill="currentColor" opacity="0.8" />
      </g>

      {/* Centre - material drop */}
      <circle cx="260" cy="260" r="4" fill="currentColor" />
      <circle cx="260" cy="260" r="10" strokeWidth="0.7" opacity="0.4" />
      <text x="260" y="270" textAnchor="middle" fontSize="10" fontFamily="monospace" fontWeight="600" fill="currentColor" letter-spacing="0.1em">
        MATERIAL
      </text>
    </svg>
  );
}
