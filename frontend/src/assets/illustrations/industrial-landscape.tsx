import type { SVGProps } from 'react';

/**
 * Original Coastal Editorial Industrial artwork for Sign-In and Registration:
 * Recycling yard, storage tanks, steel bridge, pipelines, moss/sage flora and birds.
 */
export function IndustrialLandscape(props: SVGProps<SVGSVGElement>) {
  return (
    <svg
      viewBox="0 0 480 320"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      aria-label="Industrial recycling yard, bridge, storage tanks and coastal flora"
      {...props}
    >
      {/* Dusty-blue half-circle */}
      <path d="M70 264 A170 170 0 0 1 410 264 Z" fill="#6F9BAA" />

      {/* Ground datum */}
      <line x1="24" y1="264" x2="456" y2="264" stroke="#1E2224" strokeWidth="2" />

      {/* Birds */}
      <path d="M118 112 Q123 106 128 112 Q133 106 138 112" stroke="#1E2224" strokeWidth="1.6" strokeLinecap="round" />
      <path d="M332 94 Q337 88 342 94 Q347 88 352 94" stroke="#1E2224" strokeWidth="1.6" strokeLinecap="round" />

      {/* Steel arch bridge */}
      <path d="M56 226 H424" stroke="#1E2224" strokeWidth="2.5" />
      <path d="M110 226 Q240 150 370 226" stroke="#1E2224" strokeWidth="2.2" fill="none" />
      <line x1="170" y1="192" x2="170" y2="226" stroke="#1E2224" strokeWidth="1.5" />
      <line x1="240" y1="176" x2="240" y2="226" stroke="#1E2224" strokeWidth="1.5" />
      <line x1="310" y1="192" x2="310" y2="226" stroke="#1E2224" strokeWidth="1.5" />

      {/* Storage tanks & recycling hall */}
      <rect x="116" y="196" width="52" height="68" fill="#FBF7EF" stroke="#1E2224" strokeWidth="2.2" />
      <line x1="116" y1="216" x2="168" y2="216" stroke="#1E2224" strokeWidth="1.5" />
      <rect x="184" y="212" width="84" height="52" fill="#1E2224" />
      <polygon points="184,212 205,196 226,212 247,196 268,212" fill="#FBF7EF" stroke="#1E2224" strokeWidth="2" />

      {/* Silo & pipeline */}
      <rect x="288" y="164" width="38" height="100" fill="#FBF7EF" stroke="#1E2224" strokeWidth="2.2" />
      <rect x="326" y="184" width="32" height="80" fill="#1E2224" />
      <path d="M268 242 H396 V264" stroke="#1E2224" strokeWidth="2.4" fill="none" />

      {/* Moss & sage vegetation */}
      <path d="M58 264 C58 246 76 240 86 250 C94 242 108 246 108 264 Z" fill="#3F6B4F" />
      <path d="M74 264 C74 252 88 248 96 256 C102 250 114 254 114 264 Z" fill="#A9C3A0" />
      <path d="M378 264 C378 248 394 242 402 252 C410 244 424 250 424 264 Z" fill="#3F6B4F" />
      <path d="M394 264 C394 254 406 250 414 258 C420 252 432 256 432 264 Z" fill="#A9C3A0" />
    </svg>
  );
}
