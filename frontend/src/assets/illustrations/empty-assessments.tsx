import type { SVGProps } from 'react';

export function EmptyAssessments(props: SVGProps<SVGSVGElement>) {
  return (
    <svg
      viewBox="0 0 240 160"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      aria-label="Industrial bridge and laboratory stack empty state"
      {...props}
    >
      <path d="M40 130 A80 80 0 0 1 200 130 Z" fill="#6F9BAA" fillOpacity="0.45" />
      <line x1="20" y1="130" x2="220" y2="130" stroke="#1E2224" strokeWidth="2" />
      <rect x="86" y="70" width="68" height="60" fill="#FBF7EF" stroke="#1E2224" strokeWidth="2" />
      <line x1="86" y1="90" x2="154" y2="90" stroke="#1E2224" strokeWidth="1.5" />
      <rect x="100" y="102" width="40" height="16" fill="#1E2224" />
      <path d="M68 48 Q72 43 76 48 Q80 43 84 48" stroke="#1E2224" strokeWidth="1.5" strokeLinecap="round" />
      <path d="M52 130 C52 120 64 116 70 122 C76 116 86 120 86 130 Z" fill="#3F6B4F" />
      <path d="M154 130 C154 120 166 116 172 122 C178 116 188 120 188 130 Z" fill="#A9C3A0" />
    </svg>
  );
}
