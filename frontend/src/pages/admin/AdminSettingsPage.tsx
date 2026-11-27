import { PageHeader } from '@/components/common/PageHeader';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { useAuditLogs } from '@/hooks/useOperations';
import { ProfileSettingsPage } from '@/pages/shared/ProfileSettingsPage';

export function AdminSettingsPage() {
  const { data } = useAuditLogs();
  const logs = data?.data ?? [];

  return (
    <div className="space-y-8">
      <ProfileSettingsPage mode="settings" />

      <div className="mx-auto max-w-2xl space-y-4">
        <PageHeader
          title="Administrative Audit Logs"
          description="Recent verification and dispatch actions (sample records)."
        />
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Activity Trail</CardTitle>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Actor</TableHead>
                  <TableHead>Action</TableHead>
                  <TableHead>Target</TableHead>
                  <TableHead>Timestamp</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {logs.map((l) => (
                  <TableRow key={l.id}>
                    <TableCell className="font-medium">{l.actor}</TableCell>
                    <TableCell>{l.action}</TableCell>
                    <TableCell className="text-navy">{l.target}</TableCell>
                    <TableCell className="tabular-nums text-ink-secondary">
                      {l.timestamp}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
