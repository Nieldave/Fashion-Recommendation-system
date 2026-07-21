// // Mock API service. All screens call these — swap for real fetch() later by
// // replacing bodies and pointing at import.meta.env.VITE_API_BASE_URL.
// import type {
//   AuthResponse, ChatMessage, ChatReply, Category, FavoriteItem, Profile, Recommendation,
// } from "./types";
// import { generateRecommendations, MOCK_PROFILE_DEFAULTS } from "./mock-data";

// const API_BASE = import.meta.env.VITE_API_BASE_URL ?? ""; // configured, not hardcoded
// export const API_VERSION = "/api/v1";
// export const apiUrl = (path: string) => `${API_BASE}${API_VERSION}${path}`;

// const LS_PROFILE = "stylist.profile";
// const LS_FAVORITES = "stylist.favorites";
// const LS_TOKENS = "stylist.tokens";

// const wait = (ms: number) => new Promise(r => setTimeout(r, ms));

// function readLS<T>(key: string, fallback: T): T {
//   if (typeof window === "undefined") return fallback;
//   try { const v = localStorage.getItem(key); return v ? JSON.parse(v) as T : fallback; }
//   catch { return fallback; }
// }
// function writeLS<T>(key: string, val: T) {
//   if (typeof window === "undefined") return;
//   localStorage.setItem(key, JSON.stringify(val));
// }

// // ---- Auth ----
// export async function register(email: string, password: string): Promise<AuthResponse> {
//   await wait(500);
//   if (!email.includes("@") || password.length < 6) throw new Error("Invalid email or password");
//   const profile: Profile = {
//     id: "u_" + Date.now(), email, ...MOCK_PROFILE_DEFAULTS,
//     onboarding_complete: false,
//   };
//   writeLS(LS_PROFILE, profile);
//   const tokens = { access_token: "mock." + Date.now(), refresh_token: "mockr." + Date.now() };
//   writeLS(LS_TOKENS, tokens);
//   return { user: profile, tokens };
// }
// export async function login(email: string, password: string): Promise<AuthResponse> {
//   await wait(400);
//   if (password.length < 6) throw new Error("Invalid credentials");
//   let profile = readLS<Profile | null>(LS_PROFILE, null);
//   if (!profile || profile.email !== email) {
//     profile = { id: "u_" + Date.now(), email, ...MOCK_PROFILE_DEFAULTS, onboarding_complete: false };
//     writeLS(LS_PROFILE, profile);
//   }
//   const tokens = { access_token: "mock." + Date.now(), refresh_token: "mockr." + Date.now() };
//   writeLS(LS_TOKENS, tokens);
//   return { user: profile as Profile, tokens };
// }
// export function logout() {
//   if (typeof window === "undefined") return;
//   localStorage.removeItem(LS_TOKENS);
// }
// export function getStoredTokens() { return readLS<{ access_token: string; refresh_token: string } | null>(LS_TOKENS, null); }

// // ---- Profile ----
// export async function getProfile(): Promise<Profile> {
//   await wait(200);
//   const p = readLS<Profile | null>(LS_PROFILE, null);
//   if (!p) throw new Error("Not authenticated");
//   return p;
// }
// export async function updateProfile(patch: Partial<Profile>): Promise<Profile> {
//   await wait(300);
//   const current = await getProfile();
//   const next = { ...current, ...patch };
//   writeLS(LS_PROFILE, next);
//   return next;
// }
// export async function updateMeasurements(m: Profile["measurements"]): Promise<Profile> {
//   return updateProfile({ measurements: m });
// }
// export async function uploadPhoto(_file: File): Promise<Profile> {
//   await wait(1600);
//   // simulate detection
//   const shapes = ["hourglass", "pear", "rectangle", "inverted_triangle", "apple"] as const;
//   const tones = ["light", "medium", "olive", "tan", "deep"] as const;
//   const body_shape = shapes[Math.floor(Math.random() * shapes.length)];
//   const skin_tone = tones[Math.floor(Math.random() * tones.length)];
//   const body_shape_confidence = 0.55 + Math.random() * 0.4;
//   return updateProfile({
//     body_shape, skin_tone, body_shape_confidence,
//     latest_measurement_log_id: "ml_" + Date.now(),
//     photo_url: "uploaded",
//   });
// }
// export async function submitBodyShapeFeedback(_logId: string, shape: Profile["body_shape"]): Promise<Profile> {
//   return updateProfile({ body_shape: shape, body_shape_confidence: 1 });
// }

