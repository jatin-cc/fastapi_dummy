import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, money } from "../api.js";
import { useApp } from "../store.jsx";
import { Empty, LearnNote, Modal, ProductImage, Spinner } from "../components/ui.jsx";

/*
  Store page — uses public APIs (works even without logging in):
    GET /api/categories
    GET /api/products?search=&category_id=&min_price=&max_price=&sort_by=&order=&page=&limit=
    GET /api/products/{id}   (detail modal)
    GET /api/categories/{id} (category name in detail modal)
  Clicking Add to Cart sends POST /api/cart/items (requires customer login).
*/
export default function Store() {
  const { user, toast, refreshCartCount, backendUp } = useApp();
  const navigate = useNavigate();
  const [categories, setCategories] = useState([]);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [detail, setDetail] = useState(null);
  const [filters, setFilters] = useState({
    search: "", category_id: "", min_price: "", max_price: "",
    sort_by: "created_at", order: "desc", page: 1, limit: 8,
  });

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== "" && value !== null) params.set(key, value);
    });
    try {
      const result = await api(`/api/products?${params.toString()}`, { auth: false });
      setData(result);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    api("/api/categories", { auth: false }).then(setCategories).catch(() => {});
  }, []);
  useEffect(() => { load(); }, [load]);

  const set = (patch) => setFilters((f) => ({ ...f, ...patch, page: patch.page ?? 1 }));

  async function openDetail(product) {
    // Show list data first, then fetch fresh details from the API —
    // so you can see GET /api/products/{id} running in the API Log.
    setDetail({ ...product, categoryName: "..." });
    try {
      const [fresh, category] = await Promise.all([
        api(`/api/products/${product.id}`, { auth: false }),
        api(`/api/categories/${product.category_id}`, { auth: false }).catch(() => null),
      ]);
      setDetail({ ...fresh, categoryName: category?.name || "-" });
    } catch (e) {
      toast(e.message, "error");
    }
  }

  async function addToCart(product) {
    if (!user) {
      toast("Please log in first — the cart belongs to a customer account.", "info");
      navigate("/login");
      return;
    }
    if (user.role !== "customer") {
      toast("Admins cannot use the cart (backend returns 403). Please log in as a customer.", "error");
      return;
    }
    try {
      await api("/api/cart/items", {
        method: "POST",
        body: { product_id: product.id, quantity: 1 },
      });
      toast(`${product.name} added to cart.`);
      refreshCartCount();
    } catch (e) {
      toast(e.message, "error");
    }
  }

  return (
    <main className="page">
      <section className="hero">
        <div>
          <h1>ShopKart</h1>
          <p>React store, FastAPI backend. Every click is a real API call — check the API Log below to see what went to the backend.</p>
          <div className="hero-actions">
            <a href="#products" className="btn primary">Browse Products</a>
            <Link to="/learn" className="btn ghost">How does the backend work?</Link>
          </div>
        </div>
        <div className="hero-card">
          <span className={`dot ${backendUp ? "ok" : backendUp === false ? "bad" : ""}`} />
          <strong>{backendUp === null ? "Checking backend..." : backendUp ? "Backend connected" : "Backend is offline"}</strong>
          <p>{backendUp ? "GET /health responded. APIs are ready." : "Run in terminal: uvicorn app.main:app --reload"}</p>
        </div>
      </section>

      <LearnNote title="Which backend APIs does this page use?">
        Products come from <code>GET /api/products</code>. Search, category, price,
        sort, and page are all sent as query parameters to the backend, and the
        SQLAlchemy query filters them there. Changing a filter means asking the
        backend a new query — nothing is hidden on the frontend. Open the API Log
        to see all query parameters in the URL.
      </LearnNote>

      <section id="products" className="toolbar card">
        <input
          className="search"
          placeholder="Search products... (e.g. shirt)"
          value={filters.search}
          onChange={(e) => set({ search: e.target.value })}
        />
        <select value={filters.category_id} onChange={(e) => set({ category_id: e.target.value })}>
          <option value="">All categories</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>{c.name}</option>
          ))}
        </select>
        <input type="number" min="0" placeholder="Min ₹" value={filters.min_price}
          onChange={(e) => set({ min_price: e.target.value })} className="price-input" />
        <input type="number" min="0" placeholder="Max ₹" value={filters.max_price}
          onChange={(e) => set({ max_price: e.target.value })} className="price-input" />
        <select value={filters.sort_by} onChange={(e) => set({ sort_by: e.target.value })}>
          <option value="created_at">Newest first (date)</option>
          <option value="price">Sort by price</option>
          <option value="name">Sort by name</option>
        </select>
        <select value={filters.order} onChange={(e) => set({ order: e.target.value })}>
          <option value="desc">Descending ↓</option>
          <option value="asc">Ascending ↑</option>
        </select>
        <select value={filters.limit} onChange={(e) => set({ limit: Number(e.target.value) })}>
          {[4, 8, 12, 20].map((n) => <option key={n} value={n}>{n} / page</option>)}
        </select>
      </section>

      <div className="chips">
        <button className={!filters.category_id ? "chip active" : "chip"} onClick={() => set({ category_id: "" })}>All</button>
        {categories.map((c) => (
          <button key={c.id}
            className={String(filters.category_id) === String(c.id) ? "chip active" : "chip"}
            onClick={() => set({ category_id: c.id })}>
            {c.name}
          </button>
        ))}
      </div>

      {error && <div className="alert error">{error}</div>}
      {loading ? (
        <Spinner label="Loading products from backend..." />
      ) : !data || data.items.length === 0 ? (
        <Empty title="No products found" hint="Try changing your search or filters. The backend returned total: 0." />
      ) : (
        <>
          <p className="muted">
            {data.total} product(s) found — page {data.page} / {data.total_pages || 1}
            <span className="learn-inline"> (these numbers come from the backend pagination response)</span>
          </p>
          <section className="grid">
            {data.items.map((product) => (
              <article key={product.id} className="product card hover">
                <button className="product-main" onClick={() => openDetail(product)}>
                  <ProductImage product={product} />
                  <h3>{product.name}</h3>
                  <p className="muted clamp">{product.description || "No description"}</p>
                </button>
                <div className="product-foot">
                  <div>
                    <strong className="price">{money(product.price)}</strong>
                    <span className={product.stock > 0 ? "stock ok" : "stock out"}>
                      {product.stock > 0 ? `${product.stock} in stock` : "Out of stock"}
                    </span>
                  </div>
                  <button className="btn primary small" disabled={product.stock === 0}
                    onClick={() => addToCart(product)}>
                    Add to Cart
                  </button>
                </div>
              </article>
            ))}
          </section>
          <div className="pagination">
            <button className="btn ghost" disabled={filters.page <= 1}
              onClick={() => set({ page: filters.page - 1 })}>← Previous</button>
            <span>Page {data.page} / {data.total_pages || 1}</span>
            <button className="btn ghost" disabled={filters.page >= data.total_pages}
              onClick={() => set({ page: filters.page + 1 })}>Next →</button>
          </div>
        </>
      )}

      {detail && (
        <Modal title={detail.name} onClose={() => setDetail(null)}>
          <ProductImage product={detail} large />
          <p>{detail.description || "No description"}</p>
          <div className="detail-grid">
            <span>Price</span><strong>{money(detail.price)}</strong>
            <span>Stock</span><strong>{detail.stock}</strong>
            <span>Category</span><strong>{detail.categoryName}</strong>
            <span>Product ID</span><strong>#{detail.id}</strong>
          </div>
          <LearnNote title="Opening details triggered 2 APIs">
            <code>GET /api/products/{detail.id}</code> and{" "}
            <code>GET /api/categories/{detail.category_id}</code>. In the backend,
            a product only stores category_id while the name lives in another table —
            so a second call is made. Both appear in the API Log.
          </LearnNote>
          <button className="btn primary full" disabled={detail.stock === 0}
            onClick={() => { addToCart(detail); setDetail(null); }}>
            Add to Cart — {money(detail.price)}
          </button>
        </Modal>
      )}
    </main>
  );
}
