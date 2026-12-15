import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, formatDate, money } from "../api.js";
import { useApp } from "../store.jsx";
import { Empty, Field, LearnNote, Modal, ProductImage, Spinner, StatusBadge } from "../components/ui.jsx";

/*
  Admin Panel — all of these APIs require an admin token.
  If opened with a customer token, the backend returns 403 everywhere:
  hiding a page on the frontend is not security; the real check
  happens inside backend's Depends(get_current_admin).
*/
export default function AdminPage() {
  const { user } = useApp();
  const [tab, setTab] = useState("dashboard");

  if (!user) {
    return (
      <main className="page narrow">
        <div className="card center">
          <h2>Admin login required</h2>
          <p className="muted">Demo admin: admin@example.com / admin123</p>
          <Link className="btn primary" to="/login">Go to Login</Link>
        </div>
      </main>
    );
  }
  if (user.role !== "admin") {
    return (
      <main className="page narrow">
        <div className="card center">
          <h2>403 — Admin access required</h2>
          <p className="muted">
            You are logged in as a customer. The backend returns the same response
            if you call an admin API — try the 403 demo button on the Learn page.
          </p>
          <Link className="btn primary" to="/">Back to Store</Link>
        </div>
      </main>
    );
  }

  const tabs = [
    ["dashboard", "Dashboard"],
    ["products", "Products"],
    ["categories", "Categories"],
    ["users", "Users"],
    ["orders", "Orders"],
  ];

  return (
    <main className="page">
      <h1>🛠️ Admin Panel</h1>
      <LearnNote title="Admin panel = same backend, higher permissions">
        Store and admin do not use separate backends. It is one FastAPI app;
        the backend inspects the role in the token to decide whether the API runs
        or returns 403. Any product created here immediately appears in the Store
        because they share the same database.
      </LearnNote>
      <nav className="tabs">
        {tabs.map(([key, label]) => (
          <button key={key} className={tab === key ? "tab active" : "tab"} onClick={() => setTab(key)}>
            {label}
          </button>
        ))}
      </nav>
      {tab === "dashboard" && <Dashboard go={setTab} />}
      {tab === "products" && <AdminProducts />}
      {tab === "categories" && <AdminCategories />}
      {tab === "users" && <AdminUsers />}
      {tab === "orders" && <AdminOrders />}
    </main>
  );
}

function Dashboard({ go }) {
  const { toast } = useApp();
  const [stats, setStats] = useState(null);
  useEffect(() => {
    Promise.all([
      api("/api/products?limit=1", { auth: false }),
      api("/api/categories", { auth: false }),
      api("/api/users"),
      api("/api/admin/orders"),
    ])
      .then(([products, categories, users, orders]) =>
        setStats({
          products: products.total,
          categories: categories.length,
          users: users.length,
          orders: orders.length,
          revenue: orders.filter((o) => o.status !== "cancelled")
            .reduce((sum, o) => sum + o.total_amount, 0),
          pending: orders.filter((o) => o.status === "pending").length,
        })
      )
      .catch((e) => toast(e.message, "error"));
  }, [toast]);

  if (!stats) return <Spinner label="Loading dashboard data..." />;
  const cards = [
    ["Products", stats.products, "products"],
    ["Categories", stats.categories, "categories"],
    ["Users", stats.users, "users"],
    ["Orders", stats.orders, "orders"],
    ["Pending orders", stats.pending, "orders"],
    ["Revenue (excl. cancelled)", money(stats.revenue), "orders"],
  ];
  return (
    <>
      <LearnNote title="Where do these dashboard numbers come from?">
        There is no separate dashboard API in the backend. The frontend calls
        4 APIs and counts them: products <code>total</code>, and the lengths of
        categories, users, and orders lists. You will see 4 requests in the API Log.
        For a small project, this is a completely fine approach.
      </LearnNote>
      <section className="stats-grid">
        {cards.map(([label, value, tab]) => (
          <button key={label} className="card stat hover" onClick={() => go(tab)}>
            <strong>{value}</strong>
            <span>{label}</span>
          </button>
        ))}
      </section>
    </>
  );
}

