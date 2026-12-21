import { Loader2 } from 'lucide-react';
import type { ButtonHTMLAttributes, ReactNode } from 'react';
import { cn } from '@/utils/cn';

type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger';
type ButtonSize = 'sm' | 'md' | 'lg';

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  isLoading?: boolean;
  children: ReactNode;
}

const VARIANT_CLASSES: Record<ButtonVariant, string> = {
  primary:
    'border border-circuit-lime/70 bg-circuit-lime text-[#0a160f] hover:bg-[#b6ef55] focus-visible:ring-circuit-lime/40 disabled:bg-circuit-lime/50',
  secondary:
    'border border-circuit-border-strong bg-circuit-raised/70 text-circuit-text hover:border-circuit-emerald/50 hover:bg-circuit-overlay focus-visible:ring-circuit-emerald/30',
  ghost:
    'border border-transparent bg-transparent text-circuit-muted hover:bg-white/[0.04] hover:text-circuit-text focus-visible:ring-circuit-emerald/30',
  danger:
    'border border-circuit-danger/40 bg-circuit-danger/10 text-circuit-danger hover:bg-circuit-danger/20 focus-visible:ring-circuit-danger/30',
};

const SIZE_CLASSES: Record<ButtonSize, string> = {
  sm: 'h-8 gap-1.5 px-3 text-xs',
  md: 'h-10 gap-2 px-4 text-sm',
  lg: 'h-11 gap-2 px-5 text-sm',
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
        'inline-flex items-center justify-center rounded-lg font-medium tracking-tight transition-colors duration-150 focus-visible:outline-none focus-visible:ring-2 disabled:cursor-not-allowed disabled:opacity-60',
        VARIANT_CLASSES[variant],
        SIZE_CLASSES[size],
        className,
      )}
      {...props}
    >
      {isLoading ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> : null}
      {children}
    </button>
  );
}
