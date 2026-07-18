import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { getRecommendations } from "@/lib/api";
import type { Category, Occasion } from "@/lib/types";
import { AppShell } from "@/components/layout/AppShell";
import { ProductCard } from "@/components/product/ProductCard";
import { BrandIcon } from "@/components/brand/BrandIcon";
import { FullScreenBrandLoader } from "@/components/brand/BrandLoader";
import { useAuth } from "@/stores/auth";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/")({ component: Home });

const CATEGORIES: Category[] = ["Tops", "Bottoms", "Dresses", "Ethnic Wear", "Jackets", "Footwear", "Accessories"];
const OCCASIONS: Occasion[] = ["Office", "College", "Interview", "Wedding", "Vacation", "Gym", "Date", "Party"];

function Home() {
  const nav = useNavigate();
  const { hydrated, isAuthed, profile, hydrate } = useAuth();
  useEffect(() => { if (!hydrated) hydrate(); }, [hydrated, hydrate]);
  useEffect(() => {
    if (!hydrated) return;
    if (!isAuthed) nav({ to: "/auth" });
    else if (profile && !profile.onboarding_complete) nav({ to: "/onboarding" });
  }, [hydrated, isAuthed, profile, nav]);

  const [category, setCategory] = useState<Category>("Dresses");
  const [occasion, setOccasion] = useState<Occasion | undefined>();
  const [budget, setBudget] = useState<number>(profile?.budget_max ?? 250);

  const ready = hydrated && isAuthed && profile?.onboarding_complete;
  const q = useQuery({
    queryKey: ["recommendations", category, occasion, budget],
    queryFn: () => getRecommendations({ category, occasion, budget }),
    enabled: !!ready,
    staleTime: 60_000,
  });

  const firstLoad = q.isLoading && !q.data;
  const items = useMemo(() => q.data ?? [], [q.data]);

  if (!hydrated || !isAuthed) return <FullScreenBrandLoader />;

  return (
    <AppShell>
      <section className="mb-8">
        <p className="eyebrow">Today</p>
        <h1 className="font-display text-3xl md:text-4xl text-ink leading-tight mt-1">
          Considered picks for you,<br className="hidden md:block" /> with the reasoning behind each.
        </h1>
      </section>

      <div className="mb-6 space-y-4">
        <div className="flex gap-2 overflow-x-auto pb-1 -mx-4 px-4 md:mx-0 md:px-0">
          {CATEGORIES.map(c => (
            <button key={c} onClick={() => setCategory(c)}
              className={cn(
                "shrink-0 rounded-full px-4 py-2 text-sm hairline transition-colors",
                category === c ? "bg-ink text-canvas border-ink" : "bg-canvas text-ink hover:bg-canvas-2",
              )}
            >{c}</button>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="eyebrow mr-1">Occasion</span>
          <button onClick={() => setOccasion(undefined)}
            className={cn("rounded-full px-3 py-1.5 text-xs hairline",
              !occasion ? "bg-accent-soft border-accent-soft" : "bg-canvas hover:bg-canvas-2")}>Any</button>
          {OCCASIONS.map(o => (
            <button key={o} onClick={() => setOccasion(o)}
              className={cn("rounded-full px-3 py-1.5 text-xs hairline",
                occasion === o ? "bg-accent-soft border-accent-soft" : "bg-canvas hover:bg-canvas-2")}>{o}</button>
          ))}
        </div>
        <div className="flex items-center gap-3">
          <span className="eyebrow">Budget</span>
          <input type="range" min={40} max={500} step={10} value={budget}
            onChange={(e) => setBudget(Number(e.target.value))}
            className="flex-1 max-w-xs accent-[color:var(--accent)]" />
          <span className="num text-sm text-ink">up to ${budget}</span>
        </div>
      </div>

      {firstLoad ? (
        <FullScreenBrandLoader label="Pulling picks for you…" />
      ) : q.isFetching ? (
        <SkeletonGrid />
      ) : items.length === 0 ? (
        <EmptyState />
      ) : (
        <div className="grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-4">
          {items.map(r => <ProductCard key={r.id} rec={r} />)}
        </div>
      )}
    </AppShell>
  );
}

function SkeletonGrid() {
  return (
    <div className="grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-4">
      {Array.from({ length: 8 }).map((_, i) => (
        <div key={i} className="rounded-2xl hairline overflow-hidden">
          <div className="aspect-[3/4] bg-canvas-2 animate-pulse" />
          <div className="p-4 space-y-2">
            <div className="h-3 w-16 bg-canvas-2 rounded animate-pulse" />
            <div className="h-4 w-32 bg-canvas-2 rounded animate-pulse" />
          </div>
        </div>
      ))}
    </div>
  );
}

function EmptyState() {
  return (
    <div className="rounded-2xl hairline p-12 text-center">
      <BrandIcon size={48} className="mx-auto opacity-40" />
      <p className="mt-4 text-ink">Nothing matched — try a wider budget or a different category.</p>
    </div>
  );
}
