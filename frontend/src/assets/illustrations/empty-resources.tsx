import type { SVGProps } from 'react';

export function EmptyResources(props: SVGProps<SVGSVGElement>) {
  return (
    <svg
      viewBox="0 0 240 160"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      aria-label="Industrial silos and conveyor empty state"
      {...props}
    >
      <path d="M40 130 A80 80 0 0 1 200 130 Z" fill="#6F9BAA" fillOpacity="0.45" />
      <line x1="20" y1="130" x2="220" y2="130" stroke="#1E2224" strokeWidth="2" />
      <rect x="76" y="64" width="26" height="66" fill="#FBF7EF" stroke="#1E2224" strokeWidth="2" />
      <rect x="102" y="52" width="28" height="78" fill="#1E2224" />
      <rect x="130" y="74" width="24" height="56" fill="#FBF7EF" stroke="#1E2224" strokeWidth="2" />
      <path d="M52 108 H76" stroke="#1E2224" strokeWidth="2" />
      <path d="M154 114 H184 V130" stroke="#1E2224" strokeWidth="2" fill="none" />
      <path d="M154 50 Q158 45 162 50 Q166 45 170 50" stroke="#1E2224" strokeWidth="1.5" strokeLinecap="round" />
      <path d="M44 130 C44 118 56 114 62 122 C68 116 78 120 78 130 Z" fill="#3F6B4F" />
      <path d="M170 130 C170 120 182 116 188 124 C194 118 204 122 204 130 Z" fill="#A9C3A0" />
    </svg>
  );
}
