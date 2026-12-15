import { Link, NavLink, Route, Routes, useNavigate } from "react-router-dom";
import { API_BASE_URL } from "./api.js";
import { useApp } from "./store.jsx";
import { ApiDrawer, Toasts } from "./components/ui.jsx";
import Store from "./pages/Store.jsx";
import { CartPage, OrdersPage } from "./pages/CartOrders.jsx";
import { LoginPage, ProfilePage, RegisterPage } from "./pages/AuthProfile.jsx";
import AdminPage from "./pages/Admin.jsx";
import LearnPage from "./pages/Learn.jsx";

/*
  App.jsx — layout + routing.
  The nav shows/hides links based on role, but remember:
  this is only UI. The backend enforces real permissions on every API.
  A customer can manually open /admin in the URL,
  but they won't get any data — the backend will return 403.
*/
export default function App() {
  const { user, logout, cartCount, learnMode, toggleLearn, backendUp } = useApp();
  const navigate = useNavigate();

  return (
    <div className="app">
      <header className="nav">
        <Link to="/" className="brand">
          🛍️ ShopKart
          <span className="brand-sub">Learn FastAPI</span>
        </Link>
        <nav className="nav-links">
          <NavLink to="/" end>Store</NavLink>
          {user?.role === "customer" && (
            <>
              <NavLink to="/cart">
                Cart {cartCount > 0 && <span className="cart-badge">{cartCount}</span>}
              </NavLink>
              <NavLink to="/orders">Orders</NavLink>
            </>
          )}
          {user?.role === "admin" && <NavLink to="/admin">Admin Panel</NavLink>}
          <NavLink to="/learn">🎓 Learn</NavLink>
        </nav>
        <div className="nav-right">
          <span className="backend-status" title={`Backend: ${API_BASE_URL}`}>
            <span className={`dot ${backendUp ? "ok" : backendUp === false ? "bad" : ""}`} />
            {backendUp === null ? "Checking" : backendUp ? "API Live" : "API Down"}
          </span>
          <button
            className={learnMode ? "chip active" : "chip"}
            onClick={toggleLearn}
            title="Show/hide explanation boxes"
          >
            Learn Mode {learnMode ? "ON" : "OFF"}
          </button>
          {user ? (
            <>
              <Link to="/profile" className="user-chip">
                {user.name} <span className="role-tag">{user.role}</span>
              </Link>
              <button className="btn ghost small" onClick={() => { logout(); navigate("/"); }}>
                Logout
              </button>
            </>
          ) : (
            <>
              <Link className="btn ghost small" to="/login">Login</Link>
              <Link className="btn primary small" to="/register">Register</Link>
            </>
          )}
        </div>
      </header>

      <Routes>
        <Route path="/" element={<Store />} />
        <Route path="/cart" element={<CartPage />} />
        <Route path="/orders" element={<OrdersPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/profile" element={<ProfilePage />} />
        <Route path="/admin" element={<AdminPage />} />
        <Route path="/learn" element={<LearnPage />} />
        <Route path="*" element={
          <main className="page narrow">
            <div className="card center">
              <h2>404 — Page not found</h2>
              <p className="muted">This is a frontend 404. Backend 404 errors appear in the API Log.</p>
              <Link className="btn primary" to="/">Go to Store</Link>
            </div>
          </main>
        } />
      </Routes>

      <footer className="footer">
        <span>React + FastAPI learning project • Backend: {API_BASE_URL}</span>
        <a href={`${API_BASE_URL}/docs`} target="_blank" rel="noreferrer">Swagger /docs ↗</a>
      </footer>

      <Toasts />
      <ApiDrawer />
    </div>
  );
}
