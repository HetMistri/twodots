import { useEffect, useRef, type ReactNode } from "react";
import Icon, { type IconName } from "./Icon";
import { Link } from "../../router";

export function Card({ children, hover, className = "", style }: { children: ReactNode; hover?: boolean; className?: string; style?: React.CSSProperties }) {
  return <div className={`card${hover ? " hover" : ""} ${className}`.trim()} style={style}>{children}</div>;
}

export function Alert({ variant = "info", icon, title, children, style }: {
  variant?: "info" | "warn" | "ok" | "err"; icon?: IconName; title?: string; children: ReactNode; style?: React.CSSProperties;
}) {
  const icons: Record<string, IconName> = { info: "lock", warn: "alert", ok: "check", err: "alert" };
  const cls = { info: "a-info", warn: "a-warn", ok: "a-ok", err: "a-err" }[variant];
  return (
    <div className={`alert ${cls}`} style={style} role={variant === "err" ? "alert" : "status"}>
      <Icon name={icon ?? icons[variant]} />
      <p className="small">{title && <><b>{title}</b> </>}{children}</p>
    </div>
  );
}

export type SummaryItem = { id?: string; label: string; fieldId?: string };

export function ErrorSummary({ items, title = "There is a problem" }: { items: SummaryItem[]; title?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const prevSig = useRef<string | null>(null);
  useEffect(() => {
    if (!items.length) {
      prevSig.current = null;
      return;
    }
    const sig = JSON.stringify(items.map((it) => ({ label: it.label, fieldId: it.fieldId })));
    if (sig !== prevSig.current && ref.current && !ref.current.contains(document.activeElement)) {
      ref.current.focus();
    }
    prevSig.current = sig;
  }, [items]);
  if (!items.length) return null;
  return (
    <div className="errsum" role="alert" tabIndex={-1} ref={ref}>
      <h4><Icon name="alert" size="sm" /> {title}</h4>
      <div className="small">
        {items.map((it, i) =>
          it.fieldId ? (
            <div key={i}><a href={`#${it.fieldId}`} onClick={(e) => { e.preventDefault(); document.getElementById(it.fieldId!)?.focus(); }}>{it.label}</a></div>
          ) : (
            <div key={i}>{it.label}</div>
          )
        )}
      </div>
    </div>
  );
}

export function Badge({ variant = "neu", dot, children }: { variant?: "ok" | "warn" | "err" | "info" | "neu" | "brand"; dot?: boolean; children: ReactNode }) {
  const cls = { ok: "b-ok", warn: "b-warn", err: "b-err", info: "b-info", neu: "b-neu", brand: "b-brand" }[variant];
  return <span className={`badge ${cls}`}>{dot && <span className="cdot" aria-hidden="true" />}{children}</span>;
}

export function Chip({ children, neu }: { children: ReactNode; neu?: boolean }) {
  return <span className={`chip${neu ? " neu" : ""}`}>{children}</span>;
}

export function EmptyState({ icon = "search", title, children, action, danger }: {
  icon?: IconName; title: ReactNode; children?: ReactNode; action?: ReactNode; danger?: boolean;
}) {
  return (
    <div className="empty">
      <div className="eic" style={danger ? { background: "var(--danger-bg)", color: "var(--danger-d)" } : undefined}>
        <Icon name={icon} size="lg" />
      </div>
      <h4>{title}</h4>
      {children && <div className="small mut" style={{ margin: "6px 0 12px" }}>{children}</div>}
      {action}
    </div>
  );
}

export function Lockbox({ icon = "lock", title, children }: { icon?: IconName; title?: ReactNode; children?: ReactNode }) {
  return (
    <div className="lockbox">
      <Icon name={icon} size="lg" />
      {title && <p className="small" style={{ marginTop: 8 }}><b style={{ color: "var(--ink-900)" }}>{title}</b></p>}
      {children && <p className="small" style={{ marginTop: 4 }}>{children}</p>}
    </div>
  );
}

export function Skeleton({ lines = 3, blockHeight }: { lines?: number; blockHeight?: number }) {
  return (
    <div className="stack" style={{ gap: 10 }} aria-label="Loading">
      <div className="skel" style={{ height: 18, width: "55%" }} />
      {Array.from({ length: lines }).map((_, i) => (
        <div key={i} className="skel" style={{ height: 14, width: i % 2 ? "70%" : "85%" }} />
      ))}
      {blockHeight !== undefined && <div className="skel" style={{ height: blockHeight }} />}
    </div>
  );
}

export function Toast({
  message,
  onClose,
  variant = "info",
  title,
}: {
  message: string | null;
  onClose?: () => void;
  variant?: "info" | "warn" | "ok" | "err";
  title?: ReactNode;
}) {
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  // Error toasts persist until explicitly dismissed; success/info auto-dismiss.
  const persist = variant === "err";

  useEffect(() => {
    if (!message || persist) return;
    timerRef.current = setTimeout(() => {
      onClose?.();
    }, 4600);
    return () => {
      if (timerRef.current !== null) {
        clearTimeout(timerRef.current);
        timerRef.current = null;
      }
    };
  }, [message, persist, onClose]);

  if (!message) return null;

  // Clear the auto-dismiss timer on user interaction (hover/focus).
  const clearTimer = () => {
    if (timerRef.current !== null) {
      clearTimeout(timerRef.current);
      timerRef.current = null;
    }
  };

  return (
    <div className="toast" role="status" aria-live="polite" onMouseEnter={clearTimer} onFocus={clearTimer}>
      {title && <p className="small" style={{ margin: 0 }}>{title}</p>}
      <Icon name="check" style={{ color: "var(--frost)" }} />
      <span>{message}</span>
      {onClose && (
        <button className="iconbtn" style={{ background: "transparent", borderColor: "rgba(255,255,255,.3)", color: "var(--surface-0)", width: 36, height: 36 }} onClick={onClose} aria-label="Dismiss notification">
          <Icon name="x" size="sm" />
        </button>
      )}
    </div>
  );
}

// Re-export Link for convenience in pages that build button-like anchors via Button href.
export { Link };
