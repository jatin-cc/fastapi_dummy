import { useEffect, useState } from "react";
import { apiLog, imageUrl, subscribeApiLog } from "../api.js";
import { useApp } from "../store.jsx";

/*
  LearnNote — small explanation box on each page.
  Turning "Learn Mode" off hides these boxes so the site looks
  like a normal store. Keep it on while learning the backend.
*/
export function LearnNote({ title, children }) {
  const { learnMode } = useApp();
  if (!learnMode) return null;
  return (
    <aside className="learn-note">
      <span className="learn-badge">Learn Backend</span>
      <div>
        <strong>{title}</strong>
        <p>{children}</p>
      </div>
    </aside>
  );
}

export function ProductImage({ product, large = false }) {
  const src = imageUrl(product.image_url);
  if (src) return <img className={large ? "pimg large" : "pimg"} src={src} alt={product.name} />;
  // Gradient placeholder with the first letter of the name if no image is uploaded.
  const hue = (product.id * 47) % 360;
  return (
    <div
      className={large ? "pimg placeholder large" : "pimg placeholder"}
      style={{ background: `linear-gradient(135deg, hsl(${hue} 70% 55%), hsl(${(hue + 60) % 360} 70% 40%))` }}
    >
      {product.name?.slice(0, 1) || "?"}
    </div>
  );
}

export function StatusBadge({ status }) {
  return <span className={`badge status-${status}`}>{status}</span>;
}

export function Spinner({ label = "Loading..." }) {
  return (
    <div className="spinner-wrap">
      <div className="spinner" />
      <span>{label}</span>
    </div>
  );
}

export function Empty({ title, hint }) {
  return (
    <div className="empty">
      <div className="empty-icon">○</div>
      <strong>{title}</strong>
      {hint && <p>{hint}</p>}
    </div>
  );
}

export function Modal({ title, onClose, children, wide = false }) {
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className={wide ? "modal wide" : "modal"} onClick={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <h3>{title}</h3>
          <button className="icon-btn" onClick={onClose} aria-label="Close">✕</button>
        </div>
        {children}
      </div>
    </div>
  );
}

export function Field({ label, children, hint }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
      {hint && <small>{hint}</small>}
    </label>
  );
}

export function Toasts() {
  const { toasts } = useApp();
  return (
    <div className="toasts">
      {toasts.map((t) => (
        <div key={t.id} className={`toast ${t.type}`}>{t.message}</div>
      ))}
    </div>
  );
}

/*
  ApiDrawer — API Log drawer at the bottom.
  Every backend request triggered by a click appears here:
  method, path, status code, duration, and which backend part ran.
  2xx = success, 4xx = client error (validation/permission), 0 = backend offline.
*/
export function ApiDrawer() {
  const [open, setOpen] = useState(false);
  const [logs, setLogs] = useState(apiLog);
  useEffect(() => subscribeApiLog(setLogs), []);
  const last = logs[0];
  return (
    <>
      <button className="api-fab" onClick={() => setOpen((v) => !v)}>
        API Log {logs.length > 0 && <span className="api-fab-count">{logs.length}</span>}
        {last && <span className={`dot ${last.status >= 200 && last.status < 300 ? "ok" : "bad"}`} />}
      </button>
      {open && (
        <div className="api-drawer">
          <div className="api-drawer-head">
            <strong>API Log — What went to the backend?</strong>
            <button className="icon-btn" onClick={() => setOpen(false)}>✕</button>
          </div>
          {logs.length === 0 && (
            <p className="muted">No requests yet. Click around and requests will appear here.</p>
          )}
          {logs.map((log) => (
            <div key={log.id} className="api-log-row">
              <div className="api-log-top">
                <span className={`method m-${log.method}`}>{log.method}</span>
                <code>{log.path}</code>
                <span className={`status-code ${log.status >= 200 && log.status < 300 ? "ok" : "bad"}`}>
                  {log.status || "OFFLINE"}
                </span>
                <span className="muted">{log.ms}ms</span>
              </div>
              <p>{log.explain}</p>
              {log.error && <p className="error-text">{log.error}</p>}
            </div>
          ))}
        </div>
      )}
    </>
  );
}
