import { MOCK_USERS_BY_ROLE } from '@/data/mockUsers';
import type { MockSession, UserRole } from '@/types';
import { simulateMockLatency } from './apiClient';

/**
 * Development-only mock authentication service.
 * Designed to be replaced by FastAPI JWT/session endpoints without UI changes.
 */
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
};
