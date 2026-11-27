import { useState } from 'react';
import { zodResolver } from '@hookform/resolvers/zod';
import { ArrowLeft, CheckCircle2 } from 'lucide-react';
import { useForm } from 'react-hook-form';
import { Link } from 'react-router-dom';
import { z } from 'zod';
import { Alert } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

const forgotSchema = z.object({
  identifier: z.string().min(3, 'Enter your registered email or phone number'),
});

type ForgotValues = z.infer<typeof forgotSchema>;

export function ForgotPasswordPage() {
  const [sent, setSent] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ForgotValues>({
    resolver: zodResolver(forgotSchema),
  });

  const onSubmit = () => {
    setSent(true);
  };

  return (
    <div className="mx-auto max-w-md px-4 py-14 sm:px-6">
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Reset Your Password</CardTitle>
          <p className="text-xs text-ink-secondary">
            Enter your registered email or phone number to receive reset
            instructions.
          </p>
        </CardHeader>
        <CardContent className="space-y-4">
          {sent && (
            <Alert variant="success">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-success" />
              <span className="text-xs">
                Password reset preview triggered. Live email/SMS delivery will
                be enabled with FastAPI authentication.
              </span>
            </Alert>
          )}
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="forgot-id">Email or Phone Number</Label>
              <Input
                id="forgot-id"
                placeholder="name@business.in"
                {...register('identifier')}
              />
              {errors.identifier && (
                <p className="text-xs text-error">{errors.identifier.message}</p>
              )}
            </div>
            <Button type="submit" className="w-full">
              Send Reset Instructions
            </Button>
          </form>
          <Button variant="ghost" size="sm" asChild className="w-full">
            <Link to="/login">
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to Login
            </Link>
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
