import type { LucideIcon } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { cn } from '@/lib/utils';

const TONE_ACCENT: Record<'neutral' | 'primary' | 'success' | 'warning', string> = {
  neutral: 'bg-canvas text-ink-secondary',
  primary: 'bg-blue-subtle text-blue',
  success: 'bg-success-subtle text-success',
  warning: 'bg-warning-subtle text-warning',
};

export function StatCard({
  label,
  value,
  helperText,
  tone = 'neutral',
  icon: Icon,
}: {
  label: string;
  value: string;
  helperText?: string;
  tone?: 'neutral' | 'primary' | 'success' | 'warning';
  icon?: LucideIcon;
}) {
  return (
    <Card>
      <CardContent className="p-5">
        <div className="flex items-start justify-between gap-3">
          <div className="space-y-1">
            <p className="text-xs font-medium text-ink-secondary">{label}</p>
            <p className="text-2xl font-semibold tracking-tight text-ink-primary tabular-nums">
              {value}
            </p>
          </div>
          {Icon && (
            <div
              className={cn(
                'flex h-9 w-9 shrink-0 items-center justify-center rounded-lg',
                TONE_ACCENT[tone],
              )}
            >
              <Icon className="h-4 w-4" />
            </div>
          )}
        </div>
        {helperText && (
          <p className="mt-2.5 text-xs text-ink-secondary">{helperText}</p>
        )}
      </CardContent>
    </Card>
  );
}
