import { zodResolver } from '@hookform/resolvers/zod';
import { ArrowRight, ShieldAlert } from 'lucide-react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate } from 'react-router-dom';
import { z } from 'zod';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select } from '@/components/ui/select';
import { MOCK_USERS_BY_ROLE, ROLE_HOME_PATHS, ROLE_LABELS } from '@/data/mockUsers';
import { useAuthStore } from '@/stores/useAuthStore';
import type { UserRole } from '@/types';

const loginSchema = z.object({
  identifier: z.string().min(3, 'Enter your email or phone number'),
  password: z.string().min(6, 'Password must be at least 6 characters'),
  role: z.enum(['business', 'transporter', 'driver', 'admin']),
});

type LoginFormValues = z.infer<typeof loginSchema>;

const ROLES: UserRole[] = ['business', 'transporter', 'driver', 'admin'];

export function LoginPage() {
  const navigate = useNavigate();
  const signInAsMockRole = useAuthStore((s) => s.signInAsMockRole);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      identifier: 'ramesh@gunturspices.in',
      password: 'password123',
      role: 'business',
    },
  });

  const onSubmit = (values: LoginFormValues) => {
    signInAsMockRole(values.role);
    navigate(ROLE_HOME_PATHS[values.role]);
  };

  const handleQuickRole = (role: UserRole) => {
    signInAsMockRole(role);
    navigate(ROLE_HOME_PATHS[role]);
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6 px-4 py-12 sm:px-6">
      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-6">
          <CardHeader>
            <CardTitle className="text-lg">Sign In to RuralFreight</CardTitle>
            <p className="text-xs text-ink-secondary">
              Access your business, transporter, driver, or admin workspace.
            </p>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="login-identifier">Email or Phone</Label>
                <Input
                  id="login-identifier"
                  placeholder="name@business.in or +91 98480..."
                  {...register('identifier')}
                />
                {errors.identifier && (
                  <p className="text-xs text-error">{errors.identifier.message}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <div className="flex items-center justify-between">
                  <Label htmlFor="login-password">Password</Label>
                  <Link
                    to="/forgot-password"
                    className="text-xs font-medium text-blue hover:underline"
                  >
                    Forgot password?
                  </Link>
                </div>
                <Input
                  id="login-password"
                  type="password"
                  {...register('password')}
                />
                {errors.password && (
                  <p className="text-xs text-error">{errors.password.message}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="login-role">Portal Role (Mock Auth)</Label>
                <Select id="login-role" {...register('role')}>
                  {ROLES.map((r) => (
                    <option key={r} value={r}>
                      {ROLE_LABELS[r]}
                    </option>
                  ))}
                </Select>
              </div>

              <Button type="submit" className="w-full">
                Sign In
                <ArrowRight className="h-4 w-4" />
              </Button>

              <p className="text-center text-xs text-ink-secondary">
                New to RuralFreight?{' '}
                <Link to="/register" className="font-medium text-blue hover:underline">
                  Create an account
                </Link>
              </p>
            </form>
          </CardContent>
        </Card>

        <div className="space-y-4 lg:col-span-6">
          <Alert variant="warning">
            <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-warning" />
            <div className="text-xs leading-relaxed">
              <strong className="font-semibold">Development Quick Sign-In:</strong>{' '}
              One-click mock authentication for testing role portals before
              FastAPI JWT auth is connected.
            </div>
          </Alert>

          <div className="grid gap-3 sm:grid-cols-2">
            {ROLES.map((role) => {
              const account = MOCK_USERS_BY_ROLE[role];
              return (
                <Card key={role} className="bg-surface">
                  <CardContent className="flex flex-col justify-between gap-3 p-4">
                    <div>
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-semibold text-ink-primary">
                          {ROLE_LABELS[role]}
                        </span>
                        <Badge variant="navy">Mock</Badge>
                      </div>
                      <p className="mt-1 text-xs font-medium text-ink-primary">
                        {account.fullName}
                      </p>
                      <p className="text-[11px] text-ink-secondary">
                        {account.organizationName}
                      </p>
                    </div>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleQuickRole(role)}
                      className="w-full justify-between"
                    >
                      Enter Portal
                      <ArrowRight className="h-3.5 w-3.5" />
                    </Button>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
