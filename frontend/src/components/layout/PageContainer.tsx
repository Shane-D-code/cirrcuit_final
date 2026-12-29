import type { ReactNode } from 'react';
import { cn } from '@/utils/cn';

interface PageContainerProps {
  children: ReactNode;
  className?: string;
}

export function PageContainer({ children, className }: PageContainerProps) {
  return (
    <div
      className={cn(
        'mx-auto w-full max-w-[1480px] animate-fade-up px-4 py-8 sm:px-6 lg:px-8 lg:py-10',
        className,
      )}
    >
      {children}
    </div>
  );
}
