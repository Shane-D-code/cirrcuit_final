import type { HTMLAttributes, ReactNode } from 'react';
import { cn } from '@/utils/cn';

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode;
}

export function Card({ className, children, ...props }: CardProps) {
  return (
    <div
      className={cn(
        'rounded-xl border border-circuit-border bg-circuit-surface/85 shadow-panel backdrop-blur-sm',
        className,
      )}
      {...props}
    >
      {children}
    </div>
  );
}
