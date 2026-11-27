import { mockDatabase, type AdminUserRecord } from '@/data/mockDatabase';
import type { ServiceResult } from '@/types';
import { simulateMockLatency } from './apiClient';

export const adminService = {
  async listUsers(): Promise<ServiceResult<AdminUserRecord[]>> {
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
