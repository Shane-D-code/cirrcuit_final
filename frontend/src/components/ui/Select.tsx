import { useId, type OptionHTMLAttributes, type ReactNode, type SelectHTMLAttributes } from 'react';
import { cn } from '@/utils/cn';

export interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  value?: string;
  onValueChange?: (value: string) => void;
  label?: string;
  error?: string;
  hint?: string;
}

export function Select({
  className,
  value,
  onValueChange,
  children,
  label,
  error,
  hint,
  ...props
}: SelectProps) {
  const generatedId = useId();
  const inputId = label ? `select-${generatedId}` : undefined;
  const descriptionId = error ? `${inputId}-error` : hint ? `${inputId}-hint` : undefined;

  return (
    <div className="space-y-1.5">
      {label && (
        <label htmlFor={inputId} className="field-label">
          {label}
        </label>
      )}
      <select
        id={inputId}
        aria-invalid={error ? 'true' : 'false'}
        aria-describedby={descriptionId}
        className={cn(
          'field-input',
          error && 'input-error-border',
          className,
        )}
        value={value ?? ''}
        onChange={(e) => onValueChange?.(e.target.value)}
        {...props}
      >
        {children}
      </select>
      {error ? (
        <p id={`${inputId}-error`} className="field-error" role="alert">
          {error}
        </p>
      ) : hint ? (
        <p id={`${inputId}-hint`} className="text-xs leading-relaxed text-circuit-faint">
          {hint}
        </p>
      ) : null}
    </div>
  );
}

export interface SelectOptionProps extends OptionHTMLAttributes<HTMLOptionElement> {
  children: ReactNode;
}

export function SelectOption({
  className,
  children,
  ...props
}: SelectOptionProps) {
  return (
    <option className={cn('text-circuit-text', className)} {...props}>
      {children}
    </option>
  );
}

Select.Option = SelectOption;
