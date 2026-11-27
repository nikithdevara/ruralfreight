import { zodResolver } from '@hookform/resolvers/zod';
import { ArrowRight, Truck } from 'lucide-react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate } from 'react-router-dom';
import { z } from 'zod';
import { BrandLogo } from '@/components/common/BrandLogo';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { useAuthStore } from '@/stores/useAuthStore';

const driverLoginSchema = z.object({
  phone: z.string().min(10, 'Enter your registered 10-digit mobile number'),
  pin: z.string().min(4, 'Enter your 4-digit driver PIN'),
});

type DriverLoginValues = z.infer<typeof driverLoginSchema>;

export function DriverLoginPage() {
  const navigate = useNavigate();
  const signInAsMockRole = useAuthStore((s) => s.signInAsMockRole);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<DriverLoginValues>({
    resolver: zodResolver(driverLoginSchema),
    defaultValues: {
      phone: '+91 97012 77889',
      pin: '4821',
    },
  });

  const onSubmit = () => {
    signInAsMockRole('driver');
    navigate('/driver/dashboard');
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
              <div className="space-y-1.5">
                <Label htmlFor="drv-phone">Mobile Number</Label>
                <Input id="drv-phone" {...register('phone')} className="h-11" />
                {errors.phone && (
                  <p className="text-xs text-error">{errors.phone.message}</p>
                )}
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="drv-pin">Driver PIN</Label>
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
              <Button type="submit" size="lg" className="w-full">
                Start Shift (Mock)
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
