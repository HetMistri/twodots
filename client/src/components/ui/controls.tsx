import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";
import Icon from "./Icon";
import { Link } from "../../router";

type Variant = "pri" | "sec" | "ghost" | "dng";

export function Button({ variant = "pri", sm, wide, href, className = "", children, ...rest }: {
  variant?: Variant; sm?: boolean; wide?: boolean; href?: string; className?: string; children: ReactNode;
} & ButtonHTMLAttributes<HTMLButtonElement>) {
  const cls = `btn ${variant}${sm ? " sm" : ""}${wide ? " w" : ""} ${className}`.trim();
  if (href) return <Link to={href} className={cls}>{children}</Link>;
  return <button type="button" className={cls} {...rest}>{children}</button>;
}

export function Field({ id, label, required, hint, error, children }: {
  id: string; label: ReactNode; required?: boolean; hint?: string; error?: string; children: ReactNode;
}) {
  return (
    <div className="field">
      <label htmlFor={id}>{label}{required && <span className="req"> *</span>}</label>
      {children}
      {hint && !error && <p className="hint" id={`hint-${id}`}>{hint}</p>}
      {error && (
        <p className="err" id={`err-${id}`} role="alert">
          <Icon name="alert" size="sm" /> <span>{error}</span>
        </p>
      )}
    </div>
  );
}

export function describedBy(id: string, hasError: boolean, hasHint: boolean): string | undefined {
  if (hasError) return `err-${id}`;
  if (hasHint) return `hint-${id}`;
  return undefined;
}

export function Input({ id, invalid, ...rest }: InputHTMLAttributes<HTMLInputElement> & { invalid?: boolean }) {
  return <input id={id} className={`inp${invalid ? " bad" : ""}`} aria-invalid={invalid || undefined} {...rest} />;
}

export function Select({ id, invalid, children, ...rest }: SelectHTMLAttributes<HTMLSelectElement> & { invalid?: boolean }) {
  return (
    <select id={id} className={`inp${invalid ? " bad" : ""}`} aria-invalid={invalid || undefined} {...rest}>{children}</select>
  );
}

export function Textarea({ id, invalid, ...rest }: TextareaHTMLAttributes<HTMLTextAreaElement> & { invalid?: boolean }) {
  return <textarea id={id} className={`inp${invalid ? " bad" : ""}`} aria-invalid={invalid || undefined} {...rest} />;
}

export function Checkbox({ id, children, invalid, describedById, ...rest }: {
  id?: string; children: ReactNode; invalid?: boolean; describedById?: string;
} & Omit<InputHTMLAttributes<HTMLInputElement>, "type" | "id">) {
  return (
    <label className="chk">
      <input id={id} type="checkbox" aria-invalid={invalid || undefined} aria-describedby={describedById} {...rest} />
      <span>{children}</span>
    </label>
  );
}
