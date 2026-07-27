import { create } from "zustand";

import type { User } from "@/lib/types";

interface AuthState {
  accessToken: string | null;
  user: User | null;
  isBootstrapping: boolean;
  setAuth: (accessToken: string, user: User) => void;
  clearAuth: () => void;
}

// Access tokens live in memory only, never in localStorage — a stray XSS
// payload can't read the JS heap of a page reload the way it can localStorage.
// The refresh token is an httpOnly cookie the JS layer never touches at all.
export const useAuthStore = create<AuthState>((set) => ({
  accessToken: null,
  user: null,
  isBootstrapping: true,
  setAuth: (accessToken, user) => set({ accessToken, user, isBootstrapping: false }),
  clearAuth: () => set({ accessToken: null, user: null, isBootstrapping: false }),
}));
