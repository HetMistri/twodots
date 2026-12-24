import Icon from "../components/ui/Icon";
import { Chip } from "../components/ui/feedback";
import { Button } from "../components/ui/controls";

export default function Home() {
  return (
    <main className="fulllanding">
      <div className="lhero" id="find-candidates">
        <span className="badge" style={{ background: "rgba(255,255,255,.15)", color: "var(--surface-0)", border: "1px solid rgba(255,255,255,.35)" }}>
          <Icon name="shield" size="sm" /> Verified purchases · Private CVs · Razorpay
        </span>
        <h1 style={{ marginTop: 16 }}>Hire proven talent. Pay only for the profile you unlock.</h1>
        <p>Employers browse privacy-safe previews, add profiles to a cart and pay securely with Razorpay. Employees upload a CV, review the ML-suggested category, and confirm it — nothing is published without their consent.</p>
        <form className="lsearch" onSubmit={(e) => e.preventDefault()} aria-label="Search candidates preview">
          <input className="inp" placeholder="Skill, category or keyword — e.g. WordPress" aria-label="Keyword" disabled />
          <select className="inp" aria-label="Category" style={{ flex: 0.7 }} disabled>
            <option>All categories</option>
          </select>
          <button className="btn pri" type="submit" disabled>Search candidates</button>
        </form>
        <p style={{ marginTop: 8 }}>
          <span className="proto-tag">Coming soon</span>
        </p>
        <p className="small" style={{ color: "var(--frost)", marginTop: 12 }}>
          Candidate search opens in a later phase. No account needed to browse previews once it launches — contact details &amp; CVs unlock only after payment.
        </p>
      </div>

      <div className="grid g3" style={{ marginTop: 16 }} id="how-it-works">
        <div className="card hover">
          <h3>For employers</h3>
          <p className="small mut" style={{ marginTop: 6 }}>Browse privacy-safe previews, add profiles to a cart, and pay securely with Razorpay. Contact details and CVs unlock only after a verified purchase.</p>
          <div className="row" style={{ marginTop: 12 }}>
            <Button variant="sec" sm href="/register/employer">Create an employer account</Button>
          </div>
        </div>
        <div className="card hover">
          <h3>For employees</h3>
          <p className="small mut" style={{ marginTop: 6 }}>Build a guided profile, upload your CV, and confirm the ML-suggested category yourself. Nothing goes live until you confirm it.</p>
          <div className="row" style={{ marginTop: 12 }}>
            <Chip>ML-assisted, you confirm</Chip>
            <Chip neu>Free to join</Chip>
          </div>
        </div>
        <div className="card hover">
          <h3>Trusted by design</h3>
          <p className="small mut" style={{ marginTop: 6 }}>Previews never show contact details or CVs. Every download is logged, and prices are confirmed at checkout — never guessed in the browser.</p>
          <div className="row" style={{ marginTop: 12 }}>
            <Chip><Icon name="lock" size="sm" /> Secure by design</Chip>
          </div>
        </div>
      </div>
    </main>
  );
}
