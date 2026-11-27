import { create } from 'zustand';

interface UiState {
  isSidebarCollapsed: boolean;
  isMobileNavOpen: boolean;
  toggleSidebarCollapsed: () => void;
  setMobileNavOpen: (open: boolean) => void;
}

export const useUiStore = create<UiState>((set) => ({
  isSidebarCollapsed: false,
  isMobileNavOpen: false,
  toggleSidebarCollapsed: () =>
    set((state) => ({ isSidebarCollapsed: !state.isSidebarCollapsed })),
  setMobileNavOpen: (open) => set({ isMobileNavOpen: open }),
}));