// // ---- Recommendations ----
// export async function getRecommendations(params: {
//   category?: Category; occasion?: string; budget?: number;
// }): Promise<Recommendation[]> {
//   await wait(600);
//   const p = await getProfile().catch(() => null);
//   if (!p) throw new Error("Not authenticated");
//   if (!p.onboarding_complete) { const err = new Error("Profile incomplete"); (err as { code?: number }).code = 400; throw err; }
//   return generateRecommendations({
//     category: params.category, occasion: params.occasion,
//     budget: params.budget ?? p.budget_max, styles: p.styles, skinTone: p.skin_tone,
//   });
// }

// // ---- Favorites ----
// export async function getFavorites(): Promise<FavoriteItem[]> {
//   await wait(200);
//   return readLS<FavoriteItem[]>(LS_FAVORITES, []);
// }
// export async function addFavorite(item: Recommendation): Promise<FavoriteItem> {
//   await wait(150);
//   const list = readLS<FavoriteItem[]>(LS_FAVORITES, []);
//   if (list.some(f => f.id === item.id)) return list.find(f => f.id === item.id)!;
//   const fav: FavoriteItem = { ...item, favorited_at: new Date().toISOString() };
//   writeLS(LS_FAVORITES, [fav, ...list]);
//   return fav;
// }
// export async function removeFavorite(id: string): Promise<void> {
//   await wait(150);
//   const list = readLS<FavoriteItem[]>(LS_FAVORITES, []);
//   writeLS(LS_FAVORITES, list.filter(f => f.id !== id));
// }

// // ---- Feedback ----
// export async function submitFeedback(_payload: {
//   product_id: string; rating: number; fit: "tight" | "perfect" | "loose"; comment?: string;
// }): Promise<{ ok: true }> {
//   await wait(300);
//   return { ok: true };
// }

// // ---- Chat ----
// export async function sendChatMessage(payload: {
//   session_id: string | null; text: string;
// }): Promise<ChatReply> {
//   await wait(900);
//   const p = await getProfile().catch(() => null);
//   const session_id = payload.session_id ?? "s_" + Date.now();
//   const t = payload.text.toLowerCase();
//   let category: Category | undefined;
//   if (/dress|wedding|gown/.test(t)) category = "Dresses";
//   else if (/jean|trouser|pant|skirt/.test(t)) category = "Bottoms";
//   else if (/blouse|top|shirt|tank/.test(t)) category = "Tops";
//   else if (/blazer|jacket|coat/.test(t)) category = "Jackets";
//   else if (/shoe|boot|heel|flat/.test(t)) category = "Footwear";
//   let occasion: string | undefined;
//   if (/wedding/.test(t)) occasion = "Wedding";
//   else if (/interview/.test(t)) occasion = "Interview";
//   else if (/date/.test(t)) occasion = "Date";
//   else if (/office|work/.test(t)) occasion = "Office";

//   const recs = category
//     ? generateRecommendations({ category, occasion, budget: p?.budget_max, styles: p?.styles }).slice(0, 4)
//     : undefined;

//   const reply = recs
//     ? `Here are ${recs.length} picks I'd try${occasion ? ` for a ${occasion.toLowerCase()}` : ""}. Tap any card to see the full "why".`
//     : `Tell me the category — dress, top, jacket, jeans, shoes — and any occasion, and I'll pull specific picks with reasons.`;

