import { MOCK_NOTIFICATIONS } from '@/data/mockLogistics';
import type {
  Notification,
  NotificationSeverity,
  ServiceResult,
  UserRole,
} from '@/types';
import { apiRequest, isFastApiMode, simulateMockLatency } from './apiClient';

interface BackendNotificationResponse {
  id: string;
  user_id: string;
  notification_type: string;
  title: string;
  message: string;
  entity_type: string;
  entity_id: string;
  is_read: boolean;
  read_at: string | null;
  created_at: string;
}

function mapSeverity(notificationType: string): NotificationSeverity {
  if (notificationType.includes('reject') || notificationType.includes('cancel')) {
    return 'warning';
  }
  if (
    notificationType.includes('accept') ||
    notificationType.includes('approv') ||
    notificationType.includes('assign')
  ) {
    return 'success';
  }
  return 'info';
}

export function mapBackendNotification(
  n: BackendNotificationResponse,
  role: UserRole = 'business',
): Notification {
  return {
    id: n.id,
    recipientRole: role,
    title: n.title,
    message: n.message,
    severity: mapSeverity(n.notification_type),
    isRead: n.is_read,
    createdAt: n.created_at,
  };
}

export const notificationService = {
  async listByRole(role: UserRole): Promise<ServiceResult<Notification[]>> {
    if (isFastApiMode()) {
      const items = await apiRequest<BackendNotificationResponse[]>('/notifications');
      return {
        data: items.map((item) => mapBackendNotification(item, role)),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    const items = MOCK_NOTIFICATIONS.filter((n) => n.recipientRole === role);
    return simulateMockLatency({
      data: items,
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async markRead(id: string, role: UserRole = 'business'): Promise<Notification> {
    const updated = await apiRequest<BackendNotificationResponse>(
      `/notifications/${id}/read`,
      { method: 'PATCH' },
    );
    return mapBackendNotification(updated, role);
  },
};
