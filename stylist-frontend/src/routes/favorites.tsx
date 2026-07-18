import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { AppShell } from "@/components/layout/AppShell";
import { ProductCard } from "@/components/product/ProductCard";
import { BrandIcon } from "@/components/brand/BrandIcon";
import { FullScreenBrandLoader } from "@/components/brand/BrandLoader";
import { getFavorites } from "@/lib/api";
import { useAuth } from "@/stores/auth";

export const Route = createFileRoute("/favorites")({
  head: () => ({ meta: [{ title: "Favorites — Atelier" }] }),
  component: FavoritesPage,
});

function FavoritesPage() {
  const nav = useNavigate();
  const { hydrated, isAuthed, hydrate } = useAuth();
  useEffect(() => { if (!hydrated) hydrate(); }, [hydrated, hydrate]);
  useEffect(() => { if (hydrated && !isAuthed) nav({ to: "/auth" }); }, [hydrated, isAuthed, nav]);

  const q = useQuery({ queryKey: ["favorites"], queryFn: getFavorites, enabled: isAuthed });

  if (!hydrated) return <FullScreenBrandLoader />;

  return (
    <AppShell>
      <div className="mb-8">
        <p className="eyebrow">Saved</p>
        <h1 className="font-display text-3xl md:text-4xl mt-1">Favorites</h1>
      </div>
      {q.data && q.data.length === 0 ? (
        <div className="rounded-2xl hairline p-12 text-center">
          <BrandIcon size={48} className="mx-auto opacity-40" />
          <p className="mt-4 text-ink">Nothing saved yet — recommendations you love will show up here.</p>
          <Link to="/" className="mt-5 inline-flex rounded-full bg-accent px-5 py-2.5 text-sm text-primary-foreground">
            Browse picks
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-4">
          {q.data?.map(r => <ProductCard key={r.id} rec={r} />)}
        </div>
      )}
    </AppShell>
  );
}