/* ------------------------------- Products ------------------------------- */
function AdminProducts() {
  const { toast } = useApp();
  const [products, setProducts] = useState(null);
  const [categories, setCategories] = useState([]);
  const [editing, setEditing] = useState(null); // null | {} new | product edit
  const [search, setSearch] = useState("");

  const load = useCallback(async () => {
    try {
      const [data, cats] = await Promise.all([
        api(`/api/products?limit=100${search ? `&search=${encodeURIComponent(search)}` : ""}`, { auth: false }),
        api("/api/categories", { auth: false }),
      ]);
      setProducts(data.items);
      setCategories(cats);
    } catch (e) { toast(e.message, "error"); }
  }, [search, toast]);

  useEffect(() => { load(); }, [load]);

  async function quickPatch(product, patch) {
    try {
      await api(`/api/products/${product.id}`, { method: "PATCH", body: patch });
      toast(`PATCH succeeded — updated only ${Object.keys(patch).join(", ")}.`);
      load();
    } catch (e) { toast(e.message, "error"); }
  }

  async function remove(product) {
    if (!confirm(`Delete "${product.name}"? Its image file will also be deleted.`)) return;
    try {
      await api(`/api/products/${product.id}`, { method: "DELETE" });
      toast("Product deleted.");
      load();
    } catch (e) { toast(e.message, "error"); }
  }

  async function uploadImage(product, file) {
    if (!file) return;
    const formData = new FormData();
    formData.append("file", file);
    try {
      await api(`/api/products/${product.id}/image`, { method: "POST", formData });
      toast("Image uploaded. It will now appear on the Store.");
      load();
    } catch (e) { toast(e.message, "error"); }
  }

  if (!products) return <Spinner />;
  return (
    <section>
      <LearnNote title="Understand PUT vs PATCH here">
        &quot;Edit (PUT)&quot; sends the full form — all fields. Changing a value in the
        small price/stock box and pressing Enter sends <code>PATCH</code> with
        only that single field. Check the API Log after both to see the difference.
        Image upload sends multipart form data instead of JSON (like multer).
      </LearnNote>
      <div className="toolbar">
        <input className="search" placeholder="Search products..." value={search}
          onChange={(e) => setSearch(e.target.value)} />
        <button className="btn primary" onClick={() => setEditing({})}>+ New Product</button>
      </div>
      {products.length === 0 ? <Empty title="No products found" /> : (
        <div className="table-wrap card">
          <table>
            <thead>
              <tr><th>Product</th><th>Price (PATCH)</th><th>Stock (PATCH)</th><th>Category</th><th>Actions</th></tr>
            </thead>
            <tbody>
              {products.map((p) => (
                <tr key={p.id}>
                  <td>
                    <div className="row-gap">
                      <ProductImage product={p} />
                      <div><strong>{p.name}</strong><p className="muted">#{p.id}</p></div>
                    </div>
                  </td>
                  <td>
                    <input className="mini-input" type="number" min="1" defaultValue={p.price}
                      onKeyDown={(e) => e.key === "Enter" && quickPatch(p, { price: Number(e.target.value) })} />
                  </td>
                  <td>
                    <input className="mini-input" type="number" min="0" defaultValue={p.stock}
                      onKeyDown={(e) => e.key === "Enter" && quickPatch(p, { stock: Number(e.target.value) })} />
                  </td>
                  <td>{categories.find((c) => c.id === p.category_id)?.name || p.category_id}</td>
                  <td>
                    <div className="row-gap wrap">
                      <button className="btn ghost small" onClick={() => setEditing(p)}>Edit (PUT)</button>
                      <label className="btn ghost small file-label">
                        Image
                        <input type="file" accept="image/*" hidden
                          onChange={(e) => uploadImage(p, e.target.files[0])} />
                      </label>
                      <button className="btn danger small" onClick={() => remove(p)}>Delete</button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {editing && (
        <ProductForm
          product={editing.id ? editing : null}
          categories={categories}
          onClose={() => setEditing(null)}
          onSaved={() => { setEditing(null); load(); }}
        />
      )}
    </section>
  );
}

function ProductForm({ product, categories, onClose, onSaved }) {
  const { toast } = useApp();
  const [form, setForm] = useState({
    name: product?.name || "",
    description: product?.description || "",
    price: product?.price || "",
    stock: product?.stock ?? 10,
    category_id: product?.category_id || categories[0]?.id || "",
  });
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    const body = {
      name: form.name,
      description: form.description || null,
      price: Number(form.price),
      stock: Number(form.stock),
      category_id: Number(form.category_id),
    };
    try {
      if (product) {
        await api(`/api/products/${product.id}`, { method: "PUT", body });
        toast("Product updated via PUT (entire form sent).");
      } else {
        await api("/api/products", { method: "POST", body });
        toast("New product created. It will appear in the Store.");
      }
      onSaved();
    } catch (err) { toast(err.message, "error"); }
    finally { setBusy(false); }
  }

  return (
    <Modal title={product ? `Edit Product #${product.id} (PUT)` : "New Product (POST)"} onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <Field label="Name">
          <input required minLength={2} value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })} />
        </Field>
        <Field label="Description">
          <textarea rows={3} value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })} />
        </Field>
        <div className="form-row">
          <Field label="Price ₹" hint="Must be greater than 0, otherwise backend returns 422">
            <input required type="number" min="1" step="any" value={form.price}
              onChange={(e) => setForm({ ...form, price: e.target.value })} />
          </Field>
          <Field label="Stock">
            <input required type="number" min="0" value={form.stock}
              onChange={(e) => setForm({ ...form, stock: e.target.value })} />
          </Field>
        </div>
        <Field label="Category">
          <select required value={form.category_id}
            onChange={(e) => setForm({ ...form, category_id: e.target.value })}>
            {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
        </Field>
        <button className="btn primary full" disabled={busy}>
          {busy ? "Saving..." : product ? "Save with PUT" : "Create Product"}
        </button>
      </form>
    </Modal>
  );
}

