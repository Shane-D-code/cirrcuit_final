import { type LucideIcon } from 'lucide-react';
import { useEffect } from 'react';
import { createPortal } from 'react-dom';
import { Button } from '@/components/ui/Button';
import { cn } from '@/utils/cn';

interface ConfirmationDialogProps {
  open: boolean;
  onClose: () => void;
  onConfirm: () => void;
  title: string;
  description: string;
  confirmLabel?: string;
  cancelLabel?: string;
  confirmVariant?: 'primary' | 'danger' | 'secondary';
  icon?: LucideIcon;
  loading?: boolean;
  className?: string;
}

export function ConfirmationDialog({
  open,
  onClose,
  onConfirm,
  title,
  description,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  confirmVariant = 'secondary',
  icon: Icon,
  loading = false,
  className,
}: ConfirmationDialogProps) {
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
        className="fixed inset-0 z-50 bg-black/30 backdrop-blur-sm"
        onClick={onClose}
        aria-hidden="true"
      />
      <div
        className={cn(
          'fixed left-[50%] top-[50%] z-50 -translate-x-1/2 -translate-y-1/2 w-full max-w-md rounded-lg border border-circuit-border bg-circuit-surface shadow-panel',
          className,
        )}
        role="dialog"
        aria-modal="true"
        aria-label={title}
      >
        <div className="px-6 py-6">
          <div className="flex gap-3">
            {Icon && (
              <span className="flex shrink-0 items-center justify-center rounded-lg border border-circuit-border bg-circuit-bg p-2 text-circuit-secondary">
                <Icon className="h-5 w-5" aria-hidden="true" />
              </span>
            )}
            <div className="flex-1">
              <h2 className="font-display text-lg font-medium text-circuit-text">{title}</h2>
              <p className="mt-1 text-sm leading-relaxed text-circuit-secondary">{description}</p>
            </div>
          </div>
          <div className="mt-6 flex items-center justify-end gap-2">
            <Button
              variant="ghost"
              size="sm"
              onClick={onClose}
              disabled={loading}
            >
              {cancelLabel}
            </Button>
            <Button
              variant={confirmVariant}
              size="sm"
              onClick={onConfirm}
              isLoading={loading}
            >
              {confirmLabel}
            </Button>
          </div>
        </div>
      </div>
    </>,
    document.body,
  );
}
