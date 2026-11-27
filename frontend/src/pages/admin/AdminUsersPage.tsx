import { useState } from 'react';
import { Search } from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { ROLE_LABELS } from '@/data/mockUsers';
import { useAdminUsers } from '@/hooks/useAdminDirectory';

export function AdminUsersPage() {
  const { data } = useAdminUsers();
  const [search, setSearch] = useState('');

  const users = (data?.data ?? []).filter((u) => {
    const q = search.trim().toLowerCase();
    return (
      !q ||
      u.fullName.toLowerCase().includes(q) ||
      u.organizationName.toLowerCase().includes(q) ||
      u.role.toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="User Management"
        description="Directory of registered businesses, transporters, and drivers."
      />

      <Card>
        <CardContent className="space-y-4 p-4 sm:p-5">
          <div className="relative max-w-sm">
            <Search className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-ink-muted" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search name, organization, or role..."
              className="pl-9"
            />
          </div>

          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Name</TableHead>
                <TableHead>Role</TableHead>
                <TableHead>Organization</TableHead>
                <TableHead>Location</TableHead>
                <TableHead>Document Ref</TableHead>
                <TableHead>Verification</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {users.map((u) => (
                <TableRow key={u.id}>
                  <TableCell className="font-semibold">{u.fullName}</TableCell>
                  <TableCell>
                    <Badge variant="navy">{ROLE_LABELS[u.role]}</Badge>
                  </TableCell>
                  <TableCell>{u.organizationName}</TableCell>
                  <TableCell className="text-ink-secondary">{u.locationLabel}</TableCell>
                  <TableCell className="font-mono text-[11px]">{u.documentRef}</TableCell>
                  <TableCell>
                    <Badge
                      variant={
                        u.verificationStatus === 'verified'
                          ? 'success'
                          : u.verificationStatus === 'pending'
                            ? 'warning'
                            : 'error'
                      }
                    >
                      {u.verificationStatus}
                    </Badge>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}
