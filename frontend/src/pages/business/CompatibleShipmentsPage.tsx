import { Info } from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { ShipmentCompatibilityCard } from '@/components/pooling/ShipmentCompatibilityCard';
import { Alert } from '@/components/ui/alert';
import { useCompatibleShipments } from '@/hooks/usePooling';

export function CompatibleShipmentsPage() {
  const { data, isLoading } = useCompatibleShipments();
  const pairs = data?.data ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Compatible Shipments"
        description="Potential corridor matches identified across regional businesses."
      />

      <Alert variant="info">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue" />
        <span className="text-xs">
          Demo Preview: Compatibility scores and estimated pooling savings are
          illustrative sample values until the FastAPI matching engine is
          connected.
        </span>
      </Alert>

      {isLoading ? (
        <div className="grid gap-4 md:grid-cols-2">
          <div className="h-56 animate-pulse rounded-xl bg-surface" />
          <div className="h-56 animate-pulse rounded-xl bg-surface" />
        </div>
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {pairs.map((pair) => (
            <ShipmentCompatibilityCard key={pair.id} pair={pair} />
          ))}
        </div>
      )}
    </div>
  );
}
