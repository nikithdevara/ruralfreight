import { mockDatabase, type AdminUserRecord } from '@/data/mockDatabase';
import type { ServiceResult, UserRole } from '@/types';
import { apiRequest, isFastApiMode, simulateMockLatency } from './apiClient';

interface BackendAdminUserOut {
  id: string;
  fullName: string;
  email: string;
  phone: string;
  role: UserRole;
  isActive: boolean;
  verificationStatus: 'verified' | 'pending' | 'rejected';
  createdAt: string;
}

function mapAdminUser(u: BackendAdminUserOut): AdminUserRecord {
  const parts = u.fullName.trim().split(/\s+/).filter(Boolean);
  const initials =
    parts.length >= 2
      ? `${parts[0]![0]}${parts[parts.length - 1]![0]}`.toUpperCase()
      : (parts[0] ?? 'RF').slice(0, 2).toUpperCase();
  return {
    id: u.id,
    fullName: u.fullName,
    email: u.email,
    phone: u.phone,
    role: u.role,
    organizationName: u.role.toUpperCase(),
    locationLabel: 'Andhra Pradesh',
    avatarInitials: initials,
    isActive: u.isActive,
    createdAt: u.createdAt,
    verificationStatus: u.verificationStatus,
    documentRef: `USR-${u.id.slice(0, 8).toUpperCase()}`,
  };
}

export const adminService = {
  async listUsers(): Promise<ServiceResult<AdminUserRecord[]>> {
    if (isFastApiMode()) {
      const users = await apiRequest<BackendAdminUserOut[]>('/admin/users');
      return {
        data: users.map(mapAdminUser),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    return simulateMockLatency({
      data: [...mockDatabase.adminUsers],
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async updateVerification(
    userId: string,
    verificationStatus: AdminUserRecord['verificationStatus'],
  ): Promise<ServiceResult<AdminUserRecord | null>> {
    if (isFastApiMode()) {
      const updated = await apiRequest<BackendAdminUserOut>(
        `/admin/users/${userId}/verification`,
        {
          method: 'PATCH',
          body: { verificationStatus },
        },
      );
      return {
        data: mapAdminUser(updated),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    let updated: AdminUserRecord | null = null;
    mockDatabase.adminUsers = mockDatabase.adminUsers.map((u) => {
      if (u.id === userId) {
        updated = { ...u, verificationStatus };
        return updated;
      }
      return u;
    });
    return simulateMockLatency({
      data: updated,
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },
};
