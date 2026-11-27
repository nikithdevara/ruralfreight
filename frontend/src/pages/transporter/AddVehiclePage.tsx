import { zodResolver } from '@hookform/resolvers/zod';
import { ArrowLeft, Truck } from 'lucide-react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate } from 'react-router-dom';
import { z } from 'zod';
import { PageHeader } from '@/components/common/PageHeader';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select } from '@/components/ui/select';
import { useCreateVehicle } from '@/hooks/useVehicles';

const vehicleSchema = z.object({
  registrationNumber: z.string().min(6, 'Enter a valid registration number'),
  modelName: z.string().min(3, 'Enter the vehicle model name'),
  vehicleType: z.enum([
    'mini_truck_1t',
    'pickup_1_5t',
    'lcv_3t',
    'icv_5t',
    'closed_van_2t',
  ]),
  maxWeightKg: z.coerce.number().min(500).max(20000),
  maxVolumeCubicM: z.coerce.number().min(1).max(60),
  deckLengthFt: z.coerce.number().min(5).max(32),
  deckWidthFt: z.coerce.number().min(4).max(9),
  baseTown: z.string().min(2),
  isCovered: z.boolean(),
});

type VehicleFormValues = z.infer<typeof vehicleSchema>;

export function AddVehiclePage() {
  const navigate = useNavigate();
  const createVehicle = useCreateVehicle();

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<VehicleFormValues>({
    resolver: zodResolver(vehicleSchema) as never,
    defaultValues: {
      registrationNumber: 'AP-07-RF-7712',
      modelName: 'Ashok Leyland Dost+ XL',
      vehicleType: 'pickup_1_5t',
      maxWeightKg: 1500,
      maxVolumeCubicM: 6.5,
      deckLengthFt: 8.7,
      deckWidthFt: 5.3,
      baseTown: 'Guntur',
      isCovered: true,
    },
  });

  const onSubmit = async (values: VehicleFormValues) => {
    await createVehicle.mutateAsync(values);
    navigate('/transporter/vehicles');
  };

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <PageHeader
        title="Add Vehicle"
        description="Register a commercial vehicle for pooled corridor matching."
        actions={
          <Button variant="outline" size="sm" asChild>
            <Link to="/transporter/vehicles">
              <ArrowLeft className="h-4 w-4" />
              Back to Fleet
            </Link>
          </Button>
        }
      />

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Vehicle &amp; Capacity Details</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="veh-reg">Registration Number</Label>
                <Input id="veh-reg" {...register('registrationNumber')} />
                {errors.registrationNumber && (
                  <p className="text-xs text-error">
                    {errors.registrationNumber.message}
                  </p>
                )}
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="veh-type">Vehicle Category</Label>
                <Select id="veh-type" {...register('vehicleType')}>
                  <option value="mini_truck_1t">Mini Truck (1T)</option>
                  <option value="pickup_1_5t">Pickup (1.5T)</option>
                  <option value="closed_van_2t">Closed Van (2T)</option>
                  <option value="lcv_3t">LCV (3T)</option>
                  <option value="icv_5t">ICV (5T)</option>
                </Select>
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="veh-model">Model Name</Label>
                <Input id="veh-model" {...register('modelName')} />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="veh-town">Base Operating Town</Label>
                <Input id="veh-town" {...register('baseTown')} />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-4">
              <div className="space-y-1.5">
                <Label htmlFor="veh-wt">Max Weight (kg)</Label>
                <Input id="veh-wt" type="number" {...register('maxWeightKg')} />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="veh-vol">Volume (m³)</Label>
                <Input id="veh-vol" type="number" step="0.1" {...register('maxVolumeCubicM')} />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="veh-len">Deck Length (ft)</Label>
                <Input id="veh-len" type="number" step="0.1" {...register('deckLengthFt')} />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="veh-wid">Deck Width (ft)</Label>
                <Input id="veh-wid" type="number" step="0.1" {...register('deckWidthFt')} />
              </div>
            </div>

            <label className="flex items-center gap-2 text-xs font-medium text-ink-primary">
              <input type="checkbox" {...register('isCovered')} />
              Covered / weatherproof cargo body
            </label>

            <div className="flex justify-end gap-2 border-t border-border-subtle pt-4">
              <Button variant="outline" size="sm" asChild>
                <Link to="/transporter/vehicles">Cancel</Link>
              </Button>
              <Button type="submit" size="sm" disabled={createVehicle.isPending}>
                <Truck className="h-4 w-4" />
                {createVehicle.isPending ? 'Saving...' : 'Register Vehicle'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
