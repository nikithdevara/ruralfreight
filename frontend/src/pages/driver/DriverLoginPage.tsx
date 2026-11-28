import { zodResolver } from '@hookform/resolvers/zod';
import { ArrowRight, Truck } from 'lucide-react';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate } from 'react-router-dom';
import { z } from 'zod';
import { BrandLogo } from '@/components/common/BrandLogo';
import { Alert } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { ROLE_HOME_PATHS } from '@/data/mockUsers';
import { ApiHttpError, isFastApiMode } from '@/services/apiClient';
import { useAuthStore } from '@/stores/useAuthStore';

const driverLoginSchema = z.object({
  phone: z.string().min(3, 'Enter your registered phone number or email'),
  pin: z.string().min(4, 'Enter your driver password or PIN'),
});

type DriverLoginValues = z.infer<typeof driverLoginSchema>;

export function DriverLoginPage() {
  const navigate = useNavigate();
  const fastApiMode = isFastApiMode();
  const signInAsMockRole = useAuthStore((s) => s.signInAsMockRole);
  const login = useAuthStore((s) => s.login);
  const isLoading = useAuthStore((s) => s.isLoading);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<DriverLoginValues>({
    resolver: zodResolver(driverLoginSchema),
    defaultValues: {
      phone: fastApiMode ? '' : '+91 97012 77889',
      pin: fastApiMode ? '' : '4821',
    },
  });

  const onSubmit = async (values: DriverLoginValues) => {
    setSubmitError(null);
    if (!fastApiMode) {
      signInAsMockRole('driver');
      navigate('/driver/dashboard');
      return;
    }

    try {
      const user = await login({
        identifier: values.phone.trim(),
        password: values.pin,
      });
      navigate(ROLE_HOME_PATHS[user.role]);
    } catch (err) {
      setSubmitError(
        err instanceof ApiHttpError
          ? err.message
          : 'Unable to sign in. Please check your credentials.',
      );
    }
  };

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-canvas px-4 py-8">
      <div className="w-full max-w-sm space-y-6">
        <div className="flex justify-center">
          <BrandLogo tone="dark" />
        </div>

        <Card>
          <CardHeader>
            <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-lg bg-navy text-white">
              <Truck className="h-5 w-5" />
            </div>
            <CardTitle className="text-base">Driver Mobile Sign In</CardTitle>
            <p className="text-xs text-ink-secondary">
              Access today&apos;s assigned stops and delivery confirmations.
            </p>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              {submitError && (
                <Alert variant="warning" className="border-error/30 bg-error-subtle text-error">
                  <div className="text-xs">{submitError}</div>
                </Alert>
              )}
              <div className="space-y-1.5">
                <Label htmlFor="drv-phone">
                  {fastApiMode ? 'Mobile Number or Email' : 'Mobile Number'}
                </Label>
                <Input id="drv-phone" {...register('phone')} className="h-11" />
                {errors.phone && (
                  <p className="text-xs text-error">{errors.phone.message}</p>
                )}
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="drv-pin">
                  {fastApiMode ? 'Password' : 'Driver PIN'}
                </Label>
                <Input
                  id="drv-pin"
                  type="password"
                  {...register('pin')}
                  className="h-11"
                />
                {errors.pin && (
                  <p className="text-xs text-error">{errors.pin.message}</p>
                )}
              </div>
              <Button type="submit" size="lg" className="w-full" disabled={isLoading}>
                {isLoading
                  ? 'Signing In...'
                  : fastApiMode
                    ? 'Start Shift'
                    : 'Start Shift (Mock)'}
                <ArrowRight className="h-4 w-4" />
              </Button>
            </form>
            <div className="mt-4 text-center text-xs text-ink-secondary">
              <Link to="/" className="hover:text-ink-primary hover:underline">
                Back to Public Website
              </Link>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
