import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export const useAuthStore = create(
  persist(
    (set) => ({
      access: null,
      refresh: null,
      userId: null,
      role: null,
      user: null,
      setSession: ({ access, refresh, user, role }) =>
        set({ access, refresh, userId: user, role: role?.toLowerCase() }),
      setUser: (user) => set({ user }),
      setRole: (role) => set({ role: role?.toLowerCase() }),
      logout: () =>
        set({ access: null, refresh: null, userId: null, role: null, user: null }),
    }),
    { name: 'hamsuo-auth' }
  )
);