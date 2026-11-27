import { mockDatabase } from '@/data/mockDatabase';
import type { ServiceResult, Vehicle, VehicleStatus, VehicleType } from '@/types';
import { simulateMockLatency } from './apiClient';

export interface CreateVehicleInput {
  registrationNumber: string;
  modelName: string;
  vehicleType: VehicleType;
  maxWeightKg: number;
  maxVolumeCubicM: number;
  deckLengthFt: number;
  deckWidthFt: number;
  isCovered: boolean;
  baseTown: string;
}

export const vehicleService = {
  async list(): Promise<ServiceResult<Vehicle[]>> {
    return simulateMockLatency({
      data: [...mockDatabase.vehicles],
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async create(input: CreateVehicleInput): Promise<ServiceResult<Vehicle>> {
    const created: Vehicle = {
      id: `veh-${Date.now()}`,
      transporterId: 'trn-01',
      registrationNumber: input.registrationNumber.toUpperCase(),
      modelName: input.modelName,
      vehicleType: input.vehicleType,
      capacity: {
        maxWeightKg: input.maxWeightKg,
        maxVolumeCubicM: input.maxVolumeCubicM,
        deckLengthFt: input.deckLengthFt,
        deckWidthFt: input.deckWidthFt,
        isCovered: input.isCovered,
      },
      baseTown: input.baseTown,
      currentCoordinates: { lat: 16.3067, lng: 80.4365 },
      status: 'available',
    };

    mockDatabase.vehicles = [created, ...mockDatabase.vehicles];

    return simulateMockLatency({
      data: created,
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async updateStatus(
    id: string,
    status: VehicleStatus,
  ): Promise<ServiceResult<Vehicle | null>> {
    let updated: Vehicle | null = null;
    mockDatabase.vehicles = mockDatabase.vehicles.map((v) => {
      if (v.id === id) {
        updated = { ...v, status };
        return updated;
      }
      return v;
    });
    return simulateMockLatency({
      data: updated,
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },
};
