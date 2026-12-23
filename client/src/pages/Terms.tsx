import { Alert } from "../components/ui/feedback";

export default function Terms() {
  return (
    <main className="legal">
      <h1 style={{ fontSize: 34 }}>Terms of Service</h1>
      <div style={{ margin: "16px 0 4px" }}>
        <Alert variant="warn" icon="alert"><b>Draft.</b> Final wording will be published here before public launch.</Alert>
      </div>
      <p className="small mut">These terms govern your use of Twodots, a recruitment and talent-discovery platform: employees publish professional profiles and employers purchase access to candidate contact details and CVs through Razorpay.</p>
      <h2>1. Your account</h2>
      <p className="small mut">You are responsible for your account credentials and for activity under your account. Employer accounts are usable immediately after registration; employee visibility is controlled by the employee, while contact/CV protection is always platform-enforced.</p>
      <h2>2. Candidate profiles and CVs</h2>
      <p className="small mut">Employees confirm the accuracy of their profiles. ML-extracted CV content is a suggestion only and becomes effective solely on employee confirmation. CVs are never used for training.</p>
      <h2>3. Purchases and payments</h2>
      <p className="small mut">Profile access is sold per profile in INR via Razorpay. Prices are confirmed at checkout and locked in on your receipt; a successful payment gives you access to that profile. Refund decisions are manual, ticket-linked and audited — no automatic money movement.</p>
      <h2>4. Acceptable use</h2>
      <p className="small mut">No scraping, resale of candidate data, or attempts to access protected profiles without a purchase. Accounts may be suspended for abuse, with history preserved.</p>
      <h2>5. Changes and contact</h2>
      <p className="small mut">Material changes will be notified in-app before they take effect. Contact details and governing terms to be inserted by the owner at launch.</p>
      <div className="div" />
      <p className="cap">Questions about this policy: use Support tickets in the app after logging in, or the contact address published here at launch.</p>
    </main>
  );
}
