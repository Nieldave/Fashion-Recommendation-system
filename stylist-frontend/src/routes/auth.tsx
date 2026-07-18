import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useState } from "react";
import { toast } from "sonner";
import { BrandIcon } from "@/components/brand/BrandIcon";
import { BrandLoader } from "@/components/brand/BrandLoader";
import { login, register } from "@/lib/api";
import { useAuth } from "@/stores/auth";

export const Route = createFileRoute("/auth")({
  head: () => ({ meta: [{ title: "Sign in — Atelier" }] }),
  component: AuthPage,
});

function AuthPage() {
  const nav = useNavigate();
  const setProfile = useAuth(s => s.setProfile);
  const [mode, setMode] = useState<"login" | "register">("register");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      const res = mode === "login" ? await login(email, password) : await register(email, password);
      setProfile(res.user);
      nav({ to: res.user.onboarding_complete ? "/" : "/onboarding" });
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Something went wrong");
    } finally { setBusy(false); }
  }

  return (
    <div className="min-h-screen grid place-items-center bg-canvas px-4">
      <div className="w-full max-w-sm">
        <div className="text-center mb-8">
          <BrandIcon size={64} className="mx-auto" />
          <h1 className="mt-5 font-display text-3xl">Atelier</h1>
          <p className="mt-1 text-sm text-muted-foreground">Your AI personal stylist</p>
        </div>

        <div className="rounded-2xl bg-card hairline p-6">
          <div className="mb-5 flex rounded-full bg-canvas p-1 hairline">
            {(["register","login"] as const).map(m => (
              <button key={m} type="button" onClick={() => setMode(m)}
                className={`flex-1 rounded-full py-1.5 text-sm transition-colors ${mode===m ? "bg-ink text-canvas" : "text-ink-soft"}`}
              >{m === "register" ? "Create account" : "Sign in"}</button>
            ))}
          </div>

          <form onSubmit={submit} className="space-y-3">
            <label className="block">
              <span className="eyebrow">Email</span>
              <input type="email" required value={email} onChange={(e)=>setEmail(e.target.value)}
                className="mt-1 w-full rounded-lg bg-canvas hairline px-3.5 py-2.5 text-sm outline-none focus:ring-2 focus:ring-ring" />
            </label>
            <label className="block">
              <span className="eyebrow">Password</span>
              <input type="password" required minLength={6} value={password} onChange={(e)=>setPassword(e.target.value)}
                className="mt-1 w-full rounded-lg bg-canvas hairline px-3.5 py-2.5 text-sm outline-none focus:ring-2 focus:ring-ring" />
            </label>
            <button type="submit" disabled={busy}
              className="w-full rounded-full bg-accent py-2.5 text-sm font-medium text-primary-foreground disabled:opacity-60">
              {busy ? <BrandLoader size={16} /> : (mode === "register" ? "Continue" : "Sign in")}
            </button>
          </form>

          <div className="my-4 flex items-center gap-3 text-xs text-muted-foreground">
            <div className="h-px flex-1 bg-line" /> or <div className="h-px flex-1 bg-line" />
          </div>
          <button type="button"
            onClick={() => toast("Google sign-in is coming soon")}
            className="w-full rounded-full hairline py-2.5 text-sm">
            Continue with Google
          </button>
        </div>
        <p className="mt-6 text-center text-xs text-muted-foreground">
          No storefront. No payments. Just styling — we hand off to Amazon when you're ready to buy.
        </p>
      </div>
    </div>
  );
}
