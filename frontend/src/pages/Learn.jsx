import { useState } from "react";
import { API_BASE_URL, api } from "../api.js";
import { useApp } from "../store.jsx";
import { LearnNote } from "../components/ui.jsx";

/*
  Learn page — explore and test the backend live.
  Includes APIs that aren't directly visible in Store/Admin:
    GET  /                  root
    GET  /health            health check
    GET  /api/async-demo    async/await demo
    POST /api/auth/token    form-data login (used by Swagger)
  Plus intentional failure demos to understand 401/403.
*/

const API_MAP = [
  ["GET", "/", "Public", "Store hero backend status", "main.py"],
  ["GET", "/health", "Public", "Green/red dot in navbar", "main.py"],
  ["GET", "/api/async-demo", "Public", "Try right on this page", "main.py"],
  ["POST", "/api/auth/register", "Public", "Register page", "routers/users.py"],
  ["POST", "/api/auth/login", "Public", "Login page (JSON)", "routers/users.py"],
  ["POST", "/api/auth/token", "Public", "Try right on this page (form)", "routers/users.py"],
  ["GET", "/api/auth/me", "Login", "Profile page + app startup", "dependencies.py"],
  ["PUT", "/api/auth/me", "Login", "Save profile", "routers/users.py"],
  ["GET", "/api/users", "Admin", "Admin → Users + Dashboard", "routers/users.py"],
  ["GET", "/api/users/{id}", "Admin", "Admin → User details", "routers/users.py"],
  ["PUT", "/api/users/{id}", "Admin", "Change role / active", "routers/users.py"],
  ["DELETE", "/api/users/{id}", "Admin", "Delete user", "routers/users.py"],
  ["POST", "/api/categories", "Admin", "Admin → New category", "routers/categories.py"],
  ["GET", "/api/categories", "Public", "Store chips + dropdown", "routers/categories.py"],
  ["GET", "/api/categories/{id}", "Public", "Product detail modal", "routers/categories.py"],
  ["PUT", "/api/categories/{id}", "Admin", "Edit category", "routers/categories.py"],
  ["DELETE", "/api/categories/{id}", "Admin", "Delete category", "routers/categories.py"],
  ["POST", "/api/products", "Admin", "Admin → New product", "routers/products.py"],
  ["GET", "/api/products", "Public", "Store list + search/filter", "routers/products.py"],
  ["GET", "/api/products/{id}", "Public", "Product detail modal", "routers/products.py"],
  ["PUT", "/api/products/{id}", "Admin", "Product edit form", "routers/products.py"],
  ["PATCH", "/api/products/{id}", "Admin", "Inline price/stock edit", "routers/products.py"],
  ["DELETE", "/api/products/{id}", "Admin", "Delete product", "routers/products.py"],
  ["POST", "/api/products/{id}/image", "Admin", "Image upload button", "routers/products.py"],
  ["GET", "/api/cart", "Customer", "Cart page + nav badge count", "routers/cart.py"],
  ["POST", "/api/cart/items", "Customer", "Add to Cart button", "routers/cart.py"],
  ["PATCH", "/api/cart/items/{id}", "Customer", "Quantity + / −", "routers/cart.py"],
  ["DELETE", "/api/cart/items/{id}", "Customer", "Remove item", "routers/cart.py"],
  ["DELETE", "/api/cart", "Customer", "Clear cart", "routers/cart.py"],
  ["POST", "/api/orders", "Customer", "Place order", "routers/orders.py"],
  ["GET", "/api/orders", "Customer", "My Orders page", "routers/orders.py"],
  ["GET", "/api/orders/{id}", "Customer", "Expand order details", "routers/orders.py"],
  ["GET", "/api/admin/orders", "Admin", "Admin → Orders", "routers/orders.py"],
  ["GET", "/api/admin/orders/{id}", "Admin", "Admin order details", "routers/orders.py"],
  ["PATCH", "/api/admin/orders/{id}/status", "Admin", "Status dropdown", "routers/orders.py"],
];

const CHANGES = [
  ["Stop the backend (Ctrl+C)", "Navbar dot turns red; every page shows 'Cannot connect to backend'. API Log shows status OFFLINE."],
  ["PATCH a product's price from Admin", "Store immediately shows the new price. Past order totals don't change (price snapshot)."],
  ["Cancel an order (Admin → Orders)", "Product stock increases back automatically. Check stock on the Store page."],
  ["Make a customer an admin (Admin → Users)", "That user gets access to the Admin Panel after logging in again."],
  ["Deactivate a user", "Even their existing token returns 401 — the backend checks is_active on every request."],
  ["Log in with a wrong password", "401 + 'Invalid email or password'. The backend doesn't reveal whether email or password was wrong."],
  ["Search for something that doesn't exist", "Backend returns total: 0 and the page shows an empty state. This is not an error."],
  ["Change the API URL in frontend/.env", "Frontend talks to the new backend. A restart is required because Vite reads env vars at startup."],
  ["Add a new field in the backend (models+schemas)", "It only appears in the frontend once you render it in the UI — API first, UI second."],
];

