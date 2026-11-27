import { mockDatabase } from '@/data/mockDatabase';
import { MOCK_LOCATIONS } from '@/data/mockLocations';
import type { CargoCategory, ServiceResult, Shipment, ShipmentStatus } from '@/types';
import { simulateMockLatency } from './apiClient';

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

export const shipmentService = {
  async list(): Promise<ServiceResult<Shipment[]>> {
    return simulateMockLatency({
      data: [...mockDatabase.shipments],
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async getById(id: string): Promise<ServiceResult<Shipment | null>> {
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

  async updateStatus(
    id: string,
    status: ShipmentStatus,
  ): Promise<ServiceResult<Shipment | null>> {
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
