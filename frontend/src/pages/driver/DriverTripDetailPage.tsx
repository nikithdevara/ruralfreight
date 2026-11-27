import { useRef, useState } from 'react';
import {
  AlertTriangle,
  Camera,
  CheckCircle2,
  KeyRound,
  MapPin,
  PenTool,
  Phone,
  Play,
  Truck,
} from 'lucide-react';
import { Link, useParams } from 'react-router-dom';
import { EmptyState } from '@/components/common/EmptyState';
import { PageHeader } from '@/components/common/PageHeader';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import type { DriverTripStop, StopConfirmationProof } from '@/data/mockDatabase';
import {
  useDriverTrip,
  useReportStopIssue,
  useUpdateDriverStopStatus,
  useUpdateDriverTripStatus,
} from '@/hooks/useDriverTrips';
import { cn } from '@/lib/utils';

export function DriverTripDetailPage() {
  const { id } = useParams();
  const { data, isLoading } = useDriverTrip(id);
  const updateTripStatus = useUpdateDriverTripStatus();
  const updateStopStatus = useUpdateDriverStopStatus();
  const reportIssue = useReportStopIssue();

  const [confirmingStop, setConfirmingStop] = useState<DriverTripStop | null>(null);
  const [proofMethod, setProofMethod] = useState<'otp' | 'photo' | 'signature'>('otp');
  const [otpValue, setOtpValue] = useState('');
  const [otpError, setOtpError] = useState('');
  const [photoName, setPhotoName] = useState('');
  const [recipientName, setRecipientName] = useState('');
  const [hasSigned, setHasSigned] = useState(false);

  const [issueStop, setIssueStop] = useState<DriverTripStop | null>(null);
  const [issueText, setIssueText] = useState('');

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const isDrawingRef = useRef(false);

  const trip = data?.data;

  const openConfirmation = (stop: DriverTripStop) => {
    setConfirmingStop(stop);
    setProofMethod('otp');
    setOtpValue('');
    setOtpError('');
    setPhotoName('');
    setRecipientName(stop.contactName);
    setHasSigned(false);
  };

  const handlePointerDown = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const rect = canvas.getBoundingClientRect();
    ctx.beginPath();
    ctx.moveTo(e.clientX - rect.left, e.clientY - rect.top);
    ctx.lineWidth = 2;
    ctx.lineCap = 'round';
    ctx.strokeStyle = '#17324D';
    isDrawingRef.current = true;
    setHasSigned(true);
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (!isDrawingRef.current) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const rect = canvas.getBoundingClientRect();
    ctx.lineTo(e.clientX - rect.left, e.clientY - rect.top);
    ctx.stroke();
  };

  const handlePointerUp = () => {
    isDrawingRef.current = false;
  };

  const clearSignature = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    setHasSigned(false);
  };

  const handleSubmitConfirmation = () => {
    if (!trip || !confirmingStop) return;

    if (proofMethod === 'otp') {
      if (otpValue.trim().length < 4) {
        setOtpError('Enter the 4-digit confirmation OTP.');
        return;
      }
      if (confirmingStop.podOtp && otpValue.trim() !== confirmingStop.podOtp) {
        setOtpError(`Invalid OTP. Demo OTP for this stop is ${confirmingStop.podOtp}.`);
        return;
      }
    }

    if (proofMethod === 'photo' && !photoName) {
      setOtpError('Please select or capture a cargo photo.');
      return;
    }

    if (proofMethod === 'signature' && !hasSigned) {
      setOtpError('Please capture recipient signature on the pad.');
      return;
    }

    const proof: StopConfirmationProof = {
      method: proofMethod,
      ...(proofMethod === 'otp' ? { otpEntered: otpValue.trim() } : {}),
      ...(proofMethod === 'photo' ? { photoName } : {}),
      ...(proofMethod === 'signature'
        ? {
            recipientName: recipientName.trim() || confirmingStop.contactName,
            signatureDataUrl: canvasRef.current?.toDataURL(),
          }
        : {}),
      confirmedAt: new Date().toLocaleTimeString([], {
        hour: '2-digit',
        minute: '2-digit',
      }),
    };

    updateStopStatus.mutate({
      tripId: trip.id,
      stopId: confirmingStop.id,
      status: 'completed',
      proof,
    });
    setConfirmingStop(null);
  };

  if (isLoading) {
    return <div className="h-48 animate-pulse rounded-lg bg-surface" />;
  }

  if (!trip) {
    return (
      <EmptyState
        icon={Truck}
        title="Trip Not Found"
        description="No assigned trip matches this identifier."
        action={
          <Button size="sm" asChild>
            <Link to="/driver/trips">Back to Assigned Trips</Link>
          </Button>
        }
      />
    );
  }

  return (
    <div className="space-y-5">
      <PageHeader
        title={`${trip.code} · Stop Execution`}
        description={`${trip.vehicleNumber} · ${trip.corridorLabel}`}
        actions={
          trip.status === 'assigned' ? (
            <Button
              size="sm"
              onClick={() =>
                updateTripStatus.mutate({ tripId: trip.id, status: 'in_progress' })
              }
            >
              <Play className="h-4 w-4" />
              Start Trip
            </Button>
          ) : (
            <StatusBadge status={trip.status} />
          )
        }
      />

      <div className="space-y-3">
        {trip.stops.map((stop) => (
          <Card key={stop.id}>
            <CardContent className="space-y-3 p-4">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="flex items-start gap-3">
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-navy text-xs font-semibold text-white">
                    {stop.sequence}
                  </span>
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant={stop.stopType === 'pickup' ? 'blue' : 'teal'}>
                        {stop.stopType === 'pickup' ? 'Pickup' : 'Delivery'}
                      </Badge>
                      <span className="text-sm font-semibold text-ink-primary">
                        {stop.businessName}
                      </span>
                    </div>
                    <p className="mt-1 flex items-center gap-1 text-xs text-ink-secondary">
                      <MapPin className="h-3.5 w-3.5 shrink-0" />
                      {stop.location.label}, {stop.location.town}
                    </p>
                  </div>
                </div>
                <Badge
                  variant={
                    stop.status === 'completed'
                      ? 'success'
                      : stop.status === 'arrived'
                        ? 'warning'
                        : 'neutral'
                  }
                >
                  {stop.status}
                </Badge>
              </div>

              <div className="rounded-md border border-border-subtle bg-canvas p-3 text-xs text-ink-secondary">
                <p className="font-medium text-ink-primary">{stop.cargoSummary}</p>
                <p className="mt-1">
                  Window: {stop.windowLabel} · Contact: {stop.contactName} (
                  <span className="inline-flex items-center gap-1">
                    <Phone className="h-3 w-3" />
                    {stop.contactPhone}
                  </span>
                  )
                </p>
              </div>

              {stop.confirmationProof && (
                <div className="rounded-md border border-success/25 bg-success-subtle px-3 py-2 text-xs text-ink-primary">
                  Confirmed via{' '}
                  <strong className="uppercase">{stop.confirmationProof.method}</strong>{' '}
                  at {stop.confirmationProof.confirmedAt}
                  {stop.confirmationProof.photoName
                    ? ` (${stop.confirmationProof.photoName})`
                    : ''}
                  {stop.confirmationProof.recipientName
                    ? ` · Signed by ${stop.confirmationProof.recipientName}`
                    : ''}
                </div>
              )}

              {stop.issueNote && (
                <div className="rounded-md border border-warning/30 bg-warning-subtle px-3 py-2 text-xs text-ink-primary">
                  <strong>Reported Issue:</strong> {stop.issueNote}
                </div>
              )}

              <div className="flex flex-wrap gap-2">
                {stop.status === 'pending' && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() =>
                      updateStopStatus.mutate({
                        tripId: trip.id,
                        stopId: stop.id,
                        status: 'arrived',
                      })
                    }
                  >
                    Mark Arrived
                  </Button>
                )}
                {stop.status !== 'completed' && (
                  <>
                    <Button size="sm" onClick={() => openConfirmation(stop)}>
                      <CheckCircle2 className="h-4 w-4" />
                      Confirm {stop.stopType === 'pickup' ? 'Pickup' : 'Delivery'}
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => {
                        setIssueStop(stop);
                        setIssueText(stop.issueNote ?? '');
                      }}
                    >
                      <AlertTriangle className="h-4 w-4 text-warning" />
                      Report Delay / Issue
                    </Button>
                  </>
                )}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* OTP / Photo / Signature Proof Confirmation Dialog */}
      <Dialog
        open={confirmingStop !== null}
        onOpenChange={(open) => !open && setConfirmingStop(null)}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>
              Confirm {confirmingStop?.stopType === 'pickup' ? 'Pickup' : 'Delivery'} —{' '}
              {confirmingStop?.businessName}
            </DialogTitle>
            <DialogDescription>
              Verify handoff using OTP, cargo photo, or recipient signature.
            </DialogDescription>
          </DialogHeader>

          <div className="mt-4 space-y-4">
            <div className="grid grid-cols-3 gap-2">
              {(
                [
                  { id: 'otp', label: 'OTP', icon: KeyRound },
                  { id: 'photo', label: 'Photo', icon: Camera },
                  { id: 'signature', label: 'Signature', icon: PenTool },
                ] as const
              ).map((m) => {
                const Icon = m.icon;
                return (
                  <button
                    key={m.id}
                    type="button"
                    onClick={() => {
                      setProofMethod(m.id);
                      setOtpError('');
                    }}
                    className={cn(
                      'flex items-center justify-center gap-1.5 rounded-lg border py-2 text-xs font-semibold',
                      proofMethod === m.id
                        ? 'border-navy bg-navy text-white'
                        : 'border-border-subtle bg-canvas text-ink-secondary',
                    )}
                  >
                    <Icon className="h-3.5 w-3.5" />
                    {m.label}
                  </button>
                );
              })}
            </div>

            {proofMethod === 'otp' && (
              <div className="space-y-1.5">
                <Label htmlFor="pod-otp">
                  4-Digit Handoff OTP (Demo OTP: {confirmingStop?.podOtp ?? '4821'})
                </Label>
                <Input
                  id="pod-otp"
                  maxLength={4}
                  placeholder="Enter 4-digit OTP"
                  value={otpValue}
                  onChange={(e) => {
                    setOtpValue(e.target.value);
                    setOtpError('');
                  }}
                />
              </div>
            )}

            {proofMethod === 'photo' && (
              <div className="space-y-2">
                <Label htmlFor="pod-photo">Upload / Capture Cargo Photo</Label>
                <Input
                  id="pod-photo"
                  type="file"
                  accept="image/*"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    setPhotoName(file ? file.name : '');
                    setOtpError('');
                  }}
                />
                {photoName && (
                  <p className="text-xs text-success">Selected: {photoName}</p>
                )}
              </div>
            )}

            {proofMethod === 'signature' && (
              <div className="space-y-3">
                <div className="space-y-1">
                  <Label htmlFor="pod-recipient">Recipient Name</Label>
                  <Input
                    id="pod-recipient"
                    value={recipientName}
                    onChange={(e) => setRecipientName(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <div className="flex items-center justify-between">
                    <Label>Recipient Signature</Label>
                    <button
                      type="button"
                      onClick={clearSignature}
                      className="text-xs font-medium text-blue hover:underline"
                    >
                      Clear
                    </button>
                  </div>
                  <canvas
                    ref={canvasRef}
                    width={420}
                    height={130}
                    onPointerDown={handlePointerDown}
                    onPointerMove={handlePointerMove}
                    onPointerUp={handlePointerUp}
                    onPointerLeave={handlePointerUp}
                    className="w-full touch-none rounded-lg border border-border-subtle bg-canvas"
                  />
                </div>
              </div>
            )}

            {otpError && <p className="text-xs text-error">{otpError}</p>}
          </div>

          <DialogFooter>
            <Button variant="outline" size="sm" onClick={() => setConfirmingStop(null)}>
              Cancel
            </Button>
            <Button size="sm" onClick={handleSubmitConfirmation}>
              Complete Confirmation
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Report Delay / Issue Dialog */}
      <Dialog
        open={issueStop !== null}
        onOpenChange={(open) => !open && setIssueStop(null)}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Report Delay or Issue</DialogTitle>
            <DialogDescription>
              Log loading delays or route issues for {issueStop?.location.label}.
            </DialogDescription>
          </DialogHeader>
          <div className="mt-3 space-y-2">
            <Label htmlFor="stop-issue-note">Details</Label>
            <Textarea
              id="stop-issue-note"
              placeholder="e.g., Mandi loading gate delay (~20 mins)"
              value={issueText}
              onChange={(e) => setIssueText(e.target.value)}
            />
          </div>
          <DialogFooter>
            <Button variant="outline" size="sm" onClick={() => setIssueStop(null)}>
              Cancel
            </Button>
            <Button
              size="sm"
              onClick={() => {
                if (!trip || !issueStop || !issueText.trim()) return;
                reportIssue.mutate({
                  tripId: trip.id,
                  stopId: issueStop.id,
                  issueNote: issueText.trim(),
                });
                setIssueStop(null);
              }}
            >
              Submit Report
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