/* ------------------------------ Categories ------------------------------ */
function AdminCategories() {
  const { toast } = useApp();
  const [categories, setCategories] = useState(null);
  const [editing, setEditing] = useState(null);

  const load = useCallback(async () => {
    try { setCategories(await api("/api/categories", { auth: false })); }
    catch (e) { toast(e.message, "error"); }
  }, [toast]);
  useEffect(() => { load(); }, [load]);

  async function remove(category) {
    if (!confirm(`Delete "${category.name}"?`)) return;
    try {
      await api(`/api/categories/${category.id}`, { method: "DELETE" });
      toast("Category deleted.");
      load();
    } catch (e) {
      // If products are linked, the backend returns 400 — helpful error to observe.
      toast(e.message, "error");
    }
  }

  if (!categories) return <Spinner />;
  return (
    <section>
      <LearnNote title="When does deleting a category fail?">
        Deleting a category that still has products returns 400 from the backend —
        otherwise products would be left without a category. Delete or move the
        products to another category first (via Product Edit), then delete will succeed.
      </LearnNote>
      <div className="toolbar">
        <span className="muted">{categories.length} categories</span>
        <button className="btn primary" onClick={() => setEditing({})}>+ New Category</button>
      </div>
      <div className="stack">
        {categories.map((c) => (
          <article key={c.id} className="card list-row">
            <div className="grow">
              <strong>{c.name}</strong>
              <p className="muted">{c.description || "No description"} • #{c.id}</p>
            </div>
            <button className="btn ghost small" onClick={() => setEditing(c)}>Edit (PUT)</button>
            <button className="btn danger small" onClick={() => remove(c)}>Delete</button>
          </article>
        ))}
      </div>
      {editing && (
        <CategoryForm
          category={editing.id ? editing : null}
          onClose={() => setEditing(null)}
          onSaved={() => { setEditing(null); load(); }}
        />
      )}
    </section>
  );
}

