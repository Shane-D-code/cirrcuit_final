import { Loader2 } from 'lucide-react';
import type { ButtonHTMLAttributes, ReactNode } from 'react';
import { cn } from '@/utils/cn';

type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'outline';
type ButtonSize = 'sm' | 'md' | 'lg';

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  isLoading?: boolean;
  children: ReactNode;
  className?: string;
  disabled?: boolean;
  type?: 'button' | 'submit' | 'reset';
}

const VARIANT_CLASSES: Record<ButtonVariant, string> = {
  primary:
    'bg-circuit-primary border border-circuit-primary text-white hover:bg-circuit-deep hover:border-circuit-deep active:bg-circuit-deep disabled:bg-circuit-secondary disabled:border-circuit-secondary disabled:text-white/70 disabled:cursor-not-allowed focus-visible:ring-circuit-primary',
  secondary:
    'bg-transparent border border-circuit-border text-circuit-text hover:border-circuit-primary hover:bg-circuit-surface disabled:bg-transparent disabled:opacity-60 disabled:cursor-not-allowed focus-visible:ring-circuit-border',
  ghost:
    'bg-transparent border-transparent text-circuit-secondary hover:bg-circuit-surface hover:text-circuit-primary disabled:opacity-60 disabled:cursor-not-allowed focus-visible:ring-circuit-muted',
  danger:
    'bg-circuit-error/10 border border-circuit-error/40 text-circuit-error hover:bg-circuit-error/15 hover:border-circuit-error disabled:opacity-60 disabled:cursor-not-allowed focus-visible:ring-circuit-error',
  outline:
    'bg-transparent border border-circuit-border text-circuit-text hover:bg-circuit-surface hover:text-circuit-primary hover:border-circuit-primary disabled:opacity-60 disabled:cursor-not-allowed focus-visible:ring-circuit-border',
};

const SIZE_CLASSES: Record<ButtonSize, string> = {
  sm: 'rounded-pill h-9 gap-1.5 px-4 text-xs leading-none',
  md: 'rounded-pill h-10 gap-2 px-6 text-sm leading-none',
  lg: 'rounded-pill h-12 gap-2 px-8 text-base leading-none',
};

export function Button({
  variant = 'primary',
  size = 'md',
  isLoading = false,
  className,
  children,
  disabled,
  type = 'button',
  ...props
}: ButtonProps) {
  return (
    <button
      type={type}
      disabled={disabled || isLoading}
      className={cn(
        'inline-flex items-center justify-center font-body font-semibold transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 active:scale-[0.98]',
        VARIANT_CLASSES[variant],
        SIZE_CLASSES[size],
        className
      )}
      {...props}
    >
      {isLoading && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
      {children}
    </button>
  );
}
