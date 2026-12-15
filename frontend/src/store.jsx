import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, tokenStore } from "./api.js";

/*
  store.jsx — global state (React Context).
  Learn: user/token is needed on every page, so we used Context instead
  of prop drilling. The token stays in localStorage so login persists on
  refresh. The backend verifies the token on every request; on the frontend,
  role is only used to show/hide UI — real security lives in backend's
  Depends(get_current_admin).
*/
const AppContext = createContext(null);
export const useApp = () => useContext(AppContext);

export function AppProvider({ children }) {
  const [user, setUser] = useState(() => tokenStore.user());
  const [cartCount, setCartCount] = useState(0);
  const [toasts, setToasts] = useState([]);
  const [learnMode, setLearnMode] = useState(
    () => localStorage.getItem("shopkart_learn") !== "off"
  );
  const [backendUp, setBackendUp] = useState(null); // null=checking

  const toast = useCallback((message, type = "success") => {
    const id = Date.now() + Math.random();
    setToasts((t) => [...t, { id, message, type }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 3800);
  }, []);

  const refreshCartCount = useCallback(async (currentUser = user) => {
    if (!currentUser || currentUser.role !== "customer") {
      setCartCount(0);
      return;
    }
    try {
      const cart = await api("/api/cart");
      setCartCount(cart.total_items);
    } catch {
      setCartCount(0);
    }
  }, [user]);

  const login = useCallback(
    async (email, password) => {
      const data = await api("/api/auth/login", {
        method: "POST",
        body: { email, password },
        auth: false,
      });
      tokenStore.set(data.access_token, data.user);
      setUser(data.user);
      refreshCartCount(data.user);
      return data.user;
    },
    [refreshCartCount]
  );

  const logout = useCallback(() => {
    tokenStore.clear();
    setUser(null);
    setCartCount(0);
    toast("Logged out. Token removed from localStorage.", "info");
  }, [toast]);

  const toggleLearn = useCallback(() => {
    setLearnMode((v) => {
      localStorage.setItem("shopkart_learn", v ? "off" : "on");
      return !v;
    });
  }, []);

  // On app load: check if backend is alive and whether the stored token is still valid.
  useEffect(() => {
    api("/health", { auth: false })
      .then(() => setBackendUp(true))
      .catch(() => setBackendUp(false));
    if (tokenStore.get()) {
      api("/api/auth/me")
        .then((me) => {
          setUser(me);
          refreshCartCount(me);
        })
        .catch(() => setUser(null));
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <AppContext.Provider
      value={{
        user, setUser, login, logout,
        cartCount, setCartCount, refreshCartCount,
        toast, toasts, learnMode, toggleLearn, backendUp, setBackendUp,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}
