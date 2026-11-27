import { useState } from 'react';
import { CheckCircle2, Save } from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { Alert } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { ROLE_LABELS } from '@/data/mockUsers';
import { useAuthStore } from '@/stores/useAuthStore';

export function ProfileSettingsPage({
  mode = 'profile',
}: {
  mode?: 'profile' | 'settings';
}) {
  const user = useAuthStore((s) => s.user);
  const [saved, setSaved] = useState(false);
  const [fullName, setFullName] = useState(user?.fullName ?? '');
  const [orgName, setOrgName] = useState(user?.organizationName ?? '');
  const [phone, setPhone] = useState(user?.phone ?? '');
  const [locationLabel, setLocationLabel] = useState(user?.locationLabel ?? '');
  const [autoPoolAlert, setAutoPoolAlert] = useState(true);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(true);
  };

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <PageHeader
        title={mode === 'profile' ? 'Account Profile' : 'Workspace Settings'}
        description={
          user
            ? `${ROLE_LABELS[user.role]} · ${user.email}`
            : 'Manage your account preferences'
        }
      />

      {saved && (
        <Alert variant="success">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-success" />
          <span className="text-xs">
            Preferences updated in local prototype state.
          </span>
        </Alert>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-base">
            {mode === 'profile' ? 'Organization & Contact Info' : 'Operational Preferences'}
          </CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSave} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="prof-name">Full Name</Label>
                <Input
                  id="prof-name"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="prof-phone">Phone</Label>
                <Input
                  id="prof-phone"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="prof-org">Organization / Vehicle</Label>
                <Input
                  id="prof-org"
                  value={orgName}
                  onChange={(e) => setOrgName(e.target.value)}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="prof-loc">Operating Region</Label>
                <Input
                  id="prof-loc"
                  value={locationLabel}
                  onChange={(e) => setLocationLabel(e.target.value)}
                />
              </div>
            </div>

            <label className="flex items-center gap-2 text-xs font-medium text-ink-primary">
              <input
                type="checkbox"
                checked={autoPoolAlert}
                onChange={(e) => setAutoPoolAlert(e.target.checked)}
              />
              Notify me automatically when compatible corridor pools are formed
            </label>

            <Button type="submit" size="sm">
              <Save className="h-4 w-4" />
              Save Changes
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
