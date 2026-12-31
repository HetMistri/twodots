import { AlertTriangle } from 'lucide-react'
import { Link } from 'react-router-dom'

export default function Terms() {
  return (
    <main style={{ maxWidth: 820, margin: 'auto', padding: '36px 20px 64px' }}>
      <h1 style={{ fontSize: 34 }}>Terms of Service</h1>
      <div className="alert a-warn" style={{ margin: '16px 0' }} role="note">
        <AlertTriangle className="ic" />
        <p className="small">
          <b>Draft — placeholder skeleton.</b> The headings below outline the topics only. Final legal text (OQ-029) will replace this before launch; nothing here is the agreed wording yet.
        </p>
      </div>
      <p className="small mut" style={{ lineHeight: 1.7 }}>
        These terms govern your use of Twodots, a recruitment and talent-discovery platform: employees publish professional profiles and employers purchase access to candidate contact details and CVs through Razorpay.
      </p>
      <h2 style={{ fontSize: 20, margin: '26px 0 8px' }}>1. Your account</h2>
      <p className="small mut" style={{ lineHeight: 1.7 }}>
        You are responsible for your account credentials and for activity under your account. Employer accounts become usable after email verification with a 6-digit code — no payment or admin approval is needed to start; employee visibility is controlled by the employee, while contact/CV protection is always platform-enforced.
      </p>
      <h2 style={{ fontSize: 20, margin: '26px 0 8px' }}>2. Candidate profiles and CVs</h2>
      <p className="small mut" style={{ lineHeight: 1.7 }}>
        Employees confirm the accuracy of their profiles. ML-extracted CV content is a suggestion only and becomes effective solely on employee confirmation. CVs are never used for training.
      </p>
      <h2 style={{ fontSize: 20, margin: '26px 0 8px' }}>3. Purchases and payments</h2>
      <p className="small mut" style={{ lineHeight: 1.7 }}>
        Profile access is sold per profile in INR via Razorpay. Prices are confirmed at checkout and locked in on your receipt; a successful payment gives you access to that profile. Refund decisions are manual, ticket-linked and audited — no automatic money movement.
      </p>
      <h2 style={{ fontSize: 20, margin: '26px 0 8px' }}>4. Acceptable use</h2>
      <p className="small mut" style={{ lineHeight: 1.7 }}>
        No scraping, resale of candidate data, or attempts to access protected profiles without a purchase. Accounts may be suspended for abuse, with history preserved.
      </p>
      <h2 style={{ fontSize: 20, margin: '26px 0 8px' }}>5. Changes and contact</h2>
      <p className="small mut" style={{ lineHeight: 1.7 }}>
        Material changes will be posted here before they take effect. Contact details and governing terms to be inserted by the owner at launch (OQ-029).
      </p>

      <div className="div" />
      <p className="cap">Questions about this policy: use Support tickets in the app after logging in, or the contact address published here at launch.</p>

      <p className="small mut" style={{ marginTop: 28 }}>
        See also our <Link to="/privacy">Privacy Policy</Link>.
      </p>
    </main>
  )
}
