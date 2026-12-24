import { Badge, Alert } from "../components/ui/feedback";
import Icon from "../components/ui/Icon";
import RegisterWizard from "../components/registration/RegisterWizard";

const STEPS = [
  { label: "Account" },
  { label: "Company basics" },
  { label: "Hiring profile" },
  { label: "Contact & about" },
  { label: "Done" },
];

const IDMAP: Record<string, string> = {
  full_name: "r-cname", email: "r-email", password: "r-pass", password2: "r-pass2",
  accept_terms: "r-terms", company_name: "r-company", non_field_errors: "r-email",
};

const LATER = [
  { title: "Company basics", text: "Industry, company size and website will be available after Phase 1. Your company name (collected in Step 1) is already saved with your account.", icon: "brief" as const },
  { title: "What are you hiring for?", text: "Hiring categories, locations and timeline will be available after Phase 1.", icon: "users" as const },
  { title: "Contact & about", text: "Headquarters city, work phone, receipts email and company summary will be available after Phase 1.", icon: "card" as const },
];

export default function EmployerRegister() {
  return (
    <RegisterWizard
      steps={STEPS}
      idmap={IDMAP}
      later={LATER}
      sideTitle="Set up hiring in five steps"
      sideFoot="Set up in minutes · Pay only for profiles you unlock"
      title="Employer registration"
      footNote="Candidate contact & CVs are never shown in previews — they unlock only after a verified purchase."
      totalLabel={5}
      endpoint="/auth/register/employer"
      accountHeading="Create your employer account"
      emailLabel="Work email"
      emailPlaceholder="you@company.com"
      fullNameLabel="Your full name"
      hasCompany={true}
      skipRange={[1, 3]}
      doneContent={
        <>
          <h3 style={{ marginBottom: 4 }}>You're in — account active.</h3>
          <div className="stack small" style={{ gap: 10, marginBottom: 18, marginTop: 12 }}>
            <div className="spread"><span><Icon name="check" size="sm" style={{ verticalAlign: -3, color: "var(--success-d)" }} /> Account created — ready to use</span><Badge variant="ok" dot>Active</Badge></div>
            <div className="spread"><span>Company basics (step 2)</span><Badge variant="warn">Skipped — do later</Badge></div>
            <div className="spread"><span>Hiring profile (step 3)</span><Badge variant="warn">Skipped — do later</Badge></div>
            <div className="spread"><span>Contact &amp; about (step 4)</span><Badge variant="warn">Skipped — do later</Badge></div>
          </div>
        </>
      }
      doneAlert={<Alert variant="info" icon="lock" style={{ marginBottom: 18 }}><b>Previews never show contact details or CVs.</b> Those become available only after purchase.</Alert>}
    />
  );
}