import { Check } from 'lucide-react';
import { cn } from '@/lib/utils';

export interface TimelineStep {
  id: string;
  label: string;
  timestamp?: string;
  detail?: string;
  state: 'completed' | 'current' | 'upcoming';
}

export function StatusTimeline({ steps }: { steps: TimelineStep[] }) {
  return (
    <ol className="space-y-4">
      {steps.map((step, idx) => {
        const isLast = idx === steps.length - 1;
        return (
          <li key={step.id} className="relative flex gap-3">
            {!isLast && (
              <span
                aria-hidden="true"
                className={cn(
                  'absolute top-6 left-3 h-[calc(100%+0.25rem)] w-px',
                  step.state === 'completed' ? 'bg-teal' : 'bg-border-subtle',
                )}
              />
            )}
            <span
              className={cn(
                'relative z-10 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border text-[11px] font-semibold',
                step.state === 'completed' &&
                  'border-teal bg-teal text-white',
                step.state === 'current' &&
                  'border-blue bg-blue-subtle text-blue',
                step.state === 'upcoming' &&
                  'border-border-subtle bg-canvas text-ink-muted',
              )}
            >
              {step.state === 'completed' ? (
                <Check className="h-3.5 w-3.5" />
              ) : (
                idx + 1
              )}
            </span>
            <div className="min-w-0 flex-1 pb-1">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p
                  className={cn(
                    'text-xs font-semibold',
                    step.state === 'upcoming'
                      ? 'text-ink-secondary'
                      : 'text-ink-primary',
                  )}
                >
                  {step.label}
                </p>
                {step.timestamp && (
                  <span className="text-[11px] text-ink-muted tabular-nums">
                    {step.timestamp}
                  </span>
                )}
              </div>
              {step.detail && (
                <p className="mt-0.5 text-xs text-ink-secondary">{step.detail}</p>
              )}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