//   const message: ChatMessage = {
//     id: "m_" + Date.now(), role: "assistant", text: reply,
//     recommendations: recs, created_at: new Date().toISOString(),
//   };
//   return { session_id, message };
// }


// Real API client — calls the FastAPI backend instead of localStorage mocks.
// Exported function names/signatures are UNCHANGED from the mock version,
// so no other file in this project needs to be touched.
import type {
  AuthResponse, ChatMessage, ChatReply, Category, FavoriteItem, Profile, Recommendation,
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";
export const API_VERSION = "/api/v1";
export const apiUrl = (path: string) => `${API_BASE}${API_VERSION}${path}`;

const LS_TOKENS = "stylist.tokens";

function getStoredTokensRaw(): { access_token: string; refresh_token: string } | null {
  if (typeof window === "undefined") return null;
  try {
    const v = localStorage.getItem(LS_TOKENS);
    return v ? JSON.parse(v) : null;
  } catch {
    return null;
  }
}
function writeTokens(tokens: { access_token: string; refresh_token: string }) {
  if (typeof window === "undefined") return;
  localStorage.setItem(LS_TOKENS, JSON.stringify(tokens));
}
export function getStoredTokens() { return getStoredTokensRaw(); }
export function logout() {
  if (typeof window === "undefined") return;
  localStorage.removeItem(LS_TOKENS);
}

class ApiError extends Error {
  constructor(message: string, public status: number) { super(message); }
}

// Core fetch wrapper: attaches the bearer token, retries once after a
// silent token refresh on 401, and throws ApiError with the backend's
// actual `detail` message (not a generic "request failed").
async function apiFetch<T>(
  path: string,
  options: { method?: string; body?: unknown; isMultipart?: boolean; skipAuth?: boolean } = {},
): Promise<T> {
  const { method = "GET", body, isMultipart = false, skipAuth = false } = options;
  const tokens = getStoredTokensRaw();

  const headers: Record<string, string> = {};
  if (!isMultipart) headers["Content-Type"] = "application/json";
  if (!skipAuth && tokens?.access_token) headers["Authorization"] = `Bearer ${tokens.access_token}`;

  const doFetch = () =>
    fetch(apiUrl(path), {
      method,
      headers,
      body: isMultipart ? (body as FormData) : body !== undefined ? JSON.stringify(body) : undefined,
    });

  let res = await doFetch();

  if (res.status === 401 && !skipAuth && tokens?.refresh_token) {
    const refreshed = await fetch(apiUrl("/auth/refresh"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: tokens.refresh_token }),
    });
    if (refreshed.ok) {
      const newTokens = await refreshed.json();
      writeTokens(newTokens);
      headers["Authorization"] = `Bearer ${newTokens.access_token}`;
      res = await doFetch();
    } else {
      logout();
      throw new ApiError("Session expired — please log in again", 401);
    }
  }

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try { detail = (await res.json()).detail ?? detail; } catch { /* body wasn't JSON */ }
    throw new ApiError(detail, res.status);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

// ---- Backend <-> frontend shape adapters ----
// The backend's ProfileOut doesn't include id/email (those come from
// /auth/me) or onboarding_complete (the frontend derives it) — this
// combines both calls into the single Profile shape the rest of the app expects.
function toFrontendProfile(me: { id: string; email: string }, p: Record<string, unknown>): Profile {
  return {
    id: me.id,
    email: me.email,
    age: p.age as number | undefined,
    gender: p.gender as Profile["gender"],
    height_cm: p.height_cm as number | undefined,
    weight_kg: p.weight_kg as number | undefined,
    occupation: p.occupation as string | undefined,
    body_shape: p.body_shape as Profile["body_shape"],
    body_shape_confidence: p.body_shape_confidence as number | undefined,
    latest_measurement_log_id: p.latest_measurement_log_id as string | undefined,
    // NOTE: backend returns undertone (warm/cool/neutral), frontend's SkinTone
    // type expects lightness (fair/light/.../deep) — real mismatch, not
    // resolved here. See the accompanying chat message for the two options.
    skin_tone: p.skin_tone as unknown as Profile["skin_tone"],
    measurements: {
      chest: p.chest_cm as number | undefined,
      waist: p.waist_cm as number | undefined,
      hip: p.hip_cm as number | undefined,
      shoulder: p.shoulder_cm as number | undefined,
    },
    photo_url: p.photo_url as string | undefined,
    preferred_colors: (p.favorite_colors as string[]) ?? [],
    preferred_brands: (p.favorite_brands as string[]) ?? [],
    budget_min: 0, // backend only stores a single budget value, not a range
    budget_max: (p.budget as number) ?? 0,
    styles: (p.style_preferences as Profile["styles"]) ?? [],
    occasions: (p.occasions as Profile["occasions"]) ?? [],
    onboarding_complete: Boolean(p.body_shape && p.skin_tone),
  };
}

