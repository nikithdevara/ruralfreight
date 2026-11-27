import { Truck } from 'lucide-react';
import { cn } from '@/lib/utils';

export function BrandLogo({
  compact = false,
  tone = 'light',
}: {
  compact?: boolean;
  tone?: 'light' | 'dark';
}) {
  return (
    <div className="flex items-center gap-2.5">
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-teal text-white">
        <Truck className="h-4 w-4" />
      </div>
      {!compact && (
        <div className="flex flex-col leading-none">
          <span
            className={cn(
              'text-sm font-bold tracking-tight',
              tone === 'light' ? 'text-white' : 'text-navy',
            )}
          >
            RuralFreight
          </span>
          <span
            className={cn(
              'text-[10px] font-medium tracking-wide',
              tone === 'light' ? 'text-white/65' : 'text-ink-secondary',
            )}
          >
            Move Together. Pay Smarter.
          </span>
        </div>
      )}
    </div>
  );
}
