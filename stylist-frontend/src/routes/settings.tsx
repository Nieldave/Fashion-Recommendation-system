import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { AppShell } from "@/components/layout/AppShell";
import { useAuth } from "@/stores/auth";
import { useSettings } from "@/stores/settings";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/settings")({
  head: () => ({ meta: [{ title: "Settings — Atelier" }] }),
  component: SettingsPage,
});

function SettingsPage() {
  const nav = useNavigate();
  const logout = useAuth(s => s.logout);
  const s = useSettings();

  function doLogout() {
    logout();
    nav({ to: "/auth" });
  }

  return (
    <AppShell>
      <div className="mb-8">
        <p className="eyebrow">Preferences</p>
        <h1 className="font-display text-3xl md:text-4xl mt-1">Settings</h1>
      </div>

      <div className="space-y-3 max-w-2xl">
        <Row label="Dark mode" desc="Match the studio to your room">
          <Toggle on={s.darkMode} onChange={s.setDarkMode} />
        </Row>
        <Row label="Measurement units">
          <div className="flex rounded-full bg-canvas p-1 hairline">
            {(["cm","in"] as const).map(u => (
              <button key={u} onClick={() => s.setUnits(u)}
                className={cn("px-3.5 py-1 rounded-full text-xs",
                  s.units === u ? "bg-ink text-canvas" : "text-ink-soft")}>{u}</button>
            ))}
          </div>
        </Row>
        <Row label="Notifications" desc="Occasional emails when we find new picks">
          <Toggle on={s.notifications} onChange={s.setNotifications} />
        </Row>
        <Row label="Language">
          <select value={s.language} onChange={(e) => s.setLanguage(e.target.value)}
            className="rounded-lg bg-canvas hairline px-3 py-1.5 text-sm">
            <option value="en">English</option>
            <option value="es">Español</option>
            <option value="fr">Français</option>
          </select>
        </Row>

        <div className="pt-4">
          <p className="eyebrow mb-2">Account</p>
          <div className="rounded-2xl bg-card hairline divide-y divide-line">
            <button onClick={() => toast("Coming soon")} className="w-full text-left px-5 py-4 text-sm hover:bg-canvas-2">
              Change password <span className="text-xs text-muted-foreground ml-2">Coming soon</span>
            </button>
            <button onClick={() => toast("Coming soon")} className="w-full text-left px-5 py-4 text-sm hover:bg-canvas-2">
              Delete account <span className="text-xs text-muted-foreground ml-2">Coming soon</span>
            </button>
            <button onClick={doLogout} className="w-full text-left px-5 py-4 text-sm text-accent hover:bg-canvas-2">
              Log out
            </button>
          </div>
        </div>
      </div>
    </AppShell>
  );
}

function Row({ label, desc, children }: { label: string; desc?: string; children: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between rounded-2xl bg-card hairline px-5 py-4">
      <div>
        <p className="text-sm text-ink">{label}</p>
        {desc && <p className="text-xs text-muted-foreground mt-0.5">{desc}</p>}
      </div>
      {children}
    </div>
  );
}

function Toggle({ on, onChange }: { on: boolean; onChange: (v: boolean) => void }) {
  return (
    <button role="switch" aria-checked={on} onClick={() => onChange(!on)}
      className={cn("h-6 w-11 rounded-full transition-colors relative",
        on ? "bg-accent" : "bg-line")}>
      <span className={cn("absolute top-0.5 h-5 w-5 rounded-full bg-white transition-transform",
        on ? "translate-x-[22px]" : "translate-x-0.5")} />
    </button>
  );
}
