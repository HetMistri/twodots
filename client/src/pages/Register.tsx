import AuthSplit from "../layouts/AuthSplit";
import { Card } from "../components/ui/feedback";
import Icon from "../components/ui/Icon";
import { Link } from "../router";

export default function Register() {
  return (
    <AuthSplit
      sideTitle="Join Twodots"
      sideIntro="Two doors, one platform. Pick how you will use it — both take about three minutes, and the rest can be finished later."
    >
      <Card>
        <h3 style={{ fontSize: 22 }}>Create your account</h3>
        <p className="small mut" style={{ margin: "6px 0 18px" }}>
          Employees build a guided profile (CV optional, ML-reviewed). Employers get a company profile. Both are active immediately — no admin approval, ever.
        </p>
        <div className="grid g2">
          <Link to="/register/employee" className="card hover" style={{ textDecoration: "none", padding: 20 }}>
            <span className="minia" style={{ width: 46, height: 46, borderRadius: 14 }}><Icon name="user" /></span>
            <h4 style={{ margin: "12px 0 6px" }}>I am an Employee</h4>
            <p className="small mut">Guided profile building during signup: basics, skills, CV with ML suggestion, preferences. <b style={{ color: "var(--brand-600)" }}>You can finish any step later.</b></p>
            <p className="small" style={{ marginTop: 10, fontWeight: 700, color: "var(--brand-600)" }}>Start employee registration →</p>
          </Link>
          <Link to="/register/employer" className="card hover" style={{ textDecoration: "none", padding: 20 }}>
            <span className="minia" style={{ width: 46, height: 46, borderRadius: 14, background: "var(--brand-600)", color: "var(--surface-0)" }}><Icon name="brief" /></span>
            <h4 style={{ margin: "12px 0 6px" }}>I am an Employer</h4>
            <p className="small mut">Company basics, hiring profile and contact details in five short steps. <b style={{ color: "var(--brand-600)" }}>Pay only for profiles you purchase.</b></p>
            <p className="small" style={{ marginTop: 10, fontWeight: 700, color: "var(--brand-600)" }}>Start employer registration →</p>
          </Link>
        </div>
        <div className="div" />
        <p className="small" style={{ textAlign: "center" }}>Already registered? <Link to="/login" style={{ fontWeight: 700 }}>Log in</Link></p>
      </Card>
    </AuthSplit>
  );
}