function CategoryForm({ category, onClose, onSaved }) {
  const { toast } = useApp();
  const [form, setForm] = useState({
    name: category?.name || "", description: category?.description || "",
  });
  async function submit(e) {
    e.preventDefault();
    const body = { name: form.name, description: form.description || null };
    try {
      if (category) await api(`/api/categories/${category.id}`, { method: "PUT", body });
      else await api("/api/categories", { method: "POST", body });
      toast(category ? "Category updated." : "Category created.");
      onSaved();
    } catch (err) { toast(err.message, "error"); }
  }
  return (
    <Modal title={category ? "Edit Category (PUT)" : "New Category (POST)"} onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <Field label="Name" hint="Duplicate name returns 409 from backend">
          <input required minLength={2} value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })} />
        </Field>
        <Field label="Description">
          <textarea rows={2} value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })} />
        </Field>
        <button className="btn primary full">Save</button>
      </form>
    </Modal>
  );
}

/* --------------------------------- Users -------------------------------- */
function AdminUsers() {
  const { toast, user: me } = useApp();
  const [users, setUsers] = useState(null);
  const [detail, setDetail] = useState(null);

  const load = useCallback(async () => {
    try { setUsers(await api("/api/users")); }
    catch (e) { toast(e.message, "error"); }
  }, [toast]);
  useEffect(() => { load(); }, [load]);

  async function openDetail(u) {
    try { setDetail(await api(`/api/users/${u.id}`)); }
    catch (e) { toast(e.message, "error"); }
  }

  async function update(u, patch) {
    try {
      await api(`/api/users/${u.id}`, { method: "PUT", body: patch });
      toast(`User #${u.id} updated.`);
      load();
      if (detail?.id === u.id) setDetail({ ...detail, ...patch });
    } catch (e) { toast(e.message, "error"); }
  }

  async function remove(u) {
    if (!confirm(`Delete ${u.email}?`)) return;
    try {
      await api(`/api/users/${u.id}`, { method: "DELETE" });
      toast("User deleted.");
      load();
    } catch (e) { toast(e.message, "error"); }
  }

  if (!users) return <Spinner />;
  return (
    <section>
      <LearnNote title="What happens when you change a role?">
        Promote a customer to admin and they will see the Admin Panel on their
        next login — the backend reads the fresh role from the database on every
        request. Deactivate a user and even their existing token stops working (401).
        The backend also prevents you from deleting yourself.
      </LearnNote>
      <div className="table-wrap card">
        <table>
          <thead>
            <tr><th>User</th><th>Role</th><th>Active</th><th>Created</th><th>Actions</th></tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id}>
                <td><strong>{u.name}</strong><p className="muted">{u.email} • #{u.id}</p></td>
                <td>
                  <select value={u.role} disabled={u.id === me.id}
                    onChange={(e) => update(u, { role: e.target.value })}>
                    <option value="customer">customer</option>
                    <option value="admin">admin</option>
                  </select>
                </td>
                <td>
                  <button className={u.is_active ? "chip active" : "chip"}
                    disabled={u.id === me.id}
                    onClick={() => update(u, { is_active: !u.is_active })}>
                    {u.is_active ? "Active" : "Inactive"}
                  </button>
                </td>
                <td className="muted">{formatDate(u.created_at)}</td>
                <td>
                  <div className="row-gap wrap">
                    <button className="btn ghost small" onClick={() => openDetail(u)}>Detail</button>
                    <button className="btn danger small" disabled={u.id === me.id}
                      onClick={() => remove(u)}>Delete</button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {detail && (
        <Modal title={`User #${detail.id}`} onClose={() => setDetail(null)}>
          <div className="detail-grid">
            <span>Name</span><strong>{detail.name}</strong>
            <span>Email</span><strong>{detail.email}</strong>
            <span>Role</span><strong>{detail.role}</strong>
            <span>Active</span><strong>{detail.is_active ? "Yes" : "No"}</strong>
            <span>Created</span><strong>{formatDate(detail.created_at)}</strong>
          </div>
          <LearnNote title="Why is the password not visible?">
            This detail comes from <code>GET /api/users/{detail.id}</code>. The
            backend response schema (UserResponse) does not include a password
            field at all — so a hash can never leak by mistake. That&apos;s the safety
            of response_model.
          </LearnNote>
        </Modal>
      )}
    </section>
  );
}

