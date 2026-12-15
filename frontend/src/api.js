/*
  api.js — single API client for the entire frontend.
  Learn: pages don't write separate fetch() calls. Everything goes through here,
  so attaching tokens, parsing errors, and building the API Log happen in one place.
  In Express/MERN, this is like your axios instance + interceptor.
*/

// Backend base URL. Can be overridden in .env with VITE_API_BASE_URL.
// After changing it, restart the frontend (Vite reads env vars at startup).
export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const TOKEN_KEY = "shopkart_token";
const USER_KEY = "shopkart_user";

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token, user) => {
    localStorage.setItem(TOKEN_KEY, token);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  },
  clear: () => {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  },
  user: () => {
    try {
      return JSON.parse(localStorage.getItem(USER_KEY));
    } catch {
      return null;
    }
  },
};

/* ---------------- API Log (for the learning drawer) ----------------
   Every request is recorded here: method, URL, status, duration.
   The "API Log" button in the bottom-right corner displays this list
   so you can see exactly what was sent to the backend when you click. */
const logListeners = new Set();
export const apiLog = [];
export function subscribeApiLog(fn) {
  logListeners.add(fn);
  return () => logListeners.delete(fn);
}
function pushLog(entry) {
  apiLog.unshift({ id: Date.now() + Math.random(), ...entry });
  if (apiLog.length > 40) apiLog.pop();
  logListeners.forEach((fn) => fn([...apiLog]));
}

/* Which part of the backend runs behind each endpoint.
   This line appears below each request in the API Log. */
const EXPLANATIONS = [
  [/^GET \/$/, "app/main.py root() — async def example, welcome message."],
  [/^GET \/health$/, "app/main.py health_check() — plain def, runs in threadpool."],
  [/async-demo/, "app/main.py async_demo() — await asyncio.sleep, does not block the server."],
  [/POST \/api\/auth\/register/, "routers/users.py register() — password is Argon2-hashed and saved to DB; role is always customer."],
  [/POST \/api\/auth\/login/, "routers/users.py login() — verifies hash + creates JWT token via PyJWT (app/auth.py)."],
  [/POST \/api\/auth\/token/, "routers/users.py login_for_swagger() — form-data version used by Swagger Authorize."],
  [/GET \/api\/auth\/me/, "Depends(get_current_user) verifies the token and returns the user — works like auth middleware."],
  [/PUT \/api\/auth\/me/, "Full profile update. Returns 409 if the email is already taken."],
  [/\/api\/users/, "Admin-only users API. Depends(get_current_admin) checks role and returns 403 for customers."],
  [/\/api\/categories/, "routers/categories.py — public read, admin write. Delete is blocked if products are linked."],
  [/\/image/, "UploadFile + type/2MB validation. File saved in uploads/ folder, path saved in DB."],
  [/GET \/api\/products\?|GET \/api\/products$/, "Search/filter/sort/pagination query params — SQLAlchemy builds the query step-by-step."],
  [/PATCH \/api\/products/, "PATCH = partial update. exclude_unset=True updates only the fields you sent."],
  [/PUT \/api\/products/, "PUT = full replace. All fields must be sent; Pydantic schema validates them."],
  [/\/api\/products/, "routers/products.py — Pydantic schema (schemas.py) validates the request; invalid data returns 422."],
  [/\/api\/cart/, "routers/cart.py — customer-only. Adding the same product merges quantity; exceeding stock returns 400."],
  [/POST \/api\/orders/, "Order transaction: check stock → create order+items → reduce stock → clear cart in one commit."],
  [/\/api\/admin\/orders/, "Admin orders. Setting status to cancelled restores product stock (restock)."],
  [/\/api\/orders/, "Shows only your own orders — requesting another user's order ID returns 404 (ownership check)."],
];
function explain(method, path) {
  const key = `${method} ${path}`;
  const found = EXPLANATIONS.find(([pattern]) => pattern.test(key));
  return found ? found[1] : "FastAPI router → dependency → SQLAlchemy → DB.";
}

export class ApiError extends Error {
  constructor(status, message, errors) {
    super(message);
    this.status = status;
    this.errors = errors;
  }
}

/*
  One function for all requests:
  - attaches Authorization: Bearer <token> header if a token exists
  - sends JSON body (for FormData, the browser sets multipart headers automatically)
  - parses backend errors {success:false, message, errors}
  - clears stale tokens on 401 (expired token case)
*/
export async function api(path, options = {}) {
  const { method = "GET", body, formData, auth = true } = options;
  const headers = {};
  const token = tokenStore.get();
  if (auth && token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  const started = performance.now();
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers,
      body: formData ? formData : body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    pushLog({
      method, path, status: 0, ms: Math.round(performance.now() - started),
      explain: explain(method, path),
      error: "Could not reach backend — server is down or URL is incorrect.",
    });
    throw new ApiError(
      0,
      `Cannot connect to backend (${API_BASE_URL}). Start the backend first: uvicorn app.main:app --reload`
    );
  }

  const ms = Math.round(performance.now() - started);
  const data = await response.json().catch(() => null);
  pushLog({
    method, path, status: response.status, ms,
    explain: explain(method, path),
    error: response.ok ? null : data?.message || response.statusText,
  });

  if (!response.ok) {
    if (response.status === 401) tokenStore.clear();
    const detail =
      data?.errors?.map((e) => `${e.field}: ${e.message}`).join(" • ") ||
      data?.message ||
      `Request failed (${response.status})`;
    throw new ApiError(response.status, detail, data?.errors);
  }
  return data;
}

/* Full URL for product images. The backend only returns "/uploads/xyz.png",
   while the browser needs the full address: http://localhost:8000/uploads/xyz.png */
export function imageUrl(path) {
  if (!path) return null;
  return path.startsWith("http") ? path : `${API_BASE_URL}${path}`;
}

export const money = (value) =>
  "₹" + Number(value || 0).toLocaleString("en-IN", { maximumFractionDigits: 2 });

export const formatDate = (iso) =>
  iso ? new Date(iso).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" }) : "-";
