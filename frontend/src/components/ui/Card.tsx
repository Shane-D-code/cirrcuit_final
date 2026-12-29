import type { HTMLAttributes, ReactNode } from 'react';
import { cn } from '@/utils/cn';

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode;
  className?: string;
  variant?: 'default' | 'sage' | 'pink' | 'cyan' | 'amber' | 'dusty-blue' | 'terracotta' | 'ivory';
}

export function Card({ 
  children, 
  className, 
  variant = 'default',
  ...props 
}: CardProps) {
  const variantClasses = {
    default: 'bg-circuit-surface border-circuit-border',
    sage: 'feature-card-sage',
    pink: 'feature-card-pink',
    cyan: 'feature-card-cyan',
    amber: 'feature-card-amber',
    'dusty-blue': 'feature-card-dusty-blue',
    terracotta: 'feature-card-terracotta',
    ivory: 'feature-card-ivory',
  };

  return (
    <div 
      className={cn(
        'rounded-lg border',
        variantClasses[variant],
        className
      )} 
      {...props}
    >
      {children}
    </div>
  );
}
