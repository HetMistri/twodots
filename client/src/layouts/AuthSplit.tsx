import type { ReactNode } from "react";
import Logo from "../components/ui/Logo";
import Icon, { type IconName } from "../components/ui/Icon";
import { Link } from "../router";

export type RegStep = { label: string };

export default function AuthSplit({
  sideTitle, sideIntro, features, steps, currentStep, sideFoot, backTo = "/", backLabel = "← Back to home",
  topRight, children,
}: {
  sideTitle: string;
  sideIntro?: string;
  features?: { icon: IconName; text: ReactNode }[];
  steps?: RegStep[];
  currentStep?: number;
  sideFoot?: string;
  backTo?: string;
  backLabel?: string;
  topRight?: ReactNode;
  children: ReactNode;
}) {
  return (
    <div className="authsplit">
      <aside className="authside">
        <Logo to="/" />
        <h1>{sideTitle}</h1>
        {sideIntro && (
          <p style={{ color: "var(--mist)", fontSize: 14, maxWidth: steps ? "36ch" : "34ch", lineHeight: 1.6 }}>{sideIntro}</p>
        )}
        {features?.map((f, i) => (
          <div className="feat" key={i}><Icon name={f.icon} /><span>{f.text}</span></div>
        ))}
        {steps && (
          <ol className="reglist">
            {steps.map((s, i) => (
              <li key={i} className={currentStep === i ? "now" : currentStep !== undefined && i < currentStep ? "done" : ""}>
                <span className="n" aria-hidden="true">{i + 1}</span>
                <div><b>{s.label}</b></div>
              </li>
            ))}
          </ol>
        )}
        <p className="cap" style={{ marginTop: "auto", color: "var(--frost)" }}>
          {sideFoot ?? "Private previews · Profiles unlock after purchase"}
        </p>
      </aside>
      <main className="authmain">
        <Logo to="/" className="authmoblogo" style={{ color: "var(--ink-900)", marginBottom: 22 }} />
        <div className="authbackrow spread">
          <Link to={backTo} className="small" style={{ fontWeight: 700, textDecoration: "none" }}>{backLabel}</Link>
          {topRight}
        </div>
        {children}
      </main>
    </div>
  );
}
