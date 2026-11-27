import { create } from 'zustand';
import { MOCK_USERS_BY_ROLE } from '@/data/mockUsers';
import type { User, UserRole } from '@/types';

interface AuthState {
  user: User | null;
  isMockAuth: boolean;
  isAuthenticated: boolean;
  signInAsMockRole: (role: UserRole) => void;
  switchMockRole: (role: UserRole) => void;
  signOut: () => void;
}

const isDevMode = import.meta.env.DEV;

export const useAuthStore = create<AuthState>((set) => ({
  user: isDevMode ? MOCK_USERS_BY_ROLE.business : null,
  isMockAuth: isDevMode,
  isAuthenticated: isDevMode,
  signInAsMockRole: (role) => {
    if (!isDevMode) return;
    set({
      user: MOCK_USERS_BY_ROLE[role],
      isMockAuth: true,
      isAuthenticated: true,
    });
  },
  switchMockRole: (role) => {
    if (!isDevMode) return;
    set({
      user: MOCK_USERS_BY_ROLE[role],
      isMockAuth: true,
      isAuthenticated: true,
    });
  },
  signOut: () => {
    set({
      user: null,
      isMockAuth: false,
      isAuthenticated: false,
    });
  },
}));
