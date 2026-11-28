import { mockDatabase } from '@/data/mockDatabase';
import { MOCK_LOCATIONS } from '@/data/mockLocations';
import type {
  CargoCategory,
  PaginatedResponse,
  ServiceResult,
  Shipment,
  ShipmentStatus,
} from '@/types';
import { apiRequest, isFastApiMode, simulateMockLatency } from './apiClient';

export interface CreateShipmentInput {
  title: string;
  cargoCategory: CargoCategory;
  cargoDescription: string;
  packageCount: number;
  packageUnit: 'bags' | 'crates' | 'cartons' | 'bales' | 'pallets';
  pickupLocationKey: string;
  dropLocationKey: string;
  pickupDate: string;
  pickupWindow: string;
  deliveryDate: string;
  weightKg: number;
  lengthCm: number;
  widthCm: number;
  heightCm: number;
  requiresCoveredBody: boolean;
  isStackable: boolean;
}

export interface UpdateShipmentInput {
  title?: string;
  pickupAddress?: string;
  dropAddress?: string;
  priority?: 'low' | 'normal' | 'urgent';
  status?: 'draft' | 'submitted';
}

interface BackendShipmentCargoOut {
  id: string;
  description: string;
  category: CargoCategory;
  weightKg: number;
  lengthCm: number;
  widthCm: number;
  heightCm: number;
  volumeM3: number;
  packageCount: number;
  packageUnit: 'bags' | 'crates' | 'cartons' | 'bales' | 'pallets';
  isStackable: boolean;
  requiresCoveredBody: boolean;
  handlingNotes: string | null;
}

interface BackendShipmentOut {
  id: string;
  referenceCode: string;
  businessId: string;
  title: string;
  pickupLabel: string;
  pickupAddress: string;
  pickupTown: string;
  pickupLat: number | null;
  pickupLng: number | null;
  dropLabel: string;
  dropAddress: string;
  dropTown: string;
  dropLat: number | null;
  dropLng: number | null;
  pickupWindowStart: string;
  pickupWindowEnd: string;
  deliveryDeadline: string;
  priority: string;
  estimatedSoloCostInr: number;
  status: ShipmentStatus;
  cargo: BackendShipmentCargoOut;
  createdAt: string;
}

function mapShipmentOut(s: BackendShipmentOut): Shipment {
  return {
    id: s.id,
    referenceCode: s.referenceCode,
    businessId: s.businessId,
    businessName: s.title,
    pickupLocation: {
      id: `${s.id}-pickup`,
      label: s.pickupLabel,
      addressLine: s.pickupAddress,
      town: s.pickupTown,
      district: s.pickupTown,
      state: 'Andhra Pradesh',
      pincode: '522001',
      coordinates: {
        lat: s.pickupLat ?? 16.3067,
        lng: s.pickupLng ?? 80.4365,
      },
    },
    dropLocation: {
      id: `${s.id}-drop`,
      label: s.dropLabel,
      addressLine: s.dropAddress,
      town: s.dropTown,
      district: s.dropTown,
      state: 'Andhra Pradesh',
      pincode: '520001',
      coordinates: {
        lat: s.dropLat ?? 16.5062,
        lng: s.dropLng ?? 80.648,
      },
    },
    cargo: {
      id: s.cargo.id,
      description: s.cargo.description,
      category: s.cargo.category,
      weightKg: s.cargo.weightKg,
      volumeCubicM: s.cargo.volumeM3,
      packageCount: s.cargo.packageCount,
      packageUnit: s.cargo.packageUnit,
      isStackable: s.cargo.isStackable,
      requiresCoveredBody: s.cargo.requiresCoveredBody,
    },
    pickupWindowStart: s.pickupWindowStart,
    pickupWindowEnd: s.pickupWindowEnd,
    deliveryDeadline: s.deliveryDeadline,
    estimatedSoloCostInr: s.estimatedSoloCostInr,
    status: s.status,
    createdAt: s.createdAt,
  };
}

function parsePickupHours(windowText: string): { start: string; end: string } {
  if (windowText.includes('11:00')) return { start: '11:00:00Z', end: '14:00:00Z' };
  if (windowText.includes('14:00')) return { start: '14:00:00Z', end: '17:00:00Z' };
  return { start: '07:00:00Z', end: '10:00:00Z' };
}

