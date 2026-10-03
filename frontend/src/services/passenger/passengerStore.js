import { create } from 'zustand';
import { persist } from 'zustand/middleware';

const EMPTY = { phase: 'origin', origin: null, destination: null, request: null, accepted: null };

export const usePassengerStore = create(
  persist(
    (set, get) => ({
      owner: null,
      ...EMPTY,

      // اگر کاربر دیگری روی همین مرورگر لاگین کرد، وضعیت قبلی پاک می‌شود
      claim: (userId) => {
        if (get().owner !== userId) set({ ...EMPTY, owner: userId });
      },

      confirmOrigin: (origin) => set({ origin, phase: 'destination' }),
      backToOrigin: () => set({ phase: 'origin' }),
      startOffers: (destination, request) => set({ destination, request, phase: 'offers' }),
      setRequest: (request) => set({ request }),
      setAccepted: (match) => set({ phase: 'accepted', accepted: match }),
      reset: () => set({ ...EMPTY }),

      // برای Phase 5: offer.new / offer.gone
      addMatch: (match) =>
        set((s) => {
          if (!s.request || s.request.matches.some((m) => m.id === match.id)) return s;
          return { request: { ...s.request, matches: [...s.request.matches, match] } };
        }),
      removeMatch: (offerId) =>
        set((s) =>
          s.request
            ? { request: { ...s.request, matches: s.request.matches.filter((m) => m.id !== offerId) } }
            : s
        ),
      removeMatchByAuction: (auctionId) =>
        set((s) =>
          s.request
            ? { request: { ...s.request, matches: s.request.matches.filter((m) => m.auction_id !== auctionId) } }
            : s
        ),
    }),
    { name: 'hamsuo-passenger' }
  )
);