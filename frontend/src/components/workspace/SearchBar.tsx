import { Search, X } from 'lucide-react';
import { useRef, useState } from 'react';
import { Button } from '@/components/ui/Button';
import { cn } from '@/utils/cn';

interface SearchBarProps {
  placeholder?: string;
  value?: string;
  onChange?: (value: string) => void;
  onSearch?: (value: string) => void;
  onClear?: () => void;
  className?: string;
}

export function SearchBar({
  placeholder = 'Search…',
  value,
  onChange,
  onSearch,
  onClear,
  className,
}: SearchBarProps) {
  const [localValue, setLocalValue] = useState(value ?? '');
  const inputRef = useRef<HTMLInputElement>(null);

  const handleChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const next = event.currentTarget.value;
    setLocalValue(next);
    onChange?.(next);
  };

  const handleSubmit = (event: React.FormEvent) => {
    event.preventDefault();
    onSearch?.(localValue);
  };

  const handleClear = () => {
    setLocalValue('');
    onChange?.('');
    onSearch?.('');
    onClear?.();
    inputRef.current?.focus();
  };

  const hasValue = localValue.length > 0;

  return (
    <form
      onSubmit={handleSubmit}
      className={cn('relative', className)}
    >
      <div className="flex items-center gap-2 rounded-lg border border-circuit-border bg-circuit-card px-3 py-2 focus-within:border-circuit-primary focus-within:ring-1 focus-within:ring-circuit-primary">
        <Search className="h-4 w-4 text-circuit-faint" aria-hidden="true" />
        <input
          ref={inputRef}
          type="search"
          value={localValue}
          onChange={handleChange}
          placeholder={placeholder}
          className="flex-1 bg-transparent text-sm text-circuit-text placeholder:text-circuit-faint focus:outline-none"
        />
        {hasValue ? (
          <button
            type="button"
            onClick={handleClear}
            className="h-7 w-7 rounded-md text-circuit-secondary hover:text-circuit-error hover:bg-[#c95454]/10 focus:outline-none"
            aria-label="Clear search"
          >
            <X className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
        ) : null}
      </div>
      {onSearch && !hasValue ? (
        <Button variant="ghost" size="sm" className="mt-2" onClick={() => onSearch('')}>
          Show all
        </Button>
      ) : null}
    </form>
  );
}
