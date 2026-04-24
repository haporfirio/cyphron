import { Link } from "react-router";

const GITHUB_URL = "https://github.com/haporfirio/cyphron";

export function PortfolioNoticePage() {
  return (
    <div
      style={{
        minHeight: "100vh",
        background: "var(--cy-bg, #080C14)",
        color: "var(--cy-ink-100, #F8FAFC)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "24px",
        fontFamily: "var(--cy-fs-sans, system-ui, sans-serif)",
      }}
    >
      <div style={{ maxWidth: 560, textAlign: "center" }}>
        <h1
          style={{
            fontSize: 28,
            fontWeight: 600,
            marginBottom: 16,
            letterSpacing: "-0.01em",
          }}
        >
          Cyphron is now an open-source portfolio artifact
        </h1>
        <p
          style={{
            fontSize: 15,
            lineHeight: 1.6,
            color: "var(--cy-ink-80, #94A3B8)",
            marginBottom: 28,
          }}
        >
          The application (admin panel and client dashboard) is no longer
          deployed. The full source code, architecture and SDLC artifacts are
          public on GitHub.
        </p>
        <div style={{ display: "flex", gap: 12, justifyContent: "center", flexWrap: "wrap" }}>
          <a
            href={GITHUB_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="cy-btn cy-btn--primary"
            style={{ padding: "12px 20px", fontSize: 14 }}
          >
            View on GitHub
          </a>
          <Link
            to="/"
            className="cy-btn cy-btn--secondary"
            style={{ padding: "12px 20px", fontSize: 14 }}
          >
            Back to landing
          </Link>
        </div>
      </div>
    </div>
  );
}
