import type { Category, Occasion, Recommendation, StylePref } from "./types";

const IMG = (seed: string, w = 600, h = 800) =>
  `https://images.unsplash.com/photo-${seed}?w=${w}&h=${h}&fit=crop&auto=format&q=70`;

// Curated Unsplash fashion photo IDs (safe, hotlinkable)
const CATALOG: Omit<Recommendation, "score" | "score_breakdown" | "why">[] = [
  { id: "p1", title: "Ivory Linen Blazer", brand: "Aritzia", category: "Jackets", price: 148, currency: "USD", rating: 4.5,
    image_url: IMG("1591047139829-d91aecb6caea"), product_url: "https://www.amazon.com/s?k=ivory+linen+blazer" },
  { id: "p2", title: "Bias-Cut Midi Slip Dress", brand: "Reformation", category: "Dresses", price: 218, currency: "USD", rating: 4.7,
    image_url: IMG("1595777457583-95e059d581b8"), product_url: "https://www.amazon.com/s?k=slip+midi+dress" },
  { id: "p3", title: "High-Rise Straight Jean", brand: "Levi's", category: "Bottoms", price: 89, currency: "USD", rating: 4.4,
    image_url: IMG("1541099649105-f69ad21f3246"), product_url: "https://www.amazon.com/s?k=high+rise+straight+jean" },
  { id: "p4", title: "Silk Blouse in Champagne", brand: "Everlane", category: "Tops", price: 128, currency: "USD", rating: 4.3,
    image_url: IMG("1564257577-6c3c05d54c62"), product_url: "https://www.amazon.com/s?k=silk+blouse" },
  { id: "p5", title: "Wool Trouser, Tapered", brand: "COS", category: "Bottoms", price: 135, currency: "USD", rating: 4.2,
    image_url: IMG("1594633312681-425c7b97ccd1"), product_url: "https://www.amazon.com/s?k=wool+tapered+trouser" },
  { id: "p6", title: "Cashmere Crewneck", brand: "Naadam", category: "Tops", price: 155, currency: "USD", rating: 4.6,
    image_url: IMG("1583744946564-b52ac1c389c8"), product_url: "https://www.amazon.com/s?k=cashmere+crewneck" },
  { id: "p7", title: "Leather Ankle Boot", brand: "Madewell", category: "Footwear", price: 198, currency: "USD", rating: 4.4,
    image_url: IMG("1543163521-1bf539c55dd2"), product_url: "https://www.amazon.com/s?k=leather+ankle+boot" },
  { id: "p8", title: "Structured Tote", brand: "Cuyana", category: "Accessories", price: 245, currency: "USD", rating: 4.8,
    image_url: IMG("1584917865442-de89df76afd3"), product_url: "https://www.amazon.com/s?k=structured+leather+tote" },
  { id: "p9", title: "Sculpted Midi Dress", brand: "& Other Stories", category: "Dresses", price: 179, currency: "USD", rating: 4.3,
    image_url: IMG("1490481651871-ab68de25d43d"), product_url: "https://www.amazon.com/s?k=sculpted+midi+dress" },
  { id: "p10", title: "Ballet Flat, Nappa", brand: "Sam Edelman", category: "Footwear", price: 110, currency: "USD", rating: 4.2,
    image_url: IMG("1543163521-1bf539c55dd2"), product_url: "https://www.amazon.com/s?k=ballet+flat" },
  { id: "p11", title: "Cropped Denim Jacket", brand: "AGOLDE", category: "Jackets", price: 168, currency: "USD", rating: 4.4,
    image_url: IMG("1551028719-00167b16eac5"), product_url: "https://www.amazon.com/s?k=cropped+denim+jacket" },
  { id: "p12", title: "Pleated Midi Skirt", brand: "Zara", category: "Bottoms", price: 69, currency: "USD", rating: 4.1,
    image_url: IMG("1583496661160-fb5886a13d44"), product_url: "https://www.amazon.com/s?k=pleated+midi+skirt" },
  { id: "p13", title: "Embroidered Kurta Set", brand: "Anita Dongre", category: "Ethnic Wear", price: 220, currency: "USD", rating: 4.5,
    image_url: IMG("1583391733956-6c78276477e2"), product_url: "https://www.amazon.com/s?k=embroidered+kurta+set" },
  { id: "p14", title: "Delicate Gold Hoop", brand: "Mejuri", category: "Accessories", price: 98, currency: "USD", rating: 4.7,
    image_url: IMG("1611652022419-a9419f74343d"), product_url: "https://www.amazon.com/s?k=gold+hoop+earring" },
  { id: "p15", title: "Ribbed Tank in Bone", brand: "Skims", category: "Tops", price: 48, currency: "USD", rating: 4.5,
    image_url: IMG("1564584217132-2271feaeb3c5"), product_url: "https://www.amazon.com/s?k=ribbed+tank+top" },
  { id: "p16", title: "Oversized Trench", brand: "Toteme", category: "Jackets", price: 395, currency: "USD", rating: 4.6,
    image_url: IMG("1544441893-675973e31985"), product_url: "https://www.amazon.com/s?k=oversized+trench+coat" },
];

