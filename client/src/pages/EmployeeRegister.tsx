import { Badge, Alert } from "../components/ui/feedback";
import Icon from "../components/ui/Icon";
import RegisterWizard from "../components/registration/RegisterWizard";

const STEPS = [
  { label: "Account" },
  { label: "Professional basics" },
  { label: "Skills & experience" },
  { label: "Your CV" },
  { label: "Preferences" },
  { label: "Done" },
];

const IDMAP: Record<string, string> = {
  full_name: "e-name", email: "e-email", password: "e-pass", password2: "e-pass2", accept_terms: "e-terms",
  non_field_errors: "e-name",
};

const LATER = [
  { title: "Professional basics", text: "Headline, location and a short summary will be available after Phase 1. Nothing here is collected during signup.", icon: "file" as const },
  { title: "Skills & experience", text: "Skills, experience and education will be available after Phase 1. Nothing here is collected during signup.", icon: "tag" as const },
  { title: "Your CV", text: "CV upload with ML-assisted extraction arrives in a later phase. No file is accepted during Phase 1 signup.", icon: "up" as const },
  { title: "Preferences", text: "Visibility and job-seeking preferences will be available after Phase 1.", icon: "set" as const },
];

export default function EmployeeRegister() {
  return (
    <RegisterWizard
      steps={STEPS}
      idmap={IDMAP}
      later={LATER}
      sideTitle="Build your profile as you sign up"
      sideFoot="Free for employees · Nothing goes live until you confirm it · Contact & CV stay purchase-locked"
      title="Employee registration"
      footNote="We process your CV only for extraction & categorisation. Suggestions are never applied or priced until you confirm them."
      totalLabel={5}
      endpoint="/auth/register/employee"
      accountHeading="Create your employee account"
      emailLabel="Email address"
      emailPlaceholder="you@example.com"
      fullNameLabel="Full name"
      hasCompany={false}
      skipRange={[1, 4]}
      doneContent={
        <>
          <h3 style={{ marginBottom: 4 }}>You're in.</h3>
          <div className="stack small" style={{ gap: 10, marginBottom: 18, marginTop: 12 }}>
            <div className="spread"><span><Icon name="check" size="sm" style={{ verticalAlign: -3, color: "var(--success-d)" }} /> Account created</span><Badge variant="ok" dot>Active</Badge></div>
            <div className="spread"><span>Professional basics (step 2)</span><Badge variant="warn">Skipped — do later</Badge></div>
            <div className="spread"><span>Skills &amp; experience (step 3)</span><Badge variant="warn">Skipped — do later</Badge></div>
            <div className="spread"><span>Your CV (step 4)</span><Badge variant="warn">Skipped — do later</Badge></div>
            <div className="spread"><span>Preferences (step 5)</span><Badge variant="warn">Skipped — do later</Badge></div>
          </div>
        </>
      }
      doneAlert={<Alert variant="info" icon="eye" style={{ marginBottom: 18 }}><b>Complete your profile later</b> — employers can only find you after you confirm your details. CV upload and review arrive in a later phase.</Alert>}
    />
  );
}