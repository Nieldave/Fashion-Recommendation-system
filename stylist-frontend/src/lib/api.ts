// Mock API service. All screens call these — swap for real fetch() later by
// replacing bodies and pointing at import.meta.env.VITE_API_BASE_URL.
import type {
  AuthResponse, ChatMessage, ChatReply, Category, FavoriteItem, Profile, Recommendation,
} from "./types";
import { generateRecommendations, MOCK_PROFILE_DEFAULTS } from "./mock-data";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? ""; // configured, not hardcoded
export const API_VERSION = "/api/v1";
export const apiUrl = (path: string) => `${API_BASE}${API_VERSION}${path}`;

const LS_PROFILE = "stylist.profile";
const LS_FAVORITES = "stylist.favorites";
const LS_TOKENS = "stylist.tokens";

const wait = (ms: number) => new Promise(r => setTimeout(r, ms));

function readLS<T>(key: string, fallback: T): T {
  if (typeof window === "undefined") return fallback;
  try { const v = localStorage.getItem(key); return v ? JSON.parse(v) as T : fallback; }
  catch { return fallback; }
}
function writeLS<T>(key: string, val: T) {
  if (typeof window === "undefined") return;
  localStorage.setItem(key, JSON.stringify(val));
}

// ---- Auth ----
export async function register(email: string, password: string): Promise<AuthResponse> {
  await wait(500);
  if (!email.includes("@") || password.length < 6) throw new Error("Invalid email or password");
  const profile: Profile = {
    id: "u_" + Date.now(), email, ...MOCK_PROFILE_DEFAULTS,
    onboarding_complete: false,
  };
  writeLS(LS_PROFILE, profile);
  const tokens = { access_token: "mock." + Date.now(), refresh_token: "mockr." + Date.now() };
  writeLS(LS_TOKENS, tokens);
  return { user: profile, tokens };
}
export async function login(email: string, password: string): Promise<AuthResponse> {
  await wait(400);
  if (password.length < 6) throw new Error("Invalid credentials");
  let profile = readLS<Profile | null>(LS_PROFILE, null);
  if (!profile || profile.email !== email) {
    profile = { id: "u_" + Date.now(), email, ...MOCK_PROFILE_DEFAULTS, onboarding_complete: false };
    writeLS(LS_PROFILE, profile);
  }
  const tokens = { access_token: "mock." + Date.now(), refresh_token: "mockr." + Date.now() };
  writeLS(LS_TOKENS, tokens);
  return { user: profile as Profile, tokens };
}
export function logout() {
  if (typeof window === "undefined") return;
  localStorage.removeItem(LS_TOKENS);
}
export function getStoredTokens() { return readLS<{ access_token: string; refresh_token: string } | null>(LS_TOKENS, null); }

// ---- Profile ----
export async function getProfile(): Promise<Profile> {
  await wait(200);
  const p = readLS<Profile | null>(LS_PROFILE, null);
  if (!p) throw new Error("Not authenticated");
  return p;
}
export async function updateProfile(patch: Partial<Profile>): Promise<Profile> {
  await wait(300);
  const current = await getProfile();
  const next = { ...current, ...patch };
  writeLS(LS_PROFILE, next);
  return next;
}
export async function updateMeasurements(m: Profile["measurements"]): Promise<Profile> {
  return updateProfile({ measurements: m });
}
export async function uploadPhoto(_file: File): Promise<Profile> {
  await wait(1600);
  // simulate detection
  const shapes = ["hourglass", "pear", "rectangle", "inverted_triangle", "apple"] as const;
  const tones = ["light", "medium", "olive", "tan", "deep"] as const;
  const body_shape = shapes[Math.floor(Math.random() * shapes.length)];
  const skin_tone = tones[Math.floor(Math.random() * tones.length)];
  const body_shape_confidence = 0.55 + Math.random() * 0.4;
  return updateProfile({
    body_shape, skin_tone, body_shape_confidence,
    latest_measurement_log_id: "ml_" + Date.now(),
    photo_url: "uploaded",
  });
}
export async function submitBodyShapeFeedback(_logId: string, shape: Profile["body_shape"]): Promise<Profile> {
  return updateProfile({ body_shape: shape, body_shape_confidence: 1 });
}

// ---- Recommendations ----
export async function getRecommendations(params: {
  category?: Category; occasion?: string; budget?: number;
}): Promise<Recommendation[]> {
  await wait(600);
  const p = await getProfile().catch(() => null);
  if (!p) throw new Error("Not authenticated");
  if (!p.onboarding_complete) { const err = new Error("Profile incomplete"); (err as { code?: number }).code = 400; throw err; }
  return generateRecommendations({
    category: params.category, occasion: params.occasion,
    budget: params.budget ?? p.budget_max, styles: p.styles, skinTone: p.skin_tone,
  });
}

// ---- Favorites ----
export async function getFavorites(): Promise<FavoriteItem[]> {
  await wait(200);
  return readLS<FavoriteItem[]>(LS_FAVORITES, []);
}
export async function addFavorite(item: Recommendation): Promise<FavoriteItem> {
  await wait(150);
  const list = readLS<FavoriteItem[]>(LS_FAVORITES, []);
  if (list.some(f => f.id === item.id)) return list.find(f => f.id === item.id)!;
  const fav: FavoriteItem = { ...item, favorited_at: new Date().toISOString() };
  writeLS(LS_FAVORITES, [fav, ...list]);
  return fav;
}
export async function removeFavorite(id: string): Promise<void> {
  await wait(150);
  const list = readLS<FavoriteItem[]>(LS_FAVORITES, []);
  writeLS(LS_FAVORITES, list.filter(f => f.id !== id));
}

// ---- Feedback ----
export async function submitFeedback(_payload: {
  product_id: string; rating: number; fit: "tight" | "perfect" | "loose"; comment?: string;
}): Promise<{ ok: true }> {
  await wait(300);
  return { ok: true };
}

// ---- Chat ----
export async function sendChatMessage(payload: {
  session_id: string | null; text: string;
}): Promise<ChatReply> {
  await wait(900);
  const p = await getProfile().catch(() => null);
  const session_id = payload.session_id ?? "s_" + Date.now();
  const t = payload.text.toLowerCase();
  let category: Category | undefined;
  if (/dress|wedding|gown/.test(t)) category = "Dresses";
  else if (/jean|trouser|pant|skirt/.test(t)) category = "Bottoms";
  else if (/blouse|top|shirt|tank/.test(t)) category = "Tops";
  else if (/blazer|jacket|coat/.test(t)) category = "Jackets";
  else if (/shoe|boot|heel|flat/.test(t)) category = "Footwear";
  let occasion: string | undefined;
  if (/wedding/.test(t)) occasion = "Wedding";
  else if (/interview/.test(t)) occasion = "Interview";
  else if (/date/.test(t)) occasion = "Date";
  else if (/office|work/.test(t)) occasion = "Office";

  const recs = category
    ? generateRecommendations({ category, occasion, budget: p?.budget_max, styles: p?.styles }).slice(0, 4)
    : undefined;

  const reply = recs
    ? `Here are ${recs.length} picks I'd try${occasion ? ` for a ${occasion.toLowerCase()}` : ""}. Tap any card to see the full "why".`
    : `Tell me the category — dress, top, jacket, jeans, shoes — and any occasion, and I'll pull specific picks with reasons.`;

  const message: ChatMessage = {
    id: "m_" + Date.now(), role: "assistant", text: reply,
    recommendations: recs, created_at: new Date().toISOString(),
  };
  return { session_id, message };
}
