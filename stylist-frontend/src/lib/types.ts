export type BodyShape = "hourglass" | "pear" | "inverted_triangle" | "apple" | "rectangle";
export type SkinTone = "fair" | "light" | "medium" | "olive" | "tan" | "deep";
export type Occasion = "Office" | "College" | "Interview" | "Wedding" | "Vacation" | "Gym" | "Date" | "Party";
export type StylePref = "Casual" | "Formal" | "Streetwear" | "Minimal" | "Oversized" | "Old Money" | "Gym" | "Party";
export type Category =
  | "Tops" | "Bottoms" | "Dresses" | "Ethnic Wear" | "Jackets" | "Footwear" | "Accessories";

export interface Measurements {
  chest?: number; waist?: number; hip?: number; shoulder?: number;
}

export interface Profile {
  id: string;
  email: string;
  name?: string;
  age?: number;
  gender?: "female" | "male" | "nonbinary";
  height_cm?: number;
  weight_kg?: number;
  occupation?: string;
  body_shape?: BodyShape;
  body_shape_confidence?: number;
  latest_measurement_log_id?: string;
  skin_tone?: SkinTone;
  measurements?: Measurements;
  photo_url?: string;
  preferred_colors: string[];
  preferred_brands: string[];
  budget_min: number;
  budget_max: number;
  styles: StylePref[];
  occasions: Occasion[];
  onboarding_complete: boolean;
}

export interface ScoreBreakdownData {
  body_shape: number;
  skin_tone: number;
  occasion: number;
  budget: number;
  style: number;
}

export interface Recommendation {
  id: string;
  title: string;
  brand: string;
  category: Category;
  price: number;
  currency: string;
  rating: number;
  image_url: string;
  product_url: string;
  score: number;
  score_breakdown: ScoreBreakdownData;
  why: string[];
}

export interface FavoriteItem extends Recommendation {
  favorited_at: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  recommendations?: Recommendation[];
  created_at: string;
}

export interface ChatReply {
  session_id: string;
  message: ChatMessage;
}

export interface AuthTokens { access_token: string; refresh_token: string; }
export interface AuthResponse { user: Profile; tokens: AuthTokens; }
