import type { SVGProps } from 'react';

/**
 * Botanical Corners - decorative framing elements.
 *
 * Delicate engraved leafy branches that sit softly in page corners, echoing
 * the editorial engravings without competing with technical data.
 * Coloured through `currentColor`; keep opacity low (0.25–0.45).
 */
export function BotanicalCorners(props: SVGProps<SVGSVGElement>) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 400 300"
      fill="none"
      stroke="currentColor"
      strokeWidth="0.9"
      strokeLinecap="round"
      strokeLinejoin="round"
      opacity="0.35"
      aria-hidden="true"
      {...props}
    >
      <defs>
        <g id="leafSprig">
          <path d="M 0 0 Q 14 -26 28 0 Q 42 -26 56 0" fill="none" />
          <path d="M 14 -6 Q 28 -32 42 -6" fill="none" />
          <path d="M 28 0 Q 14 24 28 48 Q 42 24 28 0" fill="none" />
          <circle cx="28" cy="0" r="2.5" fill="currentColor" />
          <circle cx="42" cy="-10" r="2" fill="currentColor" opacity="0.8" />
          <circle cx="14" cy="-10" r="2" fill="currentColor" opacity="0.8" />
        </g>
      </defs>

      {/* Top-left corner */}
      <g>
        <path d="M 40 40 Q 70 12 100 40 Q 130 12 160 40" fill="none" />
        <path d="M 100 40 Q 86 66 100 92 Q 114 66 100 40" fill="none" />
        <circle cx="100" cy="40" r="2.5" fill="currentColor" />
        <circle cx="114" cy="54" r="2" fill="currentColor" opacity="0.8" />
        <circle cx="86" cy="54" r="2" fill="currentColor" opacity="0.8" />
        <path d="M 40 40 L 12 40 L 12 112 Q 40 40 40 40" fill="none" strokeWidth="0.6" opacity="0.5" />
        <path d="M 12 112 L 40 112" strokeWidth="0.6" opacity="0.5" />
        <use href="#leafSprig" x="24" y="64" transform="rotate(-20 24 64)" />
        <use href="#leafSprig" x="4" y="96" transform="rotate(10 4 96)" />
      </g>

      {/* Top-right corner */}
      <g>
        <path d="M 360 40 Q 330 12 300 40 Q 270 12 240 40" fill="none" />
        <path d="M 300 40 Q 314 66 300 92 Q 286 66 300 40" fill="none" />
        <circle cx="300" cy="40" r="2.5" fill="currentColor" />
        <circle cx="286" cy="54" r="2" fill="currentColor" opacity="0.8" />
        <circle cx="314" cy="54" r="2" fill="currentColor" opacity="0.8" />
        <path d="M 360 40 L 388 40 L 388 112 Q 360 40 360 40" fill="none" strokeWidth="0.6" opacity="0.5" />
        <path d="M 388 112 L 360 112" strokeWidth="0.6" opacity="0.5" />
        <use href="#leafSprig" x="360" y="64" transform="rotate(20 360 64)" scale="-1 1" />
        <use href="#leafSprig" x="380" y="96" transform="rotate(-10 380 96)" scale="-1 1" />
      </g>

      {/* Bottom-left corner */}
      <g>
        <path d="M 40 260 Q 70 288 100 260 Q 130 288 160 260" fill="none" />
        <path d="M 100 260 Q 86 234 100 208 Q 114 234 100 260" fill="none" />
        <circle cx="100" cy="260" r="2.5" fill="currentColor" />
        <circle cx="114" cy="246" r="2" fill="currentColor" opacity="0.8" />
        <circle cx="86" cy="246" r="2" fill="currentColor" opacity="0.8" />
        <path d="M 40 260 L 12 260 L 12 188 Q 40 260 40 260" fill="none" strokeWidth="0.6" opacity="0.5" />
        <path d="M 12 188 L 40 188" strokeWidth="0.6" opacity="0.5" />
        <use href="#leafSprig" x="24" y="216" transform="rotate(20 24 216)" />
        <use href="#leafSprig" x="4" y="184" transform="rotate(-10 4 184)" />
      </g>

      {/* Bottom-right corner */}
      <g>
        <path d="M 360 260 Q 330 288 300 260 Q 270 288 240 260" fill="none" />
        <path d="M 300 260 Q 314 234 300 208 Q 286 234 300 260" fill="none" />
        <circle cx="300" cy="260" r="2.5" fill="currentColor" />
        <circle cx="286" cy="246" r="2" fill="currentColor" opacity="0.8" />
        <circle cx="314" cy="246" r="2" fill="currentColor" opacity="0.8" />
        <path d="M 360 260 L 388 260 L 388 188 Q 360 260 360 260" fill="none" strokeWidth="0.6" opacity="0.5" />
        <path d="M 388 188 L 360 188" strokeWidth="0.6" opacity="0.5" />
        <use href="#leafSprig" x="360" y="216" transform="rotate(-20 360 216)" scale="-1 1" />
        <use href="#leafSprig" x="380" y="184" transform="rotate(10 380 184)" scale="-1 1" />
      </g>
    </svg>
  );
}
