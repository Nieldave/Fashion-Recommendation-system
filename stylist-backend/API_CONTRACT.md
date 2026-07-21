# API Contract — AI Personal Stylist Backend

Paste this whole file into Lovable (or any frontend AI) as the spec for how
to talk to the backend. Base URL is whatever you deploy to, e.g.
`https://stylist-api.onrender.com`. **All endpoints are versioned under
`/api/v1`.**

## Auth model

- JWT access token (short-lived, 30 min) + refresh token (30 days).
- Every protected request sends: `Authorization: Bearer <access_token>`
- Store both tokens client-side (e.g. secure storage / httpOnly cookie if
  the frontend framework supports it; localStorage if not, but that's the
  least secure option).
- When a request returns `401`, call `POST /api/v1/auth/refresh` with the
  refresh token to get a new access token, then retry the original request
  once. If refresh also fails, log the user out and send them to login.

## Error format

All errors return:
```json
{ "detail": "human readable message" }
```
with a matching HTTP status code (400, 401, 403, 404, 422, 500).

---

## Health

### `GET /api/v1/health`
No auth required. Reports the app version and the live status of every
external dependency independently — useful for your own monitoring or a
status page, not something the frontend needs to poll routinely.
```json
{
  "status": "degraded",
  "version": "1.0.0",
  "checks": {
    "database": { "status": "ok", "detail": null },
    "gemini": { "status": "not_configured", "detail": "..." },
    "product_provider": { "status": "mock", "detail": "...", "provider": "rapidapi_amazon" },
    "storage": { "status": "not_configured", "detail": "..." },
    "mediapipe_models": { "status": "ok", "detail": null }
  }
}
```

---

## Auth

### `POST /api/v1/auth/register`
```json
{ "email": "user@example.com", "password": "plaintext-password" }
```
Response `201`: `{ "access_token": "...", "refresh_token": "...", "token_type": "bearer" }`

### `POST /api/v1/auth/login`
Same request/response shape as register. `401` on wrong credentials.

### `POST /api/v1/auth/refresh`
```json
{ "refresh_token": "..." }
```
Response `200`: new `{ access_token, refresh_token, token_type }`

### `GET /api/v1/auth/me`
Auth required. `{ "id": "uuid", "email": "...", "is_admin": false }`

### `POST /api/v1/auth/google`
**Not yet implemented — returns 501.** Wire the button now if you want,
but expect it to fail until the backend finishes Google token verification.

---

## Profile

### `GET /api/v1/profile`
Auth required.
```json
{
  "photo_url": "https://.../photo.jpg",
  "body_shape": "hourglass",
  "body_shape_confidence": 0.87,
  "latest_measurement_log_id": "3fae7b1e-...",
  "skin_tone": "warm",
  "age": 24, "gender": "female", "height_cm": 165, "weight_kg": 58,
  "occupation": "student",
  "favorite_colors": ["white", "navy"],
  "favorite_brands": ["Zara", "H&M"],
  "budget": 2500,
  "style_preferences": ["Casual", "Old Money"],
  "occasions": ["Office", "Interview"],
  "chest_cm": null, "waist_cm": null, "hip_cm": null, "shoulder_cm": null
}
```
`body_shape`/`skin_tone`/`body_shape_confidence` are `null` until the user
uploads a photo. `body_shape_confidence` is 0-1 — consider showing a
"not sure — is this right?" prompt below some threshold (e.g. < 0.6),
linking to the correction flow below.

### `PUT /api/v1/profile`
Partial update — send only changed fields. Same response shape as GET.

### `PUT /api/v1/profile/measurements`
Optional step, all fields optional: `{ "chest_cm", "waist_cm", "hip_cm", "shoulder_cm" }`

### `POST /api/v1/profile/photo`
**Multipart form-data**, not JSON. Field name: `file`. Types:
image/jpeg, image/png, image/webp. Max 8MB.

```js
const form = new FormData();
form.append("file", fileFromInput);
await fetch(`${API_BASE}/api/v1/profile/photo`, {
  method: "POST",
  headers: { Authorization: `Bearer ${accessToken}` },
  body: form,
});
```
Response: same shape as `GET /api/v1/profile`, now with `body_shape`,
`body_shape_confidence`, and `skin_tone` populated.

