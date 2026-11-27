import { ArrowLeft, Info } from 'lucide-react';
import { Link, useParams } from 'react-router-dom';
import { PageHeader } from '@/components/common/PageHeader';
import { CostAllocationVisualizer } from '@/components/pooling/CostAllocationVisualizer';
import { Alert } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { usePoolingProposal } from '@/hooks/usePooling';

export function CostComparisonPage() {
  const { id } = useParams();
  const { data, isLoading } = usePoolingProposal(id ?? 'pool-01');
  const detail = data?.data;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Cost Allocation & Savings Comparison"
        description="Compare solo transportation baselines against shared pooled cost allocations."
        actions={
          <Button variant="outline" size="sm" asChild>
            <Link to={`/business/pooling/${id ?? 'pool-01'}`}>
              <ArrowLeft className="h-4 w-4" />
              Back to Proposal
            </Link>
          </Button>
        }
      />

      <Alert variant="info">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue" />
        <span className="text-xs">
          Illustrative Demo Model: Cost splits and savings percentages are
          computed from sample rates for prototype demonstration.
        </span>
      </Alert>

      {isLoading || !detail ? (
        <div className="h-64 animate-pulse rounded-xl bg-surface" />
      ) : (
        <CostAllocationVisualizer
          allocations={detail.allocations}
          assumptions={detail.assumptions}
        />
      )}
    </div>
  );
}
