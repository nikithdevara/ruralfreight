import { mockDatabase } from '@/data/mockDatabase';
import type {
  PaginatedResponse,
  ServiceResult,
  Vehicle,
  VehicleStatus,
  VehicleType,
} from '@/types';
import { apiRequest, isFastApiMode, simulateMockLatency } from './apiClient';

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
  latitude?: number;
  longitude?: number;
}

export interface UpdateVehicleInput {
  modelName?: string;
  maxWeightKg?: number;
  maxVolumeCubicM?: number;
  availableWeightKg?: number;
  availableVolumeM3?: number;
  isCovered?: boolean;
  baseTown?: string;
  isActive?: boolean;
}

interface BackendVehicleOut {
  id: string;
  transporterId: string;
  registrationNumber: string;
  modelName: string;
  vehicleType: VehicleType;
  maxWeightKg: number;
  maxVolumeM3: number;
  availableWeightKg: number;
  availableVolumeM3: number;
  deckLengthFt: number;
  deckWidthFt: number;
  isCovered: boolean;
  baseTown: string;
  latitude: number | null;
  longitude: number | null;
  status: VehicleStatus;
  isActive: boolean;
  createdAt: string;
}

function mapVehicleOut(v: BackendVehicleOut): Vehicle {
  return {
    id: v.id,
    transporterId: v.transporterId,
    registrationNumber: v.registrationNumber,
    modelName: v.modelName,
    vehicleType: v.vehicleType,
    capacity: {
      maxWeightKg: v.maxWeightKg,
      maxVolumeCubicM: v.maxVolumeM3,
      deckLengthFt: v.deckLengthFt,
      deckWidthFt: v.deckWidthFt,
      isCovered: v.isCovered,
    },
    baseTown: v.baseTown,
    currentCoordinates: {
      lat: v.latitude ?? 16.3067,
      lng: v.longitude ?? 80.4365,
    },
    status: v.status,
  };
}

export const vehicleService = {
  async list(): Promise<ServiceResult<Vehicle[]>> {
    if (isFastApiMode()) {
      const page = await apiRequest<PaginatedResponse<BackendVehicleOut>>(
        '/vehicles?page=1&pageSize=100',
      );
      return {
        data: page.items.map(mapVehicleOut),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    return simulateMockLatency({
      data: [...mockDatabase.vehicles],
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async getById(id: string): Promise<ServiceResult<Vehicle | null>> {
    if (isFastApiMode()) {
      const item = await apiRequest<BackendVehicleOut>(`/vehicles/${id}`);
      return {
        data: mapVehicleOut(item),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    const found = mockDatabase.vehicles.find((v) => v.id === id) ?? null;
    return simulateMockLatency({
      data: found,
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async create(input: CreateVehicleInput): Promise<ServiceResult<Vehicle>> {
    if (isFastApiMode()) {
      const created = await apiRequest<BackendVehicleOut>('/vehicles', {
        method: 'POST',
        body: {
          registrationNumber: input.registrationNumber,
          modelName: input.modelName,
          vehicleType: input.vehicleType,
          maxWeightKg: input.maxWeightKg,
          maxVolumeM3: input.maxVolumeCubicM,
          deckLengthFt: input.deckLengthFt,
          deckWidthFt: input.deckWidthFt,
          isCovered: input.isCovered,
          baseTown: input.baseTown,
          latitude: input.latitude ?? null,
          longitude: input.longitude ?? null,
        },
      });
      return {
        data: mapVehicleOut(created),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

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

  async update(
    id: string,
    input: UpdateVehicleInput,
  ): Promise<ServiceResult<Vehicle | null>> {
    if (isFastApiMode()) {
      const updated = await apiRequest<BackendVehicleOut>(`/vehicles/${id}`, {
        method: 'PATCH',
        body: {
          modelName: input.modelName,
          maxWeightKg: input.maxWeightKg,
          maxVolumeM3: input.maxVolumeCubicM,
          availableWeightKg: input.availableWeightKg,
          availableVolumeM3: input.availableVolumeM3,
          isCovered: input.isCovered,
          baseTown: input.baseTown,
          isActive: input.isActive,
        },
      });
      return {
        data: mapVehicleOut(updated),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    let updated: Vehicle | null = null;
    mockDatabase.vehicles = mockDatabase.vehicles.map((v) => {
      if (v.id === id) {
        updated = { ...v, ...(input.baseTown ? { baseTown: input.baseTown } : {}) };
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

  async updateStatus(
    id: string,
    status: VehicleStatus,
  ): Promise<ServiceResult<Vehicle | null>> {
    if (isFastApiMode()) {
      const updated = await apiRequest<BackendVehicleOut>(`/vehicles/${id}/status`, {
        method: 'PATCH',
        body: { status },
      });
      return {
        data: mapVehicleOut(updated),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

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