**`422`** means the photo itself was the problem (no person detected,
background too messy) — show this as a "retake photo" prompt, not a
generic error:
```json
{ "detail": "No person detected — ask the user for a clearer, front-facing, full-body photo" }
```

### `POST /api/v1/profile/body-shape-feedback`
Call this when the user says the predicted body shape is wrong and picks
the correct one. This becomes training data for a future ML upgrade.
```json
{ "measurement_log_id": "3fae7b1e-...", "user_selected_shape": "rectangle" }
```
(`measurement_log_id` is optional — pass `latest_measurement_log_id` from
the profile response if you have it; the backend falls back to it anyway.)
`user_selected_shape` must be one of: `hourglass`, `pear`,
`inverted_triangle`, `apple`, `rectangle`.

Response `201`:
```json
{ "id": "...", "predicted_shape": "hourglass", "predicted_confidence": 0.87, "user_selected_shape": "rectangle" }
```
The user's profile `body_shape` is updated immediately to reflect the correction.

---

## Recommendations

### `GET /api/v1/recommendations?category=tops&occasion=interview&budget=2000`
Auth required. `category` required; `occasion`/`budget` optional (budget
falls back to the profile's stored budget). Requires photo upload to be
done first — `400` otherwise.

```json
[
  {
    "product_external_id": "MOCK1",
    "title": "White Formal Blouse Women — Option 1",
    "image_url": "https://placehold.co/300x400",
    "price": 1199.0,
    "rating": 4.2,
    "product_url": "https://www.amazon.in/s?k=white+formal+blouse+women",
    "score": 0.87,
    "score_breakdown": {
      "body_shape": 1.0, "skin_tone": 1.0, "occasion": 1.0, "budget": 1.0, "style_preference": 0.5
    },
    "why": ["Matches your body shape style", "Flattering color for your skin tone", "Suitable for Interview", "Fits your ₹2000 budget"]
  }
]
```
Results are pre-sorted by `score` descending. `score_breakdown` is fully
transparent (each component 0-1, before weighting) — you can show this as
an expandable "why this ranking?" detail if useful. `product_url` is
where "Open on Amazon" should link (new tab). Product data is currently
mock (see backend README) — the response shape won't change when that
switches to real data.

---

## Favorites

- `GET /api/v1/favorites` → array of favorites
- `POST /api/v1/favorites` → `{ product_external_id, product_title, product_url, product_image_url?, product_price? }`
- `DELETE /api/v1/favorites/{favorite_id}` → `204` no body, `404` if not found/not yours

---

## Feedback

### `POST /api/v1/feedback`
```json
{ "product_external_id": "MOCK1", "rating": 5, "fit_tag": "perfect_fit", "would_buy_again": true, "comment": "Loved it" }
```
`fit_tag`: `"too_tight" | "perfect_fit" | "too_loose"`. `rating`: 1-5 (422 outside that range). All fields except `product_external_id` optional.

---

## Chat assistant

### `POST /api/v1/chat/message`
```json
{ "session_id": null, "message": "I have an interview tomorrow" }
```
`session_id` is `null` on the first message; reuse the returned `session_id`
for the rest of that conversation. Full history is persisted server-side.

```json
{
  "session_id": "generated-uuid",
  "reply": "What company, and is it business casual or formal?",
  "recommendations": null
}
```
`recommendations` (same shape as the `/recommendations` endpoint, with
`score`/`score_breakdown`) is only populated once the assistant has
enough context (at minimum a category) to actually query the
recommendation engine — it's never invented by the LLM itself.

---

## Admin (requires `is_admin: true`)

### `GET /api/v1/admin/stats`
```json
{
  "user_count": 128,
  "feedback_count": 340,
  "popular_body_shapes": { "hourglass": 40, "pear": 30 },
  "popular_skin_tones": { "warm": 60, "cool": 50 }
}
```
Note: most-searched-keywords / most-recommended-products /
most-favorited-products are planned additions once enough
`search_logs`/`recommendation_logs` data exists to make them meaningful.