const REASONS_BY_STYLE: Record<StylePref, string[]> = {
  Casual: ["Relaxed silhouette that flatters your shape", "Wardrobe-versatile for everyday"],
  Formal: ["Tailored cut suits your proportions", "Reads polished for professional settings"],
  Streetwear: ["Contemporary cut with attitude", "Layers well with your existing pieces"],
  Minimal: ["Clean line, quiet palette — sits inside your style"],
  Oversized: ["Roomy fit balances your frame"],
  "Old Money": ["Understated fabric and finish", "Timeless silhouette that ages well"],
  Gym: ["Built for movement, breathable"],
  Party: ["Statement piece for an occasion"],
};

function seededScores(id: string): { score: number; breakdown: Recommendation["score_breakdown"] } {
  let h = 0;
  for (const c of id) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  const r = (n: number) => 0.6 + ((h >> (n * 3)) & 0xff) / 255 * 0.4;
  const b = { body_shape: r(1), skin_tone: r(2), occasion: r(3), budget: r(4), style: r(5) };
  const score = (b.body_shape + b.skin_tone + b.occasion + b.budget + b.style) / 5;
  return { score, breakdown: b };
}

export function generateRecommendations(opts: {
  category?: Category; occasion?: string; budget?: number; styles?: StylePref[]; skinTone?: string;
}): Recommendation[] {
  const styles = opts.styles ?? ["Minimal"];
  const pool = CATALOG.filter(p => !opts.category || p.category === opts.category);
  const chosen = (pool.length ? pool : CATALOG);

  return chosen.map(p => {
    const { score, breakdown } = seededScores(p.id + (opts.occasion ?? "") + (opts.category ?? ""));
    const inBudget = !opts.budget || p.price <= opts.budget;
    const budgetScore = inBudget ? Math.max(breakdown.budget, 0.85) : Math.min(breakdown.budget, 0.4);
    const final = { ...breakdown, budget: budgetScore };
    const why: string[] = [];
    if (final.body_shape > 0.8) why.push("Cut flatters your body shape");
    if (final.skin_tone > 0.8) why.push("Tone complements your complexion");
    if (opts.occasion && final.occasion > 0.75) why.push(`Reads right for ${opts.occasion.toLowerCase()}`);
    if (inBudget) why.push(`Comfortably within your $${opts.budget ?? "—"} budget`);
    const styleReasons = styles.flatMap(s => REASONS_BY_STYLE[s] ?? []);
    if (styleReasons[0]) why.push(styleReasons[0]);
    return {
      ...p, score, score_breakdown: final, why: why.slice(0, 4),
    };
  }).sort((a, b) => b.score - a.score);
}

export const MOCK_PROFILE_DEFAULTS = {
  preferred_colors: [] as string[],
  preferred_brands: [] as string[],
  budget_min: 40,
  budget_max: 200,
  styles: [] as StylePref[],
  occasions: [] as Occasion[],
};
