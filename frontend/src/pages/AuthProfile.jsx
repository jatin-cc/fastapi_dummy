import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, formatDate } from "../api.js";
import { useApp } from "../store.jsx";
import { Field, LearnNote } from "../components/ui.jsx";

/*
  Auth APIs:
    POST /api/auth/register   new customer account
    POST /api/auth/login      JSON login -> JWT token
    GET  /api/auth/me         profile from token
    PUT  /api/auth/me         update profile
  (You can also try POST /api/auth/token form-login on the Learn page.)
*/
export function LoginPage() {
  const { login, toast } = useApp();
  const navigate = useNavigate();
  const [form, setForm] = useState({ email: "", password: "" });
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    try {
      const user = await login(form.email, form.password);
      toast(`Welcome, ${user.name}! Role: ${user.role}`);
      navigate(user.role === "admin" ? "/admin" : "/");
    } catch (err) {
      toast(err.message, "error");
    } finally {
      setBusy(false);
    }
  }

  const fill = (email, password) => setForm({ email, password });

  return (
    <main className="page narrow">
      <h1>Login</h1>
      <LearnNote title="What happens in the backend on login?">
        The password is verified against the Argon2 hash stored in the database.
        If valid, the backend returns a JWT token, which is saved in the browser&apos;s
        localStorage. Every request after that sends <code>Authorization: Bearer token</code> —
        check the API Log; a wrong password returns 401.
      </LearnNote>
      <form className="card form" onSubmit={submit}>
        <Field label="Email">
          <input type="email" required value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
            placeholder="customer@example.com" />
        </Field>
        <Field label="Password">
          <input type="password" required value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
            placeholder="••••••••" />
        </Field>
        <button className="btn primary full" disabled={busy}>
          {busy ? "Logging in..." : "Login"}
        </button>
        <div className="demo-row">
          <span className="muted">Fill demo:</span>
          <button type="button" className="chip" onClick={() => fill("customer@example.com", "customer123")}>Customer</button>
          <button type="button" className="chip" onClick={() => fill("admin@example.com", "admin123")}>Admin</button>
        </div>
        <p className="muted center">Don&apos;t have an account? <Link to="/register">Register</Link></p>
      </form>
    </main>
  );
}

export function RegisterPage() {
  const { toast } = useApp();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    try {
      await api("/api/auth/register", { method: "POST", body: form, auth: false });
      toast("Account created! Please log in now.");
      navigate("/login");
    } catch (err) {
      toast(err.message, "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="page narrow">
      <h1>Register</h1>
      <LearnNote title="Why doesn't Register ask for a role?">
        The backend never accepts a role from the client — every new account is
        created as a customer. Otherwise anyone could make themselves an admin.
        A password under 6 characters or an invalid email triggers Pydantic 422
        validation with the field name in the message. Reusing an existing email
        returns 409. Try both and watch the API Log.
      </LearnNote>
      <form className="card form" onSubmit={submit}>
        <Field label="Name">
          <input required minLength={2} value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Your name" />
        </Field>
        <Field label="Email">
          <input type="email" required value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="you@example.com" />
        </Field>
        <Field label="Password" hint="Minimum 6 characters (enforced by backend)">
          <input type="password" required minLength={6} value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="••••••••" />
        </Field>
        <button className="btn primary full" disabled={busy}>
          {busy ? "Creating account..." : "Create Account"}
        </button>
        <p className="muted center">Already have an account? <Link to="/login">Login</Link></p>
      </form>
    </main>
  );
}

export function ProfilePage() {
  const { user, setUser, toast, logout } = useApp();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", email: "" });
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!user) return;
    api("/api/auth/me")
      .then((me) => { setUser(me); setForm({ name: me.name, email: me.email }); })
      .catch((e) => toast(e.message, "error"));
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  if (!user) {
    return (
      <main className="page narrow">
        <div className="card center">
          <h2>Login required</h2>
          <Link className="btn primary" to="/login">Go to Login</Link>
        </div>
      </main>
    );
  }

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    try {
      const updated = await api("/api/auth/me", { method: "PUT", body: form });
      setUser(updated);
      toast("Profile updated (PUT /api/auth/me).");
    } catch (err) {
      toast(err.message, "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="page narrow">
      <h1>👤 My Profile</h1>
      <LearnNote title="This data came from your token">
        As soon as the page opened, <code>GET /api/auth/me</code> ran. The backend
        reads the user ID inside the token and returns a fresh profile from the
        database — so if you change your name and save, the navbar updates too.
        Using someone else&apos;s email returns 409 from the backend.
      </LearnNote>
      <section className="card detail-grid">
        <span>User ID</span><strong>#{user.id}</strong>
        <span>Role</span><strong>{user.role}</strong>
        <span>Joined</span><strong>{formatDate(user.created_at)}</strong>
        <span>Status</span><strong>{user.is_active ? "Active" : "Deactivated"}</strong>
      </section>
      <form className="card form" onSubmit={submit}>
        <Field label="Name">
          <input required minLength={2} value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })} />
        </Field>
        <Field label="Email">
          <input type="email" required value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })} />
        </Field>
        <button className="btn primary full" disabled={busy}>
          {busy ? "Saving..." : "Save Profile (PUT)"}
        </button>
        <button type="button" className="btn danger full"
          onClick={() => { logout(); navigate("/"); }}>
          Logout
        </button>
      </form>
    </main>
  );
}
