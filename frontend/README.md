# ShopKart Frontend — React Store + Admin Panel (Learning UI)

React (JavaScript) + Vite frontend that uses **every API** from the FastAPI backend.
Backend default: `http://localhost:8000` • Frontend: `http://localhost:5173`

## How to Run (2 terminals)

**Terminal 1 — Backend** (in project root `fastapi/`):
```bash
# after activating .venv
uvicorn app.main:app --reload
```

**Terminal 2 — Frontend** (inside this `frontend/` folder):
```bash
npm install     # first time only
npm run dev
```

Then open in your browser: http://localhost:5173

Demo logins:
- Customer: `customer@example.com` / `customer123`
- Admin: `admin@example.com` / `admin123`

> Seed demo data first using `python seed.py` in the backend, otherwise the store will be empty.

## Changing the Backend URL

Copy `.env.example` to `.env`:
```env
VITE_API_BASE_URL=http://localhost:8000
```
Restart the frontend after changing the URL (Ctrl+C, then `npm run dev`).
If you change the backend port, make sure the frontend origin is allowed in backend CORS
(`app/main.py` → CORSMiddleware; ports 5173 and 3000 are already allowed).

## What's Inside

| Page | Features | Backend APIs |
|---|---|---|
| Store `/` | Search, category, price filter, sort, pagination, product detail, add to cart | GET categories/products, GET product/category by id, POST cart item |
| Cart `/cart` | Quantity +/-, remove item, clear cart, place order | GET/PATCH/DELETE cart, POST orders |
| Orders `/orders` | My orders + expandable details | GET orders, GET order by id |
| Login/Register | JWT login, new account, demo fill buttons | POST login/register |
| Profile `/profile` | View + update profile | GET/PUT auth/me |
| Admin `/admin` | Dashboard, products/categories/users/orders CRUD, image upload, status change | All admin APIs |
| Learn `/learn` | Live API try, 401/403 demo, API map, change→effect table | /, /health, async-demo, auth/token + all |

## Learning Features (Inside the UI)

- **Learn Mode ON/OFF** (in navbar): When ON, shows explanation boxes on every
  page describing which part of the backend is running and what changes do.
- **API Log** (bottom-right button): Shows every backend request triggered by
  your clicks — method, path, status code, duration, and backend file explanation.
- **API Live/Down dot** (in navbar): Backend status from `GET /health`.

## Code Structure

```text
frontend/
├── src/
│   ├── api.js            # Single API client: base URL, token, error handling, API log
│   ├── store.jsx         # Global state: user, cart count, toast, learn mode
│   ├── App.jsx           # Layout + routing + nav
│   ├── styles.css        # All styling (colors in :root variables)
│   ├── components/ui.jsx # LearnNote, Modal, API drawer, toast, badges
│   └── pages/
│       ├── Store.jsx         # Product list + detail
│       ├── CartOrders.jsx    # Cart + my orders
│       ├── AuthProfile.jsx   # Login, register, profile
│       ├── Admin.jsx         # Admin panel (5 tabs)
│       └── Learn.jsx         # Live try + API map
├── .env.example
├── package.json
└── vite.config.js
```

Every file has a comment at the top explaining which part of the backend it talks to.
Suggested reading order: `api.js` → `store.jsx` → `Store.jsx` → `CartOrders.jsx` →
`Admin.jsx` → `Learn.jsx`. Keep the API Log open as you explore.

## Common Errors

| Issue | Cause | Fix |
|---|---|---|
| "API Down" in navbar, no products | Backend is not running | Start uvicorn in Terminal 1 |
| Store is empty | Seed data not loaded | Run `python seed.py` in backend |
| 401 on login | Wrong email/password | Use demo credentials above |
| 403 on Admin page | Logged in as customer | Log in as admin |
| CORS error in console | Frontend origin not allowed | Add your origin to backend `main.py` CORS |
| Port 5173 busy | Another Vite server is running | Stop it or run `npm run dev -- --port 5174` (and add 5174 to CORS) |
