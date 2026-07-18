import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { Camera, ChevronRight, Check } from "lucide-react";
import { BrandIcon } from "@/components/brand/BrandIcon";
import { FullScreenBrandLoader } from "@/components/brand/BrandLoader";
import { updateMeasurements, updateProfile, uploadPhoto } from "@/lib/api";
import { useAuth } from "@/stores/auth";
import type { Occasion, StylePref } from "@/lib/types";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/onboarding")({
  head: () => ({ meta: [{ title: "Set up your profile — Atelier" }] }),
  component: Onboarding,
});

const STYLES: StylePref[] = ["Casual", "Formal", "Streetwear", "Minimal", "Oversized", "Old Money", "Gym", "Party"];
const OCCASIONS: Occasion[] = ["Office", "College", "Interview", "Wedding", "Vacation", "Gym", "Date", "Party"];
const COLORS = ["Ivory", "Black", "Camel", "Navy", "Sage", "Terracotta", "Blush", "Charcoal"];
const BRANDS = ["Everlane", "COS", "Aritzia", "Zara", "& Other Stories", "Reformation", "Uniqlo", "Madewell"];

function Onboarding() {
  const nav = useNavigate();
  const { profile, hydrated, hydrate, setProfile } = useAuth();
  useEffect(() => { if (!hydrated) hydrate(); }, [hydrated, hydrate]);
  useEffect(() => {
    if (hydrated && !profile) nav({ to: "/auth" });
  }, [hydrated, profile, nav]);

  const [step, setStep] = useState(0);
  const [busy, setBusy] = useState(false);

  // step state
  const fileRef = useRef<HTMLInputElement>(null);
  const [details, setDetails] = useState({ age: "", height: "", weight: "", occupation: "" });
  const [colors, setColors] = useState<string[]>([]);
  const [brands, setBrands] = useState<string[]>([]);
  const [budget, setBudget] = useState(200);
  const [styles, setStyles] = useState<StylePref[]>([]);
  const [occasions, setOccasions] = useState<Occasion[]>([]);
  const [meas, setMeas] = useState({ chest: "", waist: "", hip: "", shoulder: "" });

  if (!hydrated || !profile) return <FullScreenBrandLoader />;

  const total = 5;

  async function handlePhoto(file: File) {
    setBusy(true);
    try {
      const p = await uploadPhoto(file);
      setProfile(p);
      toast.success(`We picked up ${p.body_shape?.replace("_"," ")}. You can correct it any time in Profile.`);
      setStep(1);
    } catch {
      toast.error("We couldn't read that photo — try a well-lit shot with a plain background.");
    } finally { setBusy(false); }
  }

  async function saveDetails() {
    setBusy(true);
    try {
      const p = await updateProfile({
        age: details.age ? Number(details.age) : undefined,
        height_cm: details.height ? Number(details.height) : undefined,
        weight_kg: details.weight ? Number(details.weight) : undefined,
        occupation: details.occupation || undefined,
        gender: "female",
      });
      setProfile(p); setStep(2);
    } finally { setBusy(false); }
  }

  async function savePrefs() {
    setBusy(true);
    try {
      const p = await updateProfile({
        preferred_colors: colors, preferred_brands: brands,
        budget_min: Math.round(budget * 0.3), budget_max: budget, styles,
      });
      setProfile(p); setStep(3);
    } finally { setBusy(false); }
  }

  async function saveOccasions() {
    setBusy(true);
    try {
      const p = await updateProfile({ occasions });
      setProfile(p); setStep(4);
    } finally { setBusy(false); }
  }

  async function saveMeasurements(skip = false) {
    setBusy(true);
    try {
      let p = profile;
      if (!skip) {
        p = await updateMeasurements({
          chest: meas.chest ? Number(meas.chest) : undefined,
          waist: meas.waist ? Number(meas.waist) : undefined,
          hip: meas.hip ? Number(meas.hip) : undefined,
          shoulder: meas.shoulder ? Number(meas.shoulder) : undefined,
        });
      }
      p = await updateProfile({ onboarding_complete: true });
      setProfile(p);
      nav({ to: "/" });
    } finally { setBusy(false); }
  }

  return (
    <div className="min-h-screen bg-canvas">
      {busy && step === 0 && <FullScreenBrandLoader label="Reading your photo…" />}
      <header className="mx-auto max-w-2xl px-4 pt-8 pb-4 flex items-center gap-3">
        <BrandIcon size={32} />
        <div className="flex-1">
          <p className="eyebrow">Setup · {step + 1} of {total}</p>
          <div className="mt-1 h-1 rounded-full bg-line overflow-hidden">
            <div className="h-full bg-accent transition-all" style={{ width: `${((step + 1) / total) * 100}%` }} />
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-2xl px-4 py-6">
        {step === 0 && (
          <Card title="A full-length photo" desc="Front-facing, arms relaxed, plain background, in fitted clothes. We read shape and tone — no photo leaves your device in the demo.">
            <input ref={fileRef} type="file" accept="image/*" className="hidden"
              onChange={(e) => e.target.files?.[0] && handlePhoto(e.target.files[0])} />
            <div className="grid gap-3 sm:grid-cols-2">
              <button onClick={() => fileRef.current?.click()} className="rounded-2xl hairline p-6 text-center hover:bg-canvas-2">
                <Camera size={28} className="mx-auto text-accent" />
                <p className="mt-2 font-display text-lg">Upload photo</p>
                <p className="text-xs text-muted-foreground mt-1">JPG or PNG</p>
              </button>
              <button onClick={() => setStep(1)} className="rounded-2xl hairline p-6 text-center hover:bg-canvas-2">
                <p className="font-display text-lg">Skip for now</p>
                <p className="text-xs text-muted-foreground mt-1">You can add later in Profile</p>
              </button>
            </div>
          </Card>
        )}
        {step === 1 && (
          <Card title="A few details" desc="These sharpen fit and cut. All optional.">
            <div className="grid grid-cols-2 gap-3">
              <TextInput label="Age" value={details.age} onChange={v => setDetails(d => ({...d, age: v}))} type="number" />
              <TextInput label="Height (cm)" value={details.height} onChange={v => setDetails(d => ({...d, height: v}))} type="number" />
              <TextInput label="Weight (kg)" value={details.weight} onChange={v => setDetails(d => ({...d, weight: v}))} type="number" />
              <TextInput label="Occupation" value={details.occupation} onChange={v => setDetails(d => ({...d, occupation: v}))} />
            </div>
            <PrimaryButton onClick={saveDetails} busy={busy}>Continue</PrimaryButton>
          </Card>
        )}
        {step === 2 && (
          <Card title="Your taste" desc="Tap what feels like you — as many as you like.">
            <Section label="Colors"><Chips options={COLORS} value={colors} onChange={setColors} /></Section>
            <Section label="Brands you like"><Chips options={BRANDS} value={brands} onChange={setBrands} /></Section>
            <Section label="Styles"><Chips options={STYLES as unknown as string[]} value={styles} onChange={(v) => setStyles(v as StylePref[])} /></Section>
            <Section label={`Budget · up to $${budget}`}>
              <input type="range" min={60} max={800} step={10} value={budget}
                onChange={(e) => setBudget(Number(e.target.value))}
                className="w-full accent-[color:var(--accent)]" />
            </Section>
            <PrimaryButton onClick={savePrefs} busy={busy}>Continue</PrimaryButton>
          </Card>
        )}
        {step === 3 && (
          <Card title="Where you dress for" desc="Pick the occasions you actually shop for.">
            <Chips options={OCCASIONS as unknown as string[]} value={occasions} onChange={(v) => setOccasions(v as Occasion[])} />
            <PrimaryButton onClick={saveOccasions} busy={busy}>Continue</PrimaryButton>
          </Card>
        )}
        {step === 4 && (
          <Card title="Measurements" desc="Optional — improves fit accuracy. Skip if you don't have them handy.">
            <div className="grid grid-cols-2 gap-3">
              <TextInput label="Chest (cm)" value={meas.chest} onChange={v => setMeas(m => ({...m, chest: v}))} type="number" />
              <TextInput label="Waist (cm)" value={meas.waist} onChange={v => setMeas(m => ({...m, waist: v}))} type="number" />
              <TextInput label="Hip (cm)" value={meas.hip} onChange={v => setMeas(m => ({...m, hip: v}))} type="number" />
              <TextInput label="Shoulder (cm)" value={meas.shoulder} onChange={v => setMeas(m => ({...m, shoulder: v}))} type="number" />
            </div>
            <div className="flex gap-2">
              <button onClick={() => saveMeasurements(true)} disabled={busy}
                className="flex-1 rounded-full hairline py-2.5 text-sm">Skip</button>
              <button onClick={() => saveMeasurements(false)} disabled={busy}
                className="flex-1 rounded-full bg-accent py-2.5 text-sm text-primary-foreground disabled:opacity-60">
                {busy ? "Saving…" : "Finish"}
              </button>
            </div>
          </Card>
        )}
      </main>
    </div>
  );
}

