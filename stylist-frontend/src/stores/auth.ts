import { create } from "zustand";
import type { Profile } from "@/lib/types";
import { getProfile, getStoredTokens, logout as apiLogout } from "@/lib/api";

interface AuthState {
  profile: Profile | null;
  isAuthed: boolean;
  hydrated: boolean;
  setProfile: (p: Profile | null) => void;
  hydrate: () => Promise<void>;
  logout: () => void;
}

export const useAuth = create<AuthState>((set) => ({
  profile: null,
  isAuthed: false,
  hydrated: false,
  setProfile: (p) => set({ profile: p, isAuthed: !!p }),
  hydrate: async () => {
    const tokens = getStoredTokens();
    if (!tokens) { set({ hydrated: true }); return; }
    try {
      const p = await getProfile();
      set({ profile: p, isAuthed: true, hydrated: true });
    } catch {
      set({ hydrated: true });
    }
  },
  logout: () => { apiLogout(); set({ profile: null, isAuthed: false }); },
}));
