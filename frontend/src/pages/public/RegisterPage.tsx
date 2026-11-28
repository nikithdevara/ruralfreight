import { zodResolver } from '@hookform/resolvers/zod';
import { ArrowRight } from 'lucide-react';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate } from 'react-router-dom';
import { z } from 'zod';
import { Alert } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select } from '@/components/ui/select';
import { ROLE_HOME_PATHS } from '@/data/mockUsers';
import { ApiHttpError, isFastApiMode } from '@/services/apiClient';
import { useAuthStore } from '@/stores/useAuthStore';

const registerSchema = z.object({
  accountType: z.enum(['business', 'transporter', 'driver']),
  fullName: z.string().min(2, 'Full name is required'),
  organizationOrVehicle: z.string().min(2, 'Organization or vehicle reference is required'),
  phone: z.string().min(10, 'Enter a valid 10-digit phone number'),
  email: z.string().email('Enter a valid email address'),
  town: z.string().min(2, 'Base town is required'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
});

type RegisterValues = z.infer<typeof registerSchema>;

export function RegisterPage() {
  const navigate = useNavigate();
  const fastApiMode = isFastApiMode();
  const signInAsMockRole = useAuthStore((s) => s.signInAsMockRole);
  const registerUser = useAuthStore((s) => s.register);
  const isLoading = useAuthStore((s) => s.isLoading);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const {
    register,
    watch,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      accountType: 'business',
      town: 'Guntur',
    },
  });

  const accountType = watch('accountType');

  const onSubmit = async (values: RegisterValues) => {
    setSubmitError(null);
    if (!fastApiMode) {
      signInAsMockRole(values.accountType);
      navigate(ROLE_HOME_PATHS[values.accountType]);
      return;
    }

    try {
      const user = await registerUser({
        accountType: values.accountType,
        fullName: values.fullName.trim(),
        email: values.email.trim(),
        phone: values.phone.trim(),
        password: values.password,
        organizationOrVehicle: values.organizationOrVehicle.trim(),
        town: values.town.trim(),
      });
      navigate(ROLE_HOME_PATHS[user.role]);
    } catch (err) {
      setSubmitError(
        err instanceof ApiHttpError
          ? err.message
          : 'Registration failed. Please check your details.',
      );
    }
  };

  return (
    <div className="mx-auto max-w-xl px-4 py-12 sm:px-6">
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Create Your RuralFreight Account</CardTitle>
          <p className="text-xs text-ink-secondary">
            Register as a Business Shipper, Transporter, or Delivery Driver.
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
              <Label htmlFor="reg-type">Account Type</Label>
              <Select id="reg-type" {...register('accountType')}>
                <option value="business">Business Owner / Shipper</option>
                <option value="transporter">Transporter / Vehicle Owner</option>
                <option value="driver">Driver / Delivery Personnel</option>
              </Select>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="reg-name">Full Name</Label>
                <Input id="reg-name" placeholder="Ramesh Naidu" {...register('fullName')} />
                {errors.fullName && (
                  <p className="text-xs text-error">{errors.fullName.message}</p>
                )}
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="reg-town">Base Town</Label>
                <Input id="reg-town" placeholder="Guntur" {...register('town')} />
                {errors.town && (
                  <p className="text-xs text-error">{errors.town.message}</p>
                )}
              </div>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="reg-org">
                {accountType === 'business'
                  ? 'Business / Firm Name'
                  : accountType === 'transporter'
                    ? 'Fleet / Transport Agency Name'
                    : 'Driving License / Primary Vehicle No.'}
              </Label>
              <Input
                id="reg-org"
                placeholder={
                  accountType === 'driver'
                    ? 'AP07-2021-004821'
                    : 'Sri Lakshmi Rice Mill'
                }
                {...register('organizationOrVehicle')}
              />
              {errors.organizationOrVehicle && (
                <p className="text-xs text-error">
                  {errors.organizationOrVehicle.message}
                </p>
              )}
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="reg-phone">Phone Number</Label>
                <Input id="reg-phone" placeholder="+91 98480 11223" {...register('phone')} />
                {errors.phone && (
                  <p className="text-xs text-error">{errors.phone.message}</p>
                )}
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="reg-email">Email Address</Label>
                <Input
                  id="reg-email"
                  type="email"
                  placeholder="ops@business.in"
                  {...register('email')}
                />
                {errors.email && (
                  <p className="text-xs text-error">{errors.email.message}</p>
                )}
              </div>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="reg-password">Password</Label>
              <Input id="reg-password" type="password" {...register('password')} />
              {errors.password && (
                <p className="text-xs text-error">{errors.password.message}</p>
              )}
            </div>

            <Button type="submit" className="w-full" disabled={isLoading}>
              {isLoading
                ? 'Creating Account...'
                : fastApiMode
                  ? `Create ${accountType} Account`
                  : `Continue to ${accountType} Portal (Mock)`}
              <ArrowRight className="h-4 w-4" />
            </Button>

            <p className="text-center text-xs text-ink-secondary">
              Already have an account?{' '}
              <Link to="/login" className="font-medium text-blue hover:underline">
                Log in
              </Link>
            </p>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
