import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { AppShell } from "@/components/layout/AppShell";
import { FullScreenBrandLoader } from "@/components/brand/BrandLoader";
import { submitBodyShapeFeedback, updateProfile } from "@/lib/api";
import { useAuth } from "@/stores/auth";
import type { BodyShape } from "@/lib/types";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/profile")({
  head: () => ({ meta: [{ title: "Profile — Atelier" }] }),
  component: ProfilePage,
});

const SHAPES: BodyShape[] = ["hourglass", "pear", "inverted_triangle", "apple", "rectangle"];

function ProfilePage() {
  const nav = useNavigate();
  const { hydrated, isAuthed, profile, hydrate, setProfile } = useAuth();
  useEffect(() => { if (!hydrated) hydrate(); }, [hydrated, hydrate]);
  useEffect(() => { if (hydrated && !isAuthed) nav({ to: "/auth" }); }, [hydrated, isAuthed, nav]);

  const [editingShape, setEditingShape] = useState(false);
  const [busy, setBusy] = useState(false);

  if (!hydrated || !profile) return <FullScreenBrandLoader />;

  const confidence = profile.body_shape_confidence ?? 0;
  const lowConfidence = confidence < 0.6 && !!profile.body_shape;

  async function correctShape(shape: BodyShape) {
    if (!profile?.latest_measurement_log_id) {
      const p = await updateProfile({ body_shape: shape, body_shape_confidence: 1 });
      setProfile(p);
    } else {
      setBusy(true);
      try {
        const p = await submitBodyShapeFeedback(profile.latest_measurement_log_id, shape);
        setProfile(p);
        toast.success("Updated — future picks will reflect that");
      } finally { setBusy(false); }
    }
    setEditingShape(false);
  }

  return (
    <AppShell>
      <div className="mb-8">
        <p className="eyebrow">You</p>
        <h1 className="font-display text-3xl md:text-4xl mt-1">Profile</h1>
        <p className="text-sm text-muted-foreground mt-1">{profile.email}</p>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Panel title="Body shape">
          {profile.body_shape ? (
            <>
              <div className="flex items-center justify-between">
                <p className="font-display text-2xl capitalize">{profile.body_shape.replace("_"," ")}</p>
                <ConfidenceRing value={confidence} />
              </div>
              {lowConfidence && !editingShape && (
                <button onClick={() => setEditingShape(true)}
                  className="mt-3 text-sm text-accent underline underline-offset-4">Not quite right?</button>
              )}
              {editingShape && (
                <div className="mt-4">
                  <p className="eyebrow mb-2">Pick your shape</p>
                  <div className="flex flex-wrap gap-1.5">
                    {SHAPES.map(s => (
                      <button key={s} disabled={busy} onClick={() => correctShape(s)}
                        className={cn("rounded-full px-3.5 py-1.5 text-xs hairline capitalize",
                          profile.body_shape === s ? "bg-accent-soft border-accent-soft" : "bg-canvas hover:bg-canvas-2")}>
                        {s.replace("_"," ")}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </>
          ) : (
            <p className="text-sm text-muted-foreground">No shape detected yet — upload a photo in onboarding.</p>
          )}
        </Panel>

        <Panel title="Skin tone">
          <p className="font-display text-2xl capitalize">{profile.skin_tone ?? "—"}</p>
        </Panel>

        <Panel title="Budget">
          <p className="font-display text-2xl num">${profile.budget_min} – ${profile.budget_max}</p>
        </Panel>

        <Panel title="Measurements">
          <dl className="grid grid-cols-2 gap-2 text-sm">
            {(["chest","waist","hip","shoulder"] as const).map(k => (
              <div key={k} className="flex justify-between">
                <dt className="capitalize text-muted-foreground">{k}</dt>
                <dd className="num">{profile.measurements?.[k] ?? "—"}{profile.measurements?.[k] ? " cm" : ""}</dd>
              </div>
            ))}
          </dl>
        </Panel>

        <Panel title="Styles" className="md:col-span-2">
          <div className="flex flex-wrap gap-1.5">
            {profile.styles.length ? profile.styles.map(s => (
              <span key={s} className="rounded-full bg-accent-soft px-3 py-1 text-xs">{s}</span>
            )) : <p className="text-sm text-muted-foreground">None yet</p>}
          </div>
        </Panel>

        <Panel title="Occasions" className="md:col-span-2">
          <div className="flex flex-wrap gap-1.5">
            {profile.occasions.length ? profile.occasions.map(o => (
              <span key={o} className="rounded-full bg-accent-soft px-3 py-1 text-xs">{o}</span>
            )) : <p className="text-sm text-muted-foreground">None yet</p>}
          </div>
        </Panel>
      </div>
    </AppShell>
  );
}

function Panel({ title, children, className }: { title: string; children: React.ReactNode; className?: string }) {
  return (
    <section className={cn("rounded-2xl bg-card hairline p-5", className)}>
      <p className="eyebrow mb-3">{title}</p>
      {children}
    </section>
  );
}

function ConfidenceRing({ value }: { value: number }) {
  const pct = Math.round(value * 100);
  const c = 2 * Math.PI * 16;
  return (
    <div className="relative h-11 w-11 grid place-items-center">
      <svg width={44} height={44} viewBox="0 0 44 44">
        <circle cx={22} cy={22} r={16} stroke="var(--line)" strokeWidth={3} fill="none" />
        <circle cx={22} cy={22} r={16} stroke="var(--accent)" strokeWidth={3} fill="none"
          strokeLinecap="round" strokeDasharray={c}
          strokeDashoffset={c * (1 - value)} transform="rotate(-90 22 22)" />
      </svg>
      <span className="absolute text-[10px] num text-ink-soft">{pct}%</span>
    </div>
  );
}
