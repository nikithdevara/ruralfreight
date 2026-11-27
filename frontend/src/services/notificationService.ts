import { MOCK_NOTIFICATIONS } from '@/data/mockLogistics';
import type { Notification, ServiceResult, UserRole } from '@/types';
import { simulateMockLatency } from './apiClient';

export const notificationService = {
  async listByRole(role: UserRole): Promise<ServiceResult<Notification[]>> {
    const items = MOCK_NOTIFICATIONS.filter((n) => n.recipientRole === role);
    return simulateMockLatency({
      data: items,
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },
};
