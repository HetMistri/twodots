import { Card } from "../components/ui/feedback";
import { Button } from "../components/ui/controls";

export default function NotFound() {
  return (
    <main className="authwrap" style={{ paddingTop: 56 }}>
      <Card className="empty">
        <p style={{ fontFamily: "var(--fh)", fontSize: 52, fontWeight: 700, color: "var(--brand-600)", lineHeight: 1 }}>404</p>
        <h1 style={{ fontSize: 24, marginTop: 10 }}>This page doesn't exist</h1>
        <p className="small mut" style={{ margin: "10px auto 20px", maxWidth: "44ch" }}>The link may be old, or the page may have moved. Nothing was changed by visiting it.</p>
        <div className="row" style={{ justifyContent: "center" }}>
          <Button variant="pri" href="/">Go to home</Button>
          <Button variant="sec" href="/login">Log in</Button>
        </div>
      </Card>
    </main>
  );
}
