import { useState } from 'react';
import { zodResolver } from '@hookform/resolvers/zod';
import { CheckCircle2, Mail, MapPin, Phone } from 'lucide-react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { Alert } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select } from '@/components/ui/select';
import { Textarea } from '@/components/ui/textarea';

const contactSchema = z.object({
  fullName: z.string().min(2, 'Please enter your full name'),
  email: z.string().email('Please enter a valid email address'),
  category: z.enum(['business_onboarding', 'fleet_partnership', 'support', 'other']),
  message: z.string().min(10, 'Please share at least 10 characters'),
});

type ContactFormValues = z.infer<typeof contactSchema>;

export function ContactPage() {
  const [submitted, setSubmitted] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<ContactFormValues>({
    resolver: zodResolver(contactSchema),
    defaultValues: {
      category: 'business_onboarding',
    },
  });

  const onSubmit = async () => {
    await new Promise((r) => setTimeout(r, 200));
    setSubmitted(true);
    reset();
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6">
      <div className="grid gap-8 lg:grid-cols-12">
        <div className="space-y-5 lg:col-span-5">
          <h1 className="text-3xl font-bold tracking-tight text-navy">
            Contact Us
          </h1>
          <p className="text-sm leading-relaxed text-ink-secondary">
            Reach out to our corridor operations team for shipper onboarding,
            fleet partnerships, or platform support.
          </p>
          <Card>
            <CardContent className="space-y-3 p-5 text-xs text-ink-secondary">
              <div className="flex items-center gap-2.5">
                <Mail className="h-4 w-4 text-blue" />
                <span>ops@ruralfreight.demo</span>
              </div>
              <div className="flex items-center gap-2.5">
                <Phone className="h-4 w-4 text-blue" />
                <span>+91 863 220 4400 (Demo Desk)</span>
              </div>
              <div className="flex items-center gap-2.5">
                <MapPin className="h-4 w-4 text-blue" />
                <span>Guntur &amp; Vijayawada Corridor Hub, AP</span>
              </div>
            </CardContent>
          </Card>
        </div>

        <Card className="lg:col-span-7">
          <CardHeader>
            <CardTitle className="text-base">Send an Inquiry</CardTitle>
          </CardHeader>
          <CardContent>
            {submitted && (
              <Alert variant="success" className="mb-4">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-success" />
                <span className="text-xs">
                  Inquiry recorded in prototype mode. Our team will follow up once
                  backend messaging is connected.
                </span>
              </Alert>
            )}
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="contact-name">Full Name</Label>
                <Input id="contact-name" placeholder="Ramesh Naidu" {...register('fullName')} />
                {errors.fullName && (
                  <p className="text-xs text-error">{errors.fullName.message}</p>
                )}
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="contact-email">Email</Label>
                <Input
                  id="contact-email"
                  type="email"
                  placeholder="name@business.in"
                  {...register('email')}
                />
                {errors.email && (
                  <p className="text-xs text-error">{errors.email.message}</p>
                )}
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="contact-category">Inquiry Category</Label>
                <Select id="contact-category" {...register('category')}>
                  <option value="business_onboarding">Business Shipper Onboarding</option>
                  <option value="fleet_partnership">Transporter / Fleet Partnership</option>
                  <option value="support">Technical / Route Support</option>
                  <option value="other">General Inquiry</option>
                </Select>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="contact-message">Message</Label>
                <Textarea
                  id="contact-message"
                  placeholder="Describe your corridor, cargo type, or fleet capacity..."
                  {...register('message')}
                />
                {errors.message && (
                  <p className="text-xs text-error">{errors.message.message}</p>
                )}
              </div>
              <Button type="submit" disabled={isSubmitting}>
                {isSubmitting ? 'Sending...' : 'Submit Inquiry'}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
