import { useState } from 'react';
import { zodResolver } from '@hookform/resolvers/zod';
import { ArrowLeft, ArrowRight, Check, PackagePlus } from 'lucide-react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate } from 'react-router-dom';
import { z } from 'zod';
import { PageHeader } from '@/components/common/PageHeader';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select } from '@/components/ui/select';
import { useCreateShipment } from '@/hooks/useShipments';
import { cn } from '@/lib/utils';

const shipmentSchema = z.object({
  title: z.string().min(3, 'Enter a concise shipment title'),
  cargoCategory: z.enum([
    'agri_produce',
    'packaged_goods',
    'textile_bales',
    'farm_inputs',
    'perishable',
  ]),
  cargoDescription: z.string().min(5, 'Describe the cargo contents'),
  packageCount: z.coerce.number().min(1, 'At least 1 package is required'),
  packageUnit: z.enum(['bags', 'crates', 'cartons', 'bales', 'pallets']),
  pickupLocationKey: z.string().min(1),
  pickupDate: z.string().min(1, 'Select a pickup date'),
  pickupWindow: z.string().min(1),
  dropLocationKey: z.string().min(1),
  deliveryDate: z.string().min(1, 'Select a delivery date'),
  weightKg: z.coerce.number().min(10, 'Minimum weight is 10 kg').max(10000),
  lengthCm: z.coerce.number().min(10),
  widthCm: z.coerce.number().min(10),
  heightCm: z.coerce.number().min(10),
  requiresCoveredBody: z.boolean(),
  isStackable: z.boolean(),
});

type ShipmentFormValues = z.infer<typeof shipmentSchema>;

const STEPS = [
  'Shipment Info',
  'Pickup',
  'Delivery',
  'Cargo Specs',
  'Review',
];

const HUB_OPTIONS = [
  { key: 'gunturYard', label: 'Guntur Mirchi Yard (Guntur)' },
  { key: 'tenaliMarket', label: 'Tenali Rice & Grain Mandi (Tenali)' },
  { key: 'vijayawadaHub', label: 'Vijayawada Autonagar Hub (Vijayawada)' },
  { key: 'mangalagiriTextile', label: 'Mangalagiri Handloom Cluster (Mangalagiri)' },
  { key: 'narasaraopetAgro', label: 'Narasaraopet Agro Depot (Narasaraopet)' },
];

