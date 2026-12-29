import { X, type LucideIcon } from 'lucide-react';
import { useEffect } from 'react';
import { createPortal } from 'react-dom';
import { cn } from '@/utils/cn';

interface DetailDrawerProps {
  open: boolean;
  onClose: () => void;
  title: string;
  icon?: LucideIcon;
  children: React.ReactNode;
  className?: string;
}

export function DetailDrawer({
  open,
  onClose,
  title,
  icon: Icon,
  children,
  className,
}: DetailDrawerProps) {
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [onClose]);

  if (!open) return null;

  return createPortal(
    <>
      <div
        className="fixed inset-0 z-50"
        onClick={onClose}
        aria-hidden="true"
      />
      <div
        className={cn(
          'fixed inset-y-0 right-0 z-50 flex h-full flex-col max-w-[480px] bg-circuit-surface border-l border-circuit-border shadow-panel transform transition-transform duration-300 ease-out translate-x-0 sm:translate-x-0',
          className,
        )}
        role="dialog"
        aria-modal="true"
        aria-label={title}
      >
        <div className="flex items-center justify-between border-b border-circuit-border/70 px-6 py-4">
          <div className="flex items-center gap-2">
            {Icon && <Icon className="h-5 w-5 shrink-0 text-circuit-secondary" aria-hidden="true" />}
            <h2 className="font-display text-lg font-medium text-circuit-text">{title}</h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="h-8 w-8 rounded-lg text-circuit-secondary hover:bg-circuit-bg hover:text-circuit-text focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-primary/40"
            aria-label="Close details"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
        <div className="flex-1 overflow-y-auto p-6">{children}</div>
      </div>
    </>,
    document.body,
  );
}
