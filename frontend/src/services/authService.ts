import { MOCK_USERS_BY_ROLE } from '@/data/mockUsers';
import type { MockSession, User, UserRole } from '@/types';
import {
  apiRequest,
  isFastApiMode,
  refreshAccessToken,
  setAccessToken,
  simulateMockLatency,
} from './apiClient';

interface BackendUserOut {
  id: string;
  fullName: string;
  email: string;
  phone: string;
  role: UserRole;
  isActive: boolean;
  verificationStatus: string;
  createdAt: string;
}

interface BackendAuthTokenResponse {
  accessToken: string;
  refreshToken: string;
  tokenType: string;
  user: BackendUserOut;
}

interface BackendBusinessProfile {
  name: string;
  town: string;
  district: string;
}

interface BackendTransporterProfile {
  companyName: string;
  baseTown: string;
}

interface BackendDriverProfile {
  licenseNumber: string;
  homeTown: string;
}

export interface RegisterPayload {
  accountType: 'business' | 'transporter' | 'driver';
  fullName: string;
  email: string;
  phone: string;
  password: string;
  organizationOrVehicle: string;
  town: string;
  district?: string;
  pincode?: string;
}

export interface LoginPayload {
  identifier: string;
  password: string;
}

function computeInitials(fullName: string): string {
  const parts = fullName.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return 'RF';
  if (parts.length === 1) return parts[0]!.slice(0, 2).toUpperCase();
  return `${parts[0]![0]}${parts[parts.length - 1]![0]}`.toUpperCase();
}

async function hydrateUserProfile(backendUser: BackendUserOut): Promise<User> {
  let organizationName =
    backendUser.role === 'admin' ? 'RuralFreight Operations' : backendUser.fullName;
  let locationLabel = 'Andhra Pradesh';

  try {
    if (backendUser.role === 'business') {
      const profile = await apiRequest<BackendBusinessProfile>('/businesses/me');
      organizationName = profile.name;
      locationLabel = `${profile.town}, ${profile.district}`;
    } else if (backendUser.role === 'transporter') {
      const profile = await apiRequest<BackendTransporterProfile>('/transporters/me');
      organizationName = profile.companyName;
      locationLabel = profile.baseTown;
    } else if (backendUser.role === 'driver') {
      const profile = await apiRequest<BackendDriverProfile>('/drivers/me');
      organizationName = `License ${profile.licenseNumber}`;
      locationLabel = profile.homeTown;
    }
  } catch {
    // Profile lookup is supplementary display metadata; keep core user session intact
  }

  return {
    id: backendUser.id,
    fullName: backendUser.fullName,
    email: backendUser.email,
    phone: backendUser.phone,
    role: backendUser.role,
    organizationName,
    locationLabel,
    avatarInitials: computeInitials(backendUser.fullName),
    isActive: backendUser.isActive,
    createdAt: backendUser.createdAt,
  };
}

export const authService = {
  async createMockSession(role: UserRole): Promise<MockSession> {
    if (!import.meta.env.DEV) {
      throw new Error('Mock authentication is restricted to development mode.');
    }
    const user = MOCK_USERS_BY_ROLE[role];
    return simulateMockLatency({
      user,
      isMockAuth: true,
      issuedAt: new Date().toISOString(),
    });
  },

  async login(payload: LoginPayload): Promise<User> {
    const response = await apiRequest<BackendAuthTokenResponse>('/auth/login', {
      method: 'POST',
      body: payload,
      skipAuth: true,
      skipRefresh: true,
    });
    setAccessToken(response.accessToken);
    return hydrateUserProfile(response.user);
  },

  async register(payload: RegisterPayload): Promise<User> {
    const response = await apiRequest<BackendAuthTokenResponse>('/auth/register', {
      method: 'POST',
      body: {
        ...payload,
        district: payload.district ?? 'Guntur',
        pincode: payload.pincode ?? '522001',
      },
      skipAuth: true,
      skipRefresh: true,
    });
    setAccessToken(response.accessToken);
    return hydrateUserProfile(response.user);
  },

  async logout(): Promise<void> {
    if (!isFastApiMode()) return;
    try {
      await apiRequest<{ message: string }>('/auth/logout', {
        method: 'POST',
        skipAuth: true,
        skipRefresh: true,
      });
    } finally {
      setAccessToken(null);
    }
  },

  async getCurrentUser(): Promise<User> {
    const backendUser = await apiRequest<BackendUserOut>('/auth/me');
    return hydrateUserProfile(backendUser);
  },

  async restoreSession(): Promise<User | null> {
    if (!isFastApiMode()) return null;
    const token = await refreshAccessToken();
    if (!token) return null;
    try {
      return await this.getCurrentUser();
    } catch {
      setAccessToken(null);
      return null;
    }
  },
};