/* --------------------------------- Orders -------------------------------- */
function AdminOrders() {
  const { toast } = useApp();
  const [orders, setOrders] = useState(null);
  const [detail, setDetail] = useState(null);
  const [filter, setFilter] = useState("");

  const load = useCallback(async () => {
    try { setOrders(await api("/api/admin/orders")); }
    catch (e) { toast(e.message, "error"); }
  }, [toast]);
  useEffect(() => { load(); }, [load]);

  async function openDetail(order) {
    try { setDetail(await api(`/api/admin/orders/${order.id}`)); }
    catch (e) { toast(e.message, "error"); }
  }

  async function changeStatus(order, status) {
    try {
      await api(`/api/admin/orders/${order.id}/status`, { method: "PATCH", body: { status } });
      toast(status === "cancelled"
        ? "Order cancelled — stock has been restored, check it in the Store."
        : `Order #${order.id} is now ${status}. The customer will see this too.`);
      load();
      if (detail?.id === order.id) setDetail({ ...detail, status });
    } catch (e) { toast(e.message, "error"); }
  }

  if (!orders) return <Spinner />;
  const shown = filter ? orders.filter((o) => o.status === filter) : orders;
  return (
    <section>
      <LearnNote title="Order status flow">
        pending → confirmed → shipped → delivered. Status cannot be changed after
        delivered (backend returns 400). Cancelling restores item stock automatically.
        Updating status uses <code>PATCH</code> because only one field changes.
      </LearnNote>
      <div className="chips">
        {["", "pending", "confirmed", "shipped", "delivered", "cancelled"].map((s) => (
          <button key={s || "all"} className={filter === s ? "chip active" : "chip"}
            onClick={() => setFilter(s)}>
            {s || "All orders"}
          </button>
        ))}
      </div>
      {shown.length === 0 ? <Empty title="No orders with this status" /> : (
        <div className="table-wrap card">
          <table>
            <thead>
              <tr><th>Order</th><th>Customer ID</th><th>Total</th><th>Change Status (PATCH)</th><th></th></tr>
            </thead>
            <tbody>
              {shown.map((o) => (
                <tr key={o.id}>
                  <td><strong>#{o.id}</strong><p className="muted">{formatDate(o.created_at)}</p></td>
                  <td>#{o.user_id}</td>
                  <td><strong className="price">{money(o.total_amount)}</strong></td>
                  <td>
                    <div className="row-gap">
                      <StatusBadge status={o.status} />
                      <select value={o.status} onChange={(e) => changeStatus(o, e.target.value)}>
                        {["pending", "confirmed", "shipped", "delivered", "cancelled"].map((s) => (
                          <option key={s} value={s}>{s}</option>
                        ))}
                      </select>
                    </div>
                  </td>
                  <td><button className="btn ghost small" onClick={() => openDetail(o)}>Detail</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {detail && (
        <Modal title={`Order #${detail.id} — ${detail.status}`} onClose={() => setDetail(null)}>
          <div className="order-items">
            {detail.items.map((item) => (
              <div key={item.id} className="list-row">
                <span className="grow">{item.product_name} × {item.quantity}</span>
                <strong>{money(item.subtotal)}</strong>
              </div>
            ))}
            <div className="list-row">
              <span className="grow"><strong>Total</strong></span>
              <strong className="price">{money(detail.total_amount)}</strong>
            </div>
          </div>
          <LearnNote title="Why is there a separate admin detail API?">
            Customer&apos;s <code>GET /api/orders/{detail.id}</code> only returns their
            own order. Admin&apos;s <code>GET /api/admin/orders/{detail.id}</code> can
            view anyone&apos;s order. Same data, two permission levels — that&apos;s what RBAC means.
          </LearnNote>
        </Modal>
      )}
    </section>
  );
}