export function CreateShipmentPage() {
  const navigate = useNavigate();
  const [step, setStep] = useState(0);
  const createShipment = useCreateShipment();

  const {
    register,
    watch,
    trigger,
    handleSubmit,
    formState: { errors },
  } = useForm<ShipmentFormValues>({
    resolver: zodResolver(shipmentSchema) as never,
    defaultValues: {
      title: 'Turmeric & Chilli Consignment',
      cargoCategory: 'agri_produce',
      cargoDescription: 'Dry gunny-bagged produce ready for palletized loading',
      packageCount: 12,
      packageUnit: 'bags',
      pickupLocationKey: 'gunturYard',
      pickupDate: '2026-11-29',
      pickupWindow: '08:00 AM – 11:00 AM',
      dropLocationKey: 'vijayawadaHub',
      deliveryDate: '2026-11-29',
      weightKg: 380,
      lengthCm: 120,
      widthCm: 100,
      heightCm: 110,
      requiresCoveredBody: true,
      isStackable: true,
    },
  });

  const values = watch();
  const calculatedVolume = (
    (Number(values.lengthCm || 0) *
      Number(values.widthCm || 0) *
      Number(values.heightCm || 0)) /
    1_000_000
  ).toFixed(2);

  const handleNext = async () => {
    const fieldsByStep: Array<Array<keyof ShipmentFormValues>> = [
      ['title', 'cargoCategory', 'cargoDescription', 'packageCount', 'packageUnit'],
      ['pickupLocationKey', 'pickupDate', 'pickupWindow'],
      ['dropLocationKey', 'deliveryDate'],
      ['weightKg', 'lengthCm', 'widthCm', 'heightCm'],
    ];
    const valid = await trigger(fieldsByStep[step]);
    if (valid) setStep((prev) => Math.min(prev + 1, STEPS.length - 1));
  };

  const onSubmit = async (formData: ShipmentFormValues) => {
    const res = await createShipment.mutateAsync(formData);
    navigate(`/business/shipments/${res.data.id}`);
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <PageHeader
        title="Create Shipment"
        description="Submit cargo details so RuralFreight can identify compatible corridor pools."
        actions={
          <Button variant="outline" size="sm" asChild>
            <Link to="/business/shipments">
              <ArrowLeft className="h-4 w-4" />
              My Shipments
            </Link>
          </Button>
        }
      />

      <div className="grid grid-cols-5 gap-2">
        {STEPS.map((label, idx) => (
          <button
            key={label}
            type="button"
            onClick={() => idx <= step && setStep(idx)}
            className={cn(
              'flex flex-col items-start rounded-lg border p-2.5 text-left transition-colors',
              idx === step
                ? 'border-blue bg-blue-subtle/60'
                : idx < step
                  ? 'border-teal/40 bg-teal-subtle/40'
                  : 'border-border-subtle bg-surface opacity-70',
            )}
          >
            <span className="flex h-5 w-5 items-center justify-center rounded-full bg-navy text-[10px] font-semibold text-white">
              {idx < step ? <Check className="h-3 w-3" /> : idx + 1}
            </span>
            <span className="mt-1.5 text-[11px] font-semibold text-ink-primary">
              {label}
            </span>
          </button>
        ))}
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">
            Step {step + 1}: {STEPS[step]}
          </CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
            {step === 0 && (
              <div className="space-y-4">
                <div className="space-y-1.5">
                  <Label htmlFor="shp-title">Shipment Title</Label>
                  <Input id="shp-title" {...register('title')} />
                  {errors.title && (
                    <p className="text-xs text-error">{errors.title.message}</p>
                  )}
                </div>
                <div className="grid gap-4 sm:grid-cols-3">
                  <div className="space-y-1.5">
                    <Label htmlFor="shp-cat">Cargo Category</Label>
                    <Select id="shp-cat" {...register('cargoCategory')}>
                      <option value="agri_produce">Agri Produce</option>
                      <option value="packaged_goods">Packaged Goods</option>
                      <option value="textile_bales">Textile Bales</option>
                      <option value="farm_inputs">Farm Inputs</option>
                      <option value="perishable">Perishable</option>
                    </Select>
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="shp-count">Package Count</Label>
                    <Input id="shp-count" type="number" {...register('packageCount')} />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="shp-unit">Unit</Label>
                    <Select id="shp-unit" {...register('packageUnit')}>
                      <option value="bags">Bags</option>
                      <option value="crates">Crates</option>
                      <option value="cartons">Cartons</option>
                      <option value="bales">Bales</option>
                      <option value="pallets">Pallets</option>
                    </Select>
                  </div>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="shp-desc">Cargo Description</Label>
                  <Input id="shp-desc" {...register('cargoDescription')} />
                  {errors.cargoDescription && (
                    <p className="text-xs text-error">
                      {errors.cargoDescription.message}
                    </p>
                  )}
                </div>
              </div>
            )}

            {step === 1 && (
              <div className="space-y-4">
                <div className="space-y-1.5">
                  <Label htmlFor="shp-pickup">Pickup Hub / Yard</Label>
                  <Select id="shp-pickup" {...register('pickupLocationKey')}>
                    {HUB_OPTIONS.map((h) => (
                      <option key={h.key} value={h.key}>
                        {h.label}
                      </option>
                    ))}
                  </Select>
                </div>
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="shp-pdate">Preferred Pickup Date</Label>
                    <Input id="shp-pdate" type="date" {...register('pickupDate')} />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="shp-pwin">Pickup Time Window</Label>
                    <Select id="shp-pwin" {...register('pickupWindow')}>
                      <option value="06:00 AM – 09:00 AM">06:00 AM – 09:00 AM</option>
                      <option value="08:00 AM – 11:00 AM">08:00 AM – 11:00 AM</option>
                      <option value="02:00 PM – 05:00 PM">02:00 PM – 05:00 PM</option>
                    </Select>
                  </div>
                </div>
              </div>
            )}

            {step === 2 && (
              <div className="space-y-4">
                <div className="space-y-1.5">
                  <Label htmlFor="shp-drop">Destination Hub</Label>
                  <Select id="shp-drop" {...register('dropLocationKey')}>
                    {HUB_OPTIONS.map((h) => (
                      <option key={h.key} value={h.key}>
                        {h.label}
                      </option>
                    ))}
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="shp-ddate">Target Delivery Date</Label>
                  <Input id="shp-ddate" type="date" {...register('deliveryDate')} />
                </div>
              </div>
            )}

            {step === 3 && (
              <div className="space-y-4">
                <div className="grid gap-4 sm:grid-cols-4">
                  <div className="space-y-1.5">
                    <Label htmlFor="shp-weight">Total Weight (kg)</Label>
                    <Input id="shp-weight" type="number" {...register('weightKg')} />
                    {errors.weightKg && (
                      <p className="text-xs text-error">{errors.weightKg.message}</p>
                    )}
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="shp-len">Length (cm)</Label>
                    <Input id="shp-len" type="number" {...register('lengthCm')} />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="shp-wid">Width (cm)</Label>
                    <Input id="shp-wid" type="number" {...register('widthCm')} />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="shp-hei">Height (cm)</Label>
                    <Input id="shp-hei" type="number" {...register('heightCm')} />
                  </div>
                </div>
                <div className="rounded-lg border border-border-subtle bg-canvas p-3 text-xs text-ink-secondary">
                  Calculated Cargo Volume:{' '}
                  <strong className="text-ink-primary tabular-nums">
                    {calculatedVolume} m³
                  </strong>
                </div>
                <div className="flex flex-wrap gap-6 text-xs">
                  <label className="flex items-center gap-2 font-medium text-ink-primary">
                    <input type="checkbox" {...register('requiresCoveredBody')} />
                    Requires covered vehicle body
                  </label>
                  <label className="flex items-center gap-2 font-medium text-ink-primary">
                    <input type="checkbox" {...register('isStackable')} />
                    Cargo is stackable
                  </label>
                </div>
              </div>
            )}

            {step === 4 && (
              <div className="space-y-3 rounded-lg border border-border-subtle bg-canvas p-4 text-xs">
                <p className="text-sm font-semibold text-ink-primary">
                  {values.title}
                </p>
                <div className="grid gap-2 sm:grid-cols-2">
                  <div>
                    <span className="text-ink-secondary">Pickup: </span>
                    <span className="font-medium">
                      {HUB_OPTIONS.find((h) => h.key === values.pickupLocationKey)?.label}
                    </span>
                  </div>
                  <div>
                    <span className="text-ink-secondary">Delivery: </span>
                    <span className="font-medium">
                      {HUB_OPTIONS.find((h) => h.key === values.dropLocationKey)?.label}
                    </span>
                  </div>
                  <div>
                    <span className="text-ink-secondary">Weight &amp; Volume: </span>
                    <span className="font-medium tabular-nums">
                      {values.weightKg} kg · {calculatedVolume} m³
                    </span>
                  </div>
                  <div>
                    <span className="text-ink-secondary">Packages: </span>
                    <span className="font-medium tabular-nums">
                      {values.packageCount} {values.packageUnit}
                    </span>
                  </div>
                </div>
              </div>
            )}

            <div className="flex items-center justify-between border-t border-border-subtle pt-4">
              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={step === 0}
                onClick={() => setStep((prev) => Math.max(0, prev - 1))}
              >
                <ArrowLeft className="h-4 w-4" />
                Previous
              </Button>

              {step < STEPS.length - 1 ? (
                <Button type="button" size="sm" onClick={handleNext}>
                  Next Step
                  <ArrowRight className="h-4 w-4" />
                </Button>
              ) : (
                <Button
                  type="submit"
                  size="sm"
                  disabled={createShipment.isPending}
                >
                  <PackagePlus className="h-4 w-4" />
                  {createShipment.isPending ? 'Submitting...' : 'Submit Shipment'}
                </Button>
              )}
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
