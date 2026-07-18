import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Heart, ExternalLink, Star } from "lucide-react";
import type { Recommendation } from "@/lib/types";
import { ScoreBreakdown } from "./ScoreBreakdown";
import { cn } from "@/lib/utils";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { addFavorite, getFavorites, removeFavorite, submitFeedback } from "@/lib/api";
import { toast } from "sonner";
import { BrandLoader } from "@/components/brand/BrandLoader";

interface Props { rec: Recommendation; }

export function ProductCard({ rec }: Props) {
  const [open, setOpen] = useState(false);
  const [fit, setFit] = useState<"tight" | "perfect" | "loose" | null>(null);
  const [rating, setRating] = useState(0);
  const qc = useQueryClient();

  const favs = useQuery({ queryKey: ["favorites"], queryFn: getFavorites });
  const isFav = favs.data?.some(f => f.id === rec.id) ?? false;

  const toggleFav = useMutation({
    mutationFn: async () => isFav ? removeFavorite(rec.id) : addFavorite(rec),
    onMutate: async () => {
      await qc.cancelQueries({ queryKey: ["favorites"] });
      const prev = qc.getQueryData(["favorites"]);
      qc.setQueryData(["favorites"], (old: Recommendation[] | undefined) => {
        const list = old ?? [];
        return isFav ? list.filter(f => f.id !== rec.id) : [{ ...rec, favorited_at: new Date().toISOString() }, ...list];
      });
      return { prev };
    },
    onError: (_e, _v, ctx) => {
      qc.setQueryData(["favorites"], ctx?.prev);
      toast.error("Couldn't update favorites");
    },
    onSettled: () => { qc.invalidateQueries({ queryKey: ["favorites"] }); },
  });

  const feedback = useMutation({
    mutationFn: submitFeedback,
    onSuccess: () => toast.success("Thanks — that sharpens future picks"),
  });

  return (
    <motion.article
      layout
      className="group relative overflow-hidden rounded-2xl bg-card hairline transition-shadow hover:shadow-[0_1px_2px_rgba(31,27,24,0.04),0_12px_32px_-16px_rgba(31,27,24,0.15)]"
    >
      <button
        type="button"
        onClick={() => setOpen(o => !o)}
        className="block w-full text-left focus:outline-none focus-visible:ring-2 focus-visible:ring-ring rounded-2xl"
        aria-expanded={open}
      >
        <div className="relative aspect-[3/4] overflow-hidden bg-canvas-2">
          <img
            src={rec.image_url}
            alt={rec.title}
            loading="lazy"
            className="h-full w-full object-cover transition-transform duration-700 group-hover:scale-[1.03]"
          />
          <button
            type="button"
            onClick={(e) => { e.stopPropagation(); toggleFav.mutate(); }}
            aria-label={isFav ? "Remove from favorites" : "Save to favorites"}
            className="absolute right-3 top-3 grid h-9 w-9 place-items-center rounded-full bg-canvas/85 backdrop-blur hairline transition-transform active:scale-95"
          >
            <Heart size={16} className={cn(isFav ? "fill-accent text-accent" : "text-ink")} />
          </button>
        </div>
        <div className="p-4 space-y-3">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="eyebrow">{rec.brand}</p>
              <h3 className="font-display text-lg leading-tight text-ink truncate">{rec.title}</h3>
            </div>
            <p className="num text-ink font-medium shrink-0">${rec.price}</p>
          </div>
          <div className="flex items-center justify-between gap-3">
            <ScoreBreakdown data={rec.score_breakdown} />
            <div className="flex items-center gap-1 text-xs text-muted-foreground">
              <Star size={12} className="fill-current" />
              <span className="num">{rec.rating.toFixed(1)}</span>
            </div>
          </div>
          {rec.why[0] && (
            <p className="text-[13px] leading-snug text-ink-soft">
              <span className="eyebrow mr-1.5">Why</span>{rec.why[0]}
            </p>
          )}
        </div>
      </button>

      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            key="expand"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.28, ease: [0.16, 1, 0.3, 1] }}
            className="border-t border-line"
          >
            <div className="p-4 space-y-4">
              <div>
                <p className="eyebrow mb-2">Full match breakdown</p>
                <ScoreBreakdown data={rec.score_breakdown} size="md" showLabels />
              </div>
              <div>
                <p className="eyebrow mb-2">Why this</p>
                <ul className="space-y-1.5 text-sm text-ink">
                  {rec.why.map((w, i) => (
                    <li key={i} className="flex gap-2"><span className="text-accent">•</span>{w}</li>
                  ))}
                </ul>
              </div>
              <div>
                <p className="eyebrow mb-2">Quick feedback</p>
                <div className="flex items-center gap-1 mb-2">
                  {[1,2,3,4,5].map(n => (
                    <button
                      key={n} type="button"
                      onClick={(e) => { e.stopPropagation(); setRating(n); }}
                      aria-label={`${n} star${n>1?"s":""}`}
                      className="p-1"
                    >
                      <Star size={16} className={cn(n <= rating ? "fill-accent text-accent" : "text-line")} />
                    </button>
                  ))}
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {(["tight","perfect","loose"] as const).map(f => (
                    <button
                      key={f} type="button"
                      onClick={(e) => {
                        e.stopPropagation(); setFit(f);
                        feedback.mutate({ product_id: rec.id, rating: rating || 4, fit: f });
                      }}
                      className={cn(
                        "px-3 py-1.5 rounded-full text-xs hairline transition-colors",
                        fit === f ? "bg-accent text-primary-foreground border-accent" : "bg-canvas text-ink hover:bg-canvas-2",
                      )}
                    >
                      {f === "tight" ? "Too tight" : f === "loose" ? "Too loose" : "Perfect fit"}
                    </button>
                  ))}
                </div>
              </div>
              <a
                href={rec.product_url} target="_blank" rel="noopener noreferrer"
                onClick={(e) => e.stopPropagation()}
                className="inline-flex w-full items-center justify-center gap-2 rounded-full bg-accent px-4 py-3 text-sm font-medium text-primary-foreground transition-opacity hover:opacity-90"
              >
                Open on Amazon <ExternalLink size={14} />
              </a>
              {toggleFav.isPending && <BrandLoader size={16} label="Saving…" />}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.article>
  );
}
