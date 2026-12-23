import type { ReactNode } from "react";
import AuthSplit, { type RegStep } from "./AuthSplit";
import { Card } from "../components/ui/feedback";
import { Button } from "../components/ui/controls";
import { Link } from "../router";

export default function WizardShell({
  sideTitle, sideIntro, sideFoot, steps, step, totalLabel, title, children, footNote,
  onBack, onSkip, onNext, nextLabel = "Continue", nextDisabled, hideFooter, formId,
}: {
  sideTitle: string;
  sideIntro?: string;
  sideFoot?: string;
  steps: RegStep[];
  step: number;
  totalLabel: number;
  title: string;
  children: ReactNode;
  footNote?: string;
  onBack?: (() => void) | null;
  onSkip?: (() => void) | null;
  onNext?: () => void;
  nextLabel?: string;
  nextDisabled?: boolean;
  hideFooter?: boolean;
  formId?: string;
}) {
  const labelStep = Math.min(step + 1, totalLabel);
  const progress = Math.round(((step + 1) / steps.length) * 100);
  return (
    <AuthSplit
      sideTitle={sideTitle}
      sideIntro={sideIntro}
      steps={steps}
      currentStep={step}
      sideFoot={sideFoot}
      topRight={<span className="small mut">Already have an account? <Link to="/login" style={{ fontWeight: 700 }}>Log in</Link></span>}
    >
      <Card>
        <div className="spread">
          <div>
            <h2 id="wizTitle" style={{ fontSize: 24 }}>{title}</h2>
            <p className="cap">Step {labelStep} of {totalLabel}</p>
          </div>
        </div>
        <div className="prog" style={{ margin: "14px 0 20px" }} role="progressbar" aria-label="Registration progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={progress}>
          <i style={{ width: `${progress}%` }} />
        </div>
        {children}
        {!hideFooter && (
          <div className="wizfoot">
            {onBack ? <Button variant="ghost" onClick={onBack}>← Back</Button> : <span />}
            <span className="right">
              {onSkip && <Button variant="ghost" onClick={onSkip}>Do this later</Button>}
              {onNext && (
                <Button variant="pri" onClick={onNext} disabled={nextDisabled} form={formId} type={formId ? "submit" : "button"}>
                  {nextLabel}
                </Button>
              )}
            </span>
          </div>
        )}
      </Card>
      {footNote && (
        <p className="cap" style={{ marginTop: 14, textAlign: "center", maxWidth: "56ch" }}>{footNote}</p>
      )}
    </AuthSplit>
  );
}