function toBackendProfileUpdate(patch: Partial<Profile>): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  if (patch.age !== undefined) out.age = patch.age;
  if (patch.gender !== undefined) out.gender = patch.gender;
  if (patch.height_cm !== undefined) out.height_cm = patch.height_cm;
  if (patch.weight_kg !== undefined) out.weight_kg = patch.weight_kg;
  if (patch.occupation !== undefined) out.occupation = patch.occupation;
  if (patch.preferred_colors !== undefined) out.favorite_colors = patch.preferred_colors;
  if (patch.preferred_brands !== undefined) out.favorite_brands = patch.preferred_brands;
  if (patch.budget_max !== undefined) out.budget = patch.budget_max;
  if (patch.styles !== undefined) out.style_preferences = patch.styles;
  if (patch.occasions !== undefined) out.occasions = patch.occasions;
  return out;
}

function toFrontendRecommendation(r: Record<string, unknown>): Recommendation {
  const breakdown = r.score_breakdown as Record<string, number>;
  return {
    id: r.product_external_id as string,
    title: r.title as string,
    brand: "", // backend doesn't return a separate brand field today
    category: (r.category as Category) ?? "Tops",
    price: (r.price as number) ?? 0,
    currency: "₹",
    rating: (r.rating as number) ?? 0,
    image_url: (r.image_url as string) ?? "",
    product_url: r.product_url as string,
    score: r.score as number,
    score_breakdown: {
      body_shape: breakdown.body_shape,
      skin_tone: breakdown.skin_tone,
      occasion: breakdown.occasion,
      budget: breakdown.budget,
      style: breakdown.style_preference, // renamed key
    },
    why: (r.why as string[]) ?? [],
  };
}

async function fetchFullProfile(): Promise<Profile> {
  const [me, profile] = await Promise.all([
    apiFetch<{ id: string; email: string }>("/auth/me"),
    apiFetch<Record<string, unknown>>("/profile"),
  ]);
  return toFrontendProfile(me, profile);
}

// ---- Auth ----
export async function register(email: string, password: string): Promise<AuthResponse> {
  const tokens = await apiFetch<{ access_token: string; refresh_token: string }>(
    "/auth/register", { method: "POST", body: { email, password }, skipAuth: true },
  );
  writeTokens(tokens);
  const user = await fetchFullProfile();
  return { user, tokens };
}

export async function login(email: string, password: string): Promise<AuthResponse> {
  const tokens = await apiFetch<{ access_token: string; refresh_token: string }>(
    "/auth/login", { method: "POST", body: { email, password }, skipAuth: true },
  );
  writeTokens(tokens);
  const user = await fetchFullProfile();
  return { user, tokens };
}

// ---- Profile ----
export async function getProfile(): Promise<Profile> {
  return fetchFullProfile();
}

export async function updateProfile(patch: Partial<Profile>): Promise<Profile> {
  await apiFetch("/profile", { method: "PUT", body: toBackendProfileUpdate(patch) });
  return fetchFullProfile();
}