export const shipmentService = {
  async list(): Promise<ServiceResult<Shipment[]>> {
    if (isFastApiMode()) {
      const page = await apiRequest<PaginatedResponse<BackendShipmentOut>>(
        '/shipments?page=1&pageSize=100',
      );
      return {
        data: page.items.map(mapShipmentOut),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    return simulateMockLatency({
      data: [...mockDatabase.shipments],
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async getById(id: string): Promise<ServiceResult<Shipment | null>> {
    if (isFastApiMode()) {
      const item = await apiRequest<BackendShipmentOut>(`/shipments/${id}`);
      return {
        data: mapShipmentOut(item),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    const found = mockDatabase.shipments.find((s) => s.id === id) ?? null;
    return simulateMockLatency({
      data: found,
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async create(input: CreateShipmentInput): Promise<ServiceResult<Shipment>> {
    const pickup = MOCK_LOCATIONS[input.pickupLocationKey] ?? MOCK_LOCATIONS.gunturYard!;
    const drop = MOCK_LOCATIONS[input.dropLocationKey] ?? MOCK_LOCATIONS.vijayawadaHub!;

    if (isFastApiMode()) {
      const hours = parsePickupHours(input.pickupWindow);
      const created = await apiRequest<BackendShipmentOut>('/shipments', {
        method: 'POST',
        body: {
          title: input.title,
          pickupLabel: pickup.label,
          pickupAddress: pickup.addressLine,
          pickupTown: pickup.town,
          pickupLat: pickup.coordinates.lat,
          pickupLng: pickup.coordinates.lng,
          dropLabel: drop.label,
          dropAddress: drop.addressLine,
          dropTown: drop.town,
          dropLat: drop.coordinates.lat,
          dropLng: drop.coordinates.lng,
          pickupWindowStart: `${input.pickupDate}T${hours.start}`,
          pickupWindowEnd: `${input.pickupDate}T${hours.end}`,
          deliveryDeadline: `${input.deliveryDate}T18:00:00Z`,
          priority: 'normal',
          submitImmediately: true,
          cargo: {
            description: `${input.title} — ${input.cargoDescription}`,
            category: input.cargoCategory,
            weightKg: input.weightKg,
            lengthCm: input.lengthCm,
            widthCm: input.widthCm,
            heightCm: input.heightCm,
            packageCount: input.packageCount,
            packageUnit: input.packageUnit,
            isStackable: input.isStackable,
            requiresCoveredBody: input.requiresCoveredBody,
          },
        },
      });
      return {
        data: mapShipmentOut(created),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    const volumeCubicM = Number(
      ((input.lengthCm * input.widthCm * input.heightCm) / 1_000_000).toFixed(2),
    );
    const seq = 2404 + mockDatabase.shipments.length;
    const estimatedSoloCostInr = Math.max(1200, Math.round(input.weightKg * 4.2));

    const created: Shipment = {
      id: `shp-${Date.now()}`,
      referenceCode: `RF-${pickup.town.slice(0, 3).toUpperCase()}-${seq}`,
      businessId: 'biz-01',
      businessName: 'Sri Lakshmi Chilli & Spice Traders',
      pickupLocation: pickup,
      dropLocation: drop,
      cargo: {
        id: `crg-${Date.now()}`,
        description: `${input.title} — ${input.cargoDescription}`,
        category: input.cargoCategory,
        weightKg: input.weightKg,
        volumeCubicM,
        packageCount: input.packageCount,
        packageUnit: input.packageUnit,
        isStackable: input.isStackable,
        requiresCoveredBody: input.requiresCoveredBody,
      },
      pickupWindowStart: `${input.pickupDate}T08:00:00Z`,
      pickupWindowEnd: `${input.pickupDate}T11:00:00Z`,
      deliveryDeadline: `${input.deliveryDate}T18:00:00Z`,
      estimatedSoloCostInr,
      status: 'submitted',
      createdAt: new Date().toISOString(),
    };

    mockDatabase.shipments = [created, ...mockDatabase.shipments];

    return simulateMockLatency({
      data: created,
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async update(
    id: string,
    input: UpdateShipmentInput,
  ): Promise<ServiceResult<Shipment | null>> {
    if (isFastApiMode()) {
      const updated = await apiRequest<BackendShipmentOut>(`/shipments/${id}`, {
        method: 'PATCH',
        body: input,
      });
      return {
        data: mapShipmentOut(updated),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    let updated: Shipment | null = null;
    mockDatabase.shipments = mockDatabase.shipments.map((s) => {
      if (s.id === id) {
        updated = { ...s, ...(input.status ? { status: input.status } : {}) };
        return updated;
      }
      return s;
    });
    return simulateMockLatency({
      data: updated,
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async updateStatus(
    id: string,
    status: ShipmentStatus,
  ): Promise<ServiceResult<Shipment | null>> {
    if (isFastApiMode()) {
      if (status === 'cancelled') {
        const cancelled = await apiRequest<BackendShipmentOut>(
          `/shipments/${id}/cancel`,
          {
            method: 'POST',
            body: { remarks: 'Cancelled from RuralFreight portal' },
          },
        );
        return {
          data: mapShipmentOut(cancelled),
          source: 'api',
          generatedAt: new Date().toISOString(),
        };
      }
      const updated = await apiRequest<BackendShipmentOut>(`/shipments/${id}`, {
        method: 'PATCH',
        body: { status },
      });
      return {
        data: mapShipmentOut(updated),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    let updated: Shipment | null = null;
    mockDatabase.shipments = mockDatabase.shipments.map((s) => {
      if (s.id === id) {
        updated = { ...s, status };
        return updated;
      }
      return s;
    });
    return simulateMockLatency({
      data: updated,
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },
};