function Card({ title, desc, children }: { title: string; desc: string; children: React.ReactNode }) {
  return (
    <section className="rounded-2xl bg-card hairline p-6 space-y-5">
      <div>
        <h2 className="font-display text-2xl leading-tight">{title}</h2>
        <p className="mt-1 text-sm text-muted-foreground">{desc}</p>
      </div>
      {children}
    </section>
  );
}
function Section({ label, children }: { label: string; children: React.ReactNode }) {
  return <div><p className="eyebrow mb-2">{label}</p>{children}</div>;
}
function TextInput({ label, value, onChange, type = "text" }: { label: string; value: string; onChange: (v: string) => void; type?: string }) {
  return (
    <label className="block">
      <span className="eyebrow">{label}</span>
      <input type={type} value={value} onChange={(e) => onChange(e.target.value)}
        className="mt-1 w-full rounded-lg bg-canvas hairline px-3.5 py-2.5 text-sm outline-none focus:ring-2 focus:ring-ring" />
    </label>
  );
}
function Chips({ options, value, onChange }: { options: string[]; value: string[]; onChange: (v: string[]) => void }) {
  return (
    <div className="flex flex-wrap gap-1.5">
      {options.map(o => {
        const on = value.includes(o);
        return (
          <button key={o} type="button"
            onClick={() => onChange(on ? value.filter(x => x !== o) : [...value, o])}
            className={cn("rounded-full px-3.5 py-1.5 text-xs hairline flex items-center gap-1.5",
              on ? "bg-accent-soft border-accent-soft text-ink" : "bg-canvas hover:bg-canvas-2")}>
            {on && <Check size={12} />}{o}
          </button>
        );
      })}
    </div>
  );
}
function PrimaryButton({ onClick, busy, children }: { onClick: () => void; busy: boolean; children: React.ReactNode }) {
  return (
    <button onClick={onClick} disabled={busy}
      className="w-full inline-flex items-center justify-center gap-1.5 rounded-full bg-accent py-2.5 text-sm font-medium text-primary-foreground disabled:opacity-60">
      {busy ? "Saving…" : <>{children}<ChevronRight size={16} /></>}
    </button>
  );
}
