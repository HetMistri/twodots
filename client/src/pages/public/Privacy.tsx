import { AlertTriangle } from 'lucide-react'
import { Link } from 'react-router-dom'

export default function Privacy() {
  return (
    <main style={{ maxWidth: 820, margin: 'auto', padding: '36px 20px 64px' }}>
      <h1 style={{ fontSize: 34 }}>Privacy Policy</h1>
      <div className="alert a-warn" style={{ margin: '16px 0' }} role="note">
        <AlertTriangle className="ic" />
        <p className="small">
          <b>Draft — placeholder skeleton.</b> The headings below outline the topics only. Final legal text (OQ-029) will replace this before launch; nothing here is the agreed wording yet.
        </p>
      </div>
      <p className="small mut" style={{ lineHeight: 1.7 }}>
        This policy explains what Twodots collects, why, and who can see it. Candidate contact details and CVs are the most sensitive data on the platform and are protected accordingly.
      </p>
      <h2 style={{ fontSize: 20, margin: '26px 0 8px' }}>1. What we collect</h2>
      <p className="small mut" style={{ lineHeight: 1.7 }}>
        Account details, professional profile fields, CV files you upload, order/payment records (Razorpay references — never full card data), support tickets, and audit logs of access and downloads.
      </p>
      <h2 style={{ fontSize: 20, margin: '26px 0 8px' }}>2. How CVs are processed</h2>
      <p className="small mut" style={{ lineHeight: 1.7 }}>
        Your CV is scanned to extract fields and suggest a category. Suggestions are drafts until you confirm them. CVs are not used to train models and are not sent to unapproved services.
      </p>
      <h2 style={{ fontSize: 20, margin: '26px 0 8px' }}>3. Who can see your data</h2>
      <p className="small mut" style={{ lineHeight: 1.7 }}>
        Employers see only a privacy-safe preview (no contact, no CV) until they purchase your profile. After purchase they can view contact details and download the latest ready generated profile CV. Your uploaded source CV stays private, and every employer download is logged with its exact generated version.
      </p>
      <h2 style={{ fontSize: 20, margin: '26px 0 8px' }}>4. Retention and your rights</h2>
      <p className="small mut" style={{ lineHeight: 1.7 }}>
        Financial, purchase and audit records are retained per the retention policy (OQ-013). You can request a CSV export of your data in Settings, or request deletion there: we verify your identity with a one-time code, then a 31-day grace period applies during which you can cancel.
      </p>
      <h2 style={{ fontSize: 20, margin: '26px 0 8px' }}>5. Security</h2>
      <p className="small mut" style={{ lineHeight: 1.7 }}>
        Passwords are hashed, protected files are served only to the employer who purchased the profile, and payment details are handled by Razorpay. Breach handling will follow the final approved policy text (OQ-029).
      </p>

      <div className="div" />
      <p className="cap">Questions about this policy: use Support tickets in the app after logging in, or the contact address published here at launch.</p>

      <p className="small mut" style={{ marginTop: 28 }}>
        See also our <Link to="/terms">Terms of Service</Link>.
      </p>
    </main>
  )
}
