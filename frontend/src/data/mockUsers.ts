import type { User, UserRole } from '@/types';

export const MOCK_USERS_BY_ROLE: Record<UserRole, User> = {
  business: {
    id: 'usr-biz-01',
    fullName: 'Ramesh Naidu',
    email: 'ramesh@gunturspices.in',
    phone: '+91 98480 11223',
    role: 'business',
    organizationName: 'Sri Lakshmi Chilli & Spice Traders',
    locationLabel: 'Guntur, AP',
    avatarInitials: 'RN',
    isActive: true,
    createdAt: '2026-10-01T09:00:00Z',
  },
  transporter: {
    id: 'usr-trn-01',
    fullName: 'Srinivas Rao',
    email: 'ops@krishnalogistics.in',
    phone: '+91 98491 44556',
    role: 'transporter',
    organizationName: 'Krishna Valley Fleet Operators',
    locationLabel: 'Vijayawada, AP',
    avatarInitials: 'SR',
    isActive: true,
    createdAt: '2026-09-18T11:30:00Z',
  },
  driver: {
    id: 'usr-drv-01',
    fullName: 'Venkatesh Babu',
    email: 'venkatesh.driver@ruralfreight.demo',
    phone: '+91 97012 77889',
    role: 'driver',
    organizationName: 'AP-07-TX-4821 · Tata Ace Gold',
    locationLabel: 'Tenali Corridor',
    avatarInitials: 'VB',
    isActive: true,
    createdAt: '2026-10-05T07:15:00Z',
  },
  admin: {
    id: 'usr-adm-01',
    fullName: 'Ananya Sharma',
    email: 'ananya.admin@ruralfreight.demo',
    phone: '+91 90001 33445',
    role: 'admin',
    organizationName: 'RuralFreight Network Operations',
    locationLabel: 'Andhra Pradesh Hub',
    avatarInitials: 'AS',
    isActive: true,
    createdAt: '2026-08-12T08:00:00Z',
  },
};

export const ROLE_LABELS: Record<UserRole, string> = {
  business: 'Business Owner',
  transporter: 'Transporter',
  driver: 'Driver',
  admin: 'Platform Admin',
};

export const ROLE_HOME_PATHS: Record<UserRole, string> = {
  business: '/business/dashboard',
  transporter: '/transporter/dashboard',
  driver: '/driver/dashboard',
  admin: '/admin/dashboard',
};
