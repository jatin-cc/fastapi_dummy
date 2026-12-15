import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, formatDate, money } from "../api.js";
import { useApp } from "../store.jsx";
import { Empty, LearnNote, Spinner, StatusBadge } from "../components/ui.jsx";

/*
  Cart page APIs:
    GET    /api/cart                    cart + total
    PATCH  /api/cart/items/{id}         update quantity
    DELETE /api/cart/items/{id}         remove one item
    DELETE /api/cart                    clear entire cart
    POST   /api/orders                  place order
*/
export function CartPage() {
  const { user, toast, setCartCount } = useApp();
  const navigate = useNavigate();
  const [cart, setCart] = useState(null);
  const [loading, setLoading] = useState(true);
  const [placing, setPlacing] = useState(false);

  const load = useCallback(async () => {
    try {
      const data = await api("/api/cart");
      setCart(data);
      setCartCount(data.total_items);
    } catch (e) {
      toast(e.message, "error");
    } finally {
      setLoading(false);
    }
  }, [setCartCount, toast]);

  useEffect(() => { if (user) load(); else setLoading(false); }, [user, load]);

  if (!user) return <Gate message="Customer login is required to view the cart." />;
  if (user.role !== "customer")
    return <Gate message="Admins do not have a cart — the backend enforces a customer-only rule (403). Please log in as a customer." />;
  if (loading) return <main className="page"><Spinner label="Loading cart..." /></main>;

  async function changeQty(item, quantity) {
    if (quantity < 1) return;
    try {
      const data = await api(`/api/cart/items/${item.id}`, { method: "PATCH", body: { quantity } });
      setCart(data);
      setCartCount(data.total_items);
    } catch (e) { toast(e.message, "error"); }
  }

  async function remove(item) {
    try {
      const data = await api(`/api/cart/items/${item.id}`, { method: "DELETE" });
      setCart(data);
      setCartCount(data.total_items);
      toast("Item removed from cart.");
    } catch (e) { toast(e.message, "error"); }
  }

  async function clear() {
    try {
      await api("/api/cart", { method: "DELETE" });
      setCart({ items: [], total_items: 0, total_price: 0 });
      setCartCount(0);
      toast("Cart cleared.");
    } catch (e) { toast(e.message, "error"); }
  }

  async function placeOrder() {
    setPlacing(true);
    try {
      const order = await api("/api/orders", { method: "POST" });
      toast(`Order #${order.id} placed — ${money(order.total_amount)}`);
      setCartCount(0);
      navigate("/orders");
    } catch (e) {
      toast(e.message, "error");
    } finally {
      setPlacing(false);
    }
  }

  return (
    <main className="page narrow">
      <h1>🛒 My Cart</h1>
      <LearnNote title="Where is the cart stored in the backend?">
        The cart is stored in the database&apos;s <code>cart_items</code> table, not in
        the browser — so if you log in from another browser, you still see the same
        cart. Updating quantity uses <code>PATCH</code> (only quantity is sent).
        Requesting more than available stock returns 400 from the backend — give it a try.
      </LearnNote>
      {!cart || cart.items.length === 0 ? (
        <Empty title="Your cart is empty" hint="Add items from the Store to place an order here." />
      ) : (
        <>
          <section className="card list">
            {cart.items.map((item) => (
              <div key={item.id} className="list-row">
                <div className="grow">
                  <strong>{item.product_name}</strong>
                  <p className="muted">{money(item.price)} × {item.quantity} = {money(item.subtotal)}</p>
                </div>
                <div className="qty">
                  <button onClick={() => changeQty(item, item.quantity - 1)}>−</button>
                  <span>{item.quantity}</span>
                  <button onClick={() => changeQty(item, item.quantity + 1)}>+</button>
                </div>
                <button className="btn danger small" onClick={() => remove(item)}>Remove</button>
              </div>
            ))}
          </section>
          <section className="card summary">
            <div><span>Total items</span><strong>{cart.total_items}</strong></div>
            <div><span>Total price</span><strong className="price">{money(cart.total_price)}</strong></div>
            <p className="muted">The backend calculates the total — the frontend never computes it, preventing price tampering.</p>
            <button className="btn primary full" onClick={placeOrder} disabled={placing}>
              {placing ? "Placing order..." : `Place Order — ${money(cart.total_price)}`}
            </button>
            <button className="btn ghost full" onClick={clear}>Clear Cart</button>
          </section>
          <LearnNote title="What happens in the backend when you place an order?">
            In a single transaction: check stock → create order (freezing the current
            price) → decrease stock → clear cart. If anything fails, everything rolls
            back. That&apos;s why product stock on the Store decreases right after ordering.
          </LearnNote>
        </>
      )}
    </main>
  );
}

/*
  Orders page APIs:
    GET /api/orders        all my orders
    GET /api/orders/{id}   single order details (on expand)
*/
export function OrdersPage() {
  const { user, toast } = useApp();
  const [orders, setOrders] = useState(null);
  const [openId, setOpenId] = useState(null);
  const [detail, setDetail] = useState(null);

  useEffect(() => {
    if (!user || user.role !== "customer") return;
    api("/api/orders").then(setOrders).catch((e) => toast(e.message, "error"));
  }, [user, toast]);

  if (!user) return <Gate message="Please log in to view your orders." />;
  if (user.role !== "customer")
    return <Gate message="Admins view all orders in the Admin Panel. This page is for a customer's own orders." />;
  if (!orders) return <main className="page"><Spinner label="Loading orders..." /></main>;

  async function toggle(order) {
    if (openId === order.id) { setOpenId(null); return; }
    setOpenId(order.id);
    setDetail(null);
    try {
      setDetail(await api(`/api/orders/${order.id}`));
    } catch (e) { toast(e.message, "error"); }
  }

  return (
    <main className="page narrow">
      <h1>📦 My Orders</h1>
      <LearnNote title="Who changes order status?">
        Customers can only view orders. Admins update status (pending → confirmed →
        shipped → delivered) from the Admin Panel. Log in as admin to change a
        status, then refresh here — same database, two views.
      </LearnNote>
      {orders.length === 0 ? (
        <Empty title="No orders yet" hint="Place your first order from the Cart." />
      ) : (
        <section className="stack">
          {orders.map((order) => (
            <article key={order.id} className="card">
              <button className="order-head" onClick={() => toggle(order)}>
                <span><strong>Order #{order.id}</strong> <span className="muted">{formatDate(order.created_at)}</span></span>
                <span className="row-gap">
                  <strong className="price">{money(order.total_amount)}</strong>
                  <StatusBadge status={order.status} />
                  <span>{openId === order.id ? "▲" : "▼"}</span>
                </span>
              </button>
              {openId === order.id && (
                detail ? (
                  <div className="order-items">
                    {detail.items.map((item) => (
                      <div key={item.id} className="list-row">
                        <span className="grow">{item.product_name} × {item.quantity}</span>
                        <span className="muted">order time price {money(item.price_at_purchase)}</span>
                        <strong>{money(item.subtotal)}</strong>
                      </div>
                    ))}
                    <p className="muted">
                      These details came from <code>GET /api/orders/{order.id}</code>.
                      The price is locked at order time — even if the admin updates the product price today, past orders stay unchanged.
                    </p>
                  </div>
                ) : <Spinner label="Loading order details..." />
              )}
            </article>
          ))}
        </section>
      )}
    </main>
  );
}

function Gate({ message }) {
  return (
    <main className="page narrow">
      <div className="card center">
        <h2>Login required</h2>
        <p className="muted">{message}</p>
        <Link className="btn primary" to="/login">Go to Login</Link>
      </div>
    </main>
  );
}
