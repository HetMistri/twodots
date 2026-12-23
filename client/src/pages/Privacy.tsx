import { Alert } from "../components/ui/feedback";

export default function Privacy() {
  return (
    <main className="legal">
      <h1 style={{ fontSize: 34 }}>Privacy Policy</h1>
      <div style={{ margin: "16px 0 4px" }}>
        <Alert variant="warn" icon="alert"><b>Draft.</b> Final wording will be published here before public launch.</Alert>
      </div>
      <p className="small mut">This policy explains what Twodots collects, why, and who can see it. Candidate contact details and CVs are the most sensitive data on the platform and are protected accordingly.</p>
      <h2>1. What we collect</h2>
      <p className="small mut">Account details, professional profile fields, CV files you upload, order/payment records (Razorpay references — never full card data), support tickets, and audit logs of access and downloads.</p>
      <h2>2. How CVs are processed</h2>
      <p className="small mut">Your CV is scanned to extract fields and suggest a category. Suggestions are drafts until you confirm them. CVs are not used to train models and are not sent to unapproved services.</p>
      <h2>3. Who can see your data</h2>
      <p className="small mut">Employers see only a privacy-safe preview (no contact, no CV) until they purchase your profile. After purchase they can view contact details and download the current CV; every download is logged with its exact version.</p>
      <h2>4. Retention and your rights</h2>
      <p className="small mut">Financial, purchase and audit records are retained per the retention policy. Contact support via tickets to request access, correction, export or deletion — handled manually.</p>
      <h2>5. Security</h2>
      <p className="small mut">Passwords are hashed, protected files are served only to the employer who purchased the profile, and payment details are handled by Razorpay. Breach notification duties apply per applicable law.</p>
      <div className="div" />
      <p className="cap">Questions about this policy: use Support tickets in the app after logging in, or the contact address published here at launch.</p>
    </main>
  );
}
