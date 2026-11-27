import * as React from 'react';
import { cva, type VariantProps } from 'class-variance-authority';
import { cn } from '@/lib/utils';

const alertVariants = cva(
  'flex items-start gap-3 rounded-lg border px-4 py-3 text-sm',
  {
    variants: {
      variant: {
        info: 'border-blue/20 bg-blue-subtle text-ink-primary',
        warning: 'border-warning/30 bg-warning-subtle text-ink-primary',
        success: 'border-success/25 bg-success-subtle text-ink-primary',
      },
    },
    defaultVariants: {
      variant: 'info',
    },
  },
);

export function Alert({
  className,
  variant,
  ...props
}: React.HTMLAttributes<HTMLDivElement> & VariantProps<typeof alertVariants>) {
  return (
    <div
      role="status"
      className={cn(alertVariants({ variant }), className)}
      {...props}
    />
  );
}
