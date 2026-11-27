export type UserRole = 'business' | 'transporter' | 'driver' | 'admin';

export interface User {
  id: string;
  fullName: string;
  email: string;
  phone: string;
  role: UserRole;
  organizationName: string;
  locationLabel: string;
  avatarInitials: string;
  isActive: boolean;
  createdAt: string;
}

export interface MockSession {
  user: User;
  isMockAuth: true;
  issuedAt: string;
}