export default function LearnPage() {
  const { user, toast } = useApp();
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState("");

  async function tryCall(label, fn) {
    setBusy(label);
    setResult(null);
    try {
      const data = await fn();
      setResult({ label, ok: true, data });
    } catch (e) {
      setResult({ label, ok: false, data: { status: e.status, message: e.message } });
    } finally {
      setBusy("");
    }
  }

  const demos = [
    ["GET / (root)", () => api("/", { auth: false }),
      "async def endpoint. Welcome message + docs links."],
    ["GET /health", () => api("/health", { auth: false }),
      "Plain def endpoint, runs in threadpool. Powers the navbar status dot."],
    ["GET /api/async-demo", () => api("/api/async-demo", { auth: false }),
      "Pauses 0.1 seconds without blocking the server. Check the timing in API Log."],
    ["POST /api/auth/token (form login)", () => {
        const form = new FormData();
        form.append("username", "customer@example.com");
        form.append("password", "customer123");
        return api("/api/auth/token", { method: "POST", formData: form, auth: false });
      },
      "Form login used by Swagger Authorize. Only the format differs from JSON login; the token is identical."],
    ["Wrong password login (see 401)", () =>
        api("/api/auth/login", { method: "POST", auth: false,
          body: { email: "customer@example.com", password: "wrong-password" } }),
      "Intentional failure. 401 means authentication failed."],
    ["Admin API without admin role (see 403/401)", () => api("/api/users"),
      user?.role === "admin"
        ? "You are an admin, so this will succeed. Log in as a customer and try again to see 403."
        : "When logged out or logged in as customer, this fails: 401 if logged out, 403 if customer."],
  ];

  return (
    <main className="page">
      <h1>🎓 Learn Backend — Try It Live</h1>
      <p className="muted">
        Backend: <code>{API_BASE_URL}</code> • Swagger:{" "}
        <a href={`${API_BASE_URL}/docs`} target="_blank" rel="noreferrer">{API_BASE_URL}/docs</a>
      </p>

      <LearnNote title="Full lifecycle of a request">
        Button click → <code>src/api.js</code> attaches token → FastAPI matches the
        route → Pydantic validates data (422 if invalid) →
        <code> Depends()</code> checks login/role (401/403 if failed) →
        router function queries the database via SQLAlchemy → JSON returns matching
        the response schema. Every step appears in the API Log.
      </LearnNote>

      <section className="card">
        <h2>Try it live</h2>
        <div className="demo-grid">
          {demos.map(([label, fn, hint]) => (
            <div key={label} className="demo-box">
              <button className="btn ghost full" disabled={busy === label}
                onClick={() => tryCall(label, fn)}>
                {busy === label ? "Running..." : label}
              </button>
              <p className="muted">{hint}</p>
            </div>
          ))}
        </div>
        {result && (
          <div className={result.ok ? "result ok" : "result bad"}>
            <strong>{result.label} — {result.ok ? "Success" : "Failed (part of learning!)"}</strong>
            <pre>{JSON.stringify(result.data, null, 2)}</pre>
          </div>
        )}
      </section>

      <section className="card">
        <h2>What happens when you change things?</h2>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Try this</th><th>What happens (and why)</th></tr></thead>
            <tbody>
              {CHANGES.map(([change, effect]) => (
                <tr key={change}><td><strong>{change}</strong></td><td>{effect}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="card">
        <h2>All backend APIs — where are they used?</h2>
        <p className="muted">
          Every backend API is used somewhere in this frontend.
          Pick any row, perform that action in the UI, and match it in the API Log.
        </p>
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>Method</th><th>Endpoint</th><th>Access</th><th>Where in frontend</th><th>Backend file</th></tr>
            </thead>
            <tbody>
              {API_MAP.map(([method, path, access, where, file]) => (
                <tr key={`${method} ${path}`}>
                  <td><span className={`method m-${method}`}>{method}</span></td>
                  <td><code>{path}</code></td>
                  <td>{access}</td>
                  <td>{where}</td>
                  <td className="muted">{file}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="card">
        <h2>Express to FastAPI — mapped to this project</h2>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Express (what you know)</th><th>FastAPI (in this project)</th></tr></thead>
            <tbody>
              {[
                ["express.Router()", "APIRouter — app/routers/*.py"],
                ["authMiddleware", "Depends(get_current_user) — app/dependencies.py"],
                ["Joi / Zod validation", "Pydantic schemas — app/schemas.py"],
                ["Sequelize model", "SQLAlchemy model — app/models.py"],
                ["bcrypt", "Argon2 (pwdlib) — app/auth.py"],
                ["jsonwebtoken", "PyJWT — app/auth.py"],
                ["multer", "UploadFile — products router"],
                ["cors package", "CORSMiddleware — app/main.py"],
                ["swagger-jsdoc setup", "/docs auto-generated, zero config"],
                ["app.listen(8000)", "uvicorn app.main:app --reload"],
              ].map(([a, b]) => (
                <tr key={a}><td>{a}</td><td>{b}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
        <button className="btn primary" onClick={() => toast("The API Log is in the bottom-right corner — every request is recorded there.", "info")}>
          Where is the API Log?
        </button>
      </section>
    </main>
  );
}