export async function updateMeasurements(m: Profile["measurements"]): Promise<Profile> {
  await apiFetch("/profile/measurements", {
    method: "PUT",
    body: { chest_cm: m?.chest, waist_cm: m?.waist, hip_cm: m?.hip, shoulder_cm: m?.shoulder },
  });
  return fetchFullProfile();
}

export async function uploadPhoto(file: File): Promise<Profile> {
  const form = new FormData();
  form.append("file", file);
  await apiFetch("/profile/photo", { method: "POST", body: form, isMultipart: true });
  return fetchFullProfile();
}

export async function submitBodyShapeFeedback(logId: string, shape: Profile["body_shape"]): Promise<Profile> {
  await apiFetch("/profile/body-shape-feedback", {
    method: "POST", body: { measurement_log_id: logId, user_selected_shape: shape },
  });
  return fetchFullProfile();
}

// ---- Recommendations ----
export async function getRecommendations(params: {
  category?: Category; occasion?: string; budget?: number;
}): Promise<Recommendation[]> {
  const query = new URLSearchParams();
  if (params.category) query.set("category", params.category.toLowerCase());
  if (params.occasion) query.set("occasion", params.occasion);
  if (params.budget) query.set("budget", String(params.budget));

  const items = await apiFetch<Record<string, unknown>[]>(`/recommendations?${query.toString()}`);
  return items.map(toFrontendRecommendation);
}

// ---- Favorites ----
export async function getFavorites(): Promise<FavoriteItem[]> {
  const items = await apiFetch<Record<string, unknown>[]>("/favorites");
  // Backend's saved favorite is minimal (no score/why/category) — filled
  // with safe defaults here since FavoriteItem extends the full Recommendation type.
  return items.map((f) => ({
    id: f.product_external_id as string,
    title: f.product_title as string,
    brand: "",
    category: "Tops" as Category,
    price: (f.product_price as number) ?? 0,
    currency: "₹",
    rating: 0,
    image_url: (f.product_image_url as string) ?? "",
    product_url: f.product_url as string,
    score: 0,
    score_breakdown: { body_shape: 0, skin_tone: 0, occasion: 0, budget: 0, style: 0 },
    why: [],
    favorited_at: new Date().toISOString(),
  }));
}

export async function addFavorite(item: Recommendation): Promise<FavoriteItem> {
  await apiFetch("/favorites", {
    method: "POST",
    body: {
      product_external_id: item.id,
      product_title: item.title,
      product_url: item.product_url,
      product_image_url: item.image_url,
      product_price: item.price,
    },
  });
  return { ...item, favorited_at: new Date().toISOString() };
}

export async function removeFavorite(id: string): Promise<void> {
  await apiFetch(`/favorites/${id}`, { method: "DELETE" });
}

// ---- Feedback ----
const FIT_MAP = { tight: "too_tight", perfect: "perfect_fit", loose: "too_loose" } as const;

export async function submitFeedback(payload: {
  product_id: string; rating: number; fit: "tight" | "perfect" | "loose"; comment?: string;
}): Promise<{ ok: true }> {
  await apiFetch("/feedback", {
    method: "POST",
    body: {
      product_external_id: payload.product_id,
      rating: payload.rating,
      fit_tag: FIT_MAP[payload.fit],
      comment: payload.comment,
    },
  });
  return { ok: true };
}

// ---- Chat ----
export async function sendChatMessage(payload: {
  session_id: string | null; text: string;
}): Promise<ChatReply> {
  const res = await apiFetch<{ session_id: string; reply: string; recommendations: Record<string, unknown>[] | null }>(
    "/chat/message", { method: "POST", body: { session_id: payload.session_id, message: payload.text } },
  );
  const message: ChatMessage = {
    id: "m_" + Date.now(),
    role: "assistant",
    text: res.reply,
    recommendations: res.recommendations?.map(toFrontendRecommendation),
    created_at: new Date().toISOString(),
  };
  return { session_id: res.session_id, message };
}