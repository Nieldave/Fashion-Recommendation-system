import { create } from "zustand";
import { persist } from "zustand/middleware";

interface SettingsState {
  darkMode: boolean;
  units: "cm" | "in";
  notifications: boolean;
  language: string;
  setDarkMode: (v: boolean) => void;
  setUnits: (u: "cm" | "in") => void;
  setNotifications: (v: boolean) => void;
  setLanguage: (l: string) => void;
}

export const useSettings = create<SettingsState>()(
  persist(
    (set) => ({
      darkMode: false, units: "cm", notifications: true, language: "en",
      setDarkMode: (darkMode) => set({ darkMode }),
      setUnits: (units) => set({ units }),
      setNotifications: (notifications) => set({ notifications }),
      setLanguage: (language) => set({ language }),
    }),
    { name: "stylist.settings" },
  ),
);
