import { create } from 'zustand';
import { MOCK_USERS_BY_ROLE } from '@/data/mockUsers';
import {
  isFastApiMode,
  setAccessToken,
  setUnauthorizedHandler,
} from '@/services/apiClient';
import {
  authService,
  type LoginPayload,
  type RegisterPayload,
} from '@/services/authService';
import type { User, UserRole } from '@/types';

interface AuthState {
  user: User | null;
  isMockAuth: boolean;
  isAuthenticated: boolean;
  isInitialized: boolean;
  isLoading: boolean;
  signInAsMockRole: (role: UserRole) => void;
  switchMockRole: (role: UserRole) => void;
  login: (payload: LoginPayload) => Promise<User>;
  register: (payload: RegisterPayload) => Promise<User>;
  restoreSession: () => Promise<void>;
  signOut: () => Promise<void>;
}

const isDevMode = import.meta.env.DEV;
const fastApiActive = isFastApiMode();

let restoreInFlight: Promise<void> | null = null;

export const useAuthStore = create<AuthState>((set) => {
  setUnauthorizedHandler(() => {
    set({
      user: null,
      isMockAuth: false,
      isAuthenticated: false,
      isInitialized: true,
    });
  });

  return {
    user: !fastApiActive && isDevMode ? MOCK_USERS_BY_ROLE.business : null,
    isMockAuth: !fastApiActive && isDevMode,
    isAuthenticated: !fastApiActive && isDevMode,
    isInitialized: !fastApiActive,
    isLoading: false,

    signInAsMockRole: (role) => {
      if (fastApiActive || !isDevMode) return;
      set({
        user: MOCK_USERS_BY_ROLE[role],
        isMockAuth: true,
        isAuthenticated: true,
        isInitialized: true,
      });
    },

    switchMockRole: (role) => {
      if (fastApiActive || !isDevMode) return;
      set({
        user: MOCK_USERS_BY_ROLE[role],
        isMockAuth: true,
        isAuthenticated: true,
        isInitialized: true,
      });
    },

    login: async (payload) => {
      set({ isLoading: true });
      try {
        const user = await authService.login(payload);
        set({
          user,
          isMockAuth: false,
          isAuthenticated: true,
          isInitialized: true,
          isLoading: false,
        });
        return user;
      } catch (err) {
        set({ isLoading: false });
        throw err;
      }
    },

    register: async (payload) => {
      set({ isLoading: true });
      try {
        const user = await authService.register(payload);
        set({
          user,
          isMockAuth: false,
          isAuthenticated: true,
          isInitialized: true,
          isLoading: false,
        });
        return user;
      } catch (err) {
        set({ isLoading: false });
        throw err;
      }
    },

    restoreSession: async () => {
      if (!fastApiActive) {
        set({ isInitialized: true });
        return;
      }
      if (restoreInFlight) {
        return restoreInFlight;
      }
      restoreInFlight = (async () => {
        set({ isLoading: true });
        try {
          const user = await authService.restoreSession();
          set({
            user,
            isMockAuth: false,
            isAuthenticated: Boolean(user),
            isInitialized: true,
            isLoading: false,
          });
        } catch {
          setAccessToken(null);
          set({
            user: null,
            isMockAuth: false,
            isAuthenticated: false,
            isInitialized: true,
            isLoading: false,
          });
        } finally {
          restoreInFlight = null;
        }
      })();
      return restoreInFlight;
    },

    signOut: async () => {
      if (fastApiActive) {
        await authService.logout();
      } else {
        setAccessToken(null);
      }
      set({
        user: null,
        isMockAuth: false,
        isAuthenticated: false,
        isInitialized: true,
      });
    },
  };
});
