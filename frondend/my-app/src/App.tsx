import { useEffect, useState, type FormEvent } from "react"
import { ArrowRight, AudioLines, Eye, EyeOff, LockKeyhole, Mic2 } from "lucide-react"
import { Button } from "./components/ui/button"
import { Dashboard } from "./Dashboard"
import { JobApplicationPage } from "./JobApplicationPage"
import "./App.css"

const waveform = [9, 15, 23, 12, 30, 18, 38, 22, 14, 28, 42, 20, 33, 17, 26, 39, 19, 31, 12, 24, 36, 16, 28, 10]
const API_BASE_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "")

function App() {
  const applicationJobId = new URLSearchParams(window.location.search).get("apply")
  const [showPassword, setShowPassword] = useState(false)
  const [creatingAccount, setCreatingAccount] = useState(false)
  const [notice, setNotice] = useState("")
  const [authStatus, setAuthStatus] = useState<"checking" | "signed-out" | "success">("checking")
  const [profileName, setProfileName] = useState("")

  useEffect(() => {
    let cancelled = false
    const search = new URLSearchParams(window.location.search)

    if (search.has("auth_error")) {
      setNotice("Google sign-in failed. Please try again.")
      window.history.replaceState(null, "", window.location.pathname)
    }

    async function checkSession() {
      try {
        const response = await fetch(`${API_BASE_URL}/auth/profile`, {
          credentials: "include",
        })

        if (cancelled) return
        if (response.ok) {
          const result: { user?: { name?: string } } = await response.json()
          if (cancelled) return
          setProfileName(result.user?.name?.trim() || "Your workspace")
        }
        setAuthStatus(response.ok ? "success" : "signed-out")
        if (!response.ok && response.status !== 401) {
          setNotice("Could not verify your sign-in. Please try again.")
        }
      } catch {
        if (cancelled) return
        setAuthStatus("signed-out")
        setNotice("Could not reach the sign-in service. Check that the backend is running.")
      }
    }

    void checkSession()
    return () => {
      cancelled = true
    }
  }, [])

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setNotice("Email and password sign-in is not available yet. Continue with Google.")
  }

  async function handleSignOut() {
    try {
      await fetch(`${API_BASE_URL}/auth/logout`, {
        method: "POST",
        credentials: "include",
      })
    } finally {
      setAuthStatus("signed-out")
      setProfileName("")
    }
  }

  if (applicationJobId) {
    return <JobApplicationPage jobId={applicationJobId} />
  }

  if (authStatus === "checking") {
    return <main className="auth-checking" role="status">Checking sign-in…</main>
  }

  if (authStatus === "success") {
    return <Dashboard profileName={profileName} onSignOut={handleSignOut} />
  }

  return (
    <main className="auth-layout">
      <section className="story-panel" aria-labelledby="story-title">
        <div className="story-inner">
          <a className="brand" href="#home" aria-label="Meetora hiring home">
            <span className="brand-mark"><AudioLines size={19} strokeWidth={2.2} /></span>
            <span>Meetora</span>
          </a>

          <div className="story-copy">
            <p className="eyebrow">HIRING WORKSPACE FOR GROWING TEAMS</p>
            <h1 id="story-title">Find the right people, faster.</h1>
            <p className="story-description">
              Meetora brings job posts, applications, candidate details, and hiring follow-up into one focused workspace.
            </p>
          </div>

          <section className="session-preview" aria-label="Meetora hiring overview">
            <div className="preview-header">
              <div className="preview-label">
                <span className="live-dot" />
                <span>HIRING PIPELINE</span>
              </div>
              <span className="preview-time">3 open roles</span>
            </div>

            <div className="session-title-row">
              <div>
                <p className="session-kicker">ENGINEERING · REMOTE</p>
                <h2>Frontend Engineer</h2>
              </div>
              <div className="participant-stack" aria-label="Candidate avatars">
                <span>12</span><span>8</span>
              </div>
            </div>

            <div className="waveform" aria-hidden="true">
              {waveform.map((height, barIndex) => (
                <span key={barIndex} style={{ height: `${height}px` }} />
              ))}
            </div>

            <div className="transcript-preview">
              <div className="transcript-line">
                <span className="speaker-avatar">AM</span>
                <p><strong>Ava Morgan</strong><span>Frontend Engineer · 5 years experience</span></p>
                <time>New</time>
              </div>
              <div className="transcript-line">
                <span className="speaker-avatar speaker-avatar-light">JL</span>
                <p><strong>Jordan Lee</strong><span>React Developer · Portfolio attached</span></p>
                <time>Viewed</time>
              </div>
            </div>

            <div className="preview-footer">
              <span><Mic2 size={15} /> 12 applications</span>
              <span className="footer-separator" />
              <span>Application link live</span>
            </div>
          </section>

          <div className="story-footer">
            <span>HIRING IN PRIVATE</span>
            <span className="footer-rule" />
            <span>BUILT FOR BETTER TEAMS</span>
          </div>
        </div>
      </section>

      <section className="auth-panel" aria-labelledby="auth-title">
        <div className="auth-topline">
          <span>Already have a workspace?</span>
          <button
            className="text-action"
            type="button"
            onClick={() => {
              setCreatingAccount((current) => !current)
              setNotice("")
            }}
          >
            {creatingAccount ? "Sign in" : "Create account"}
          </button>
        </div>

        <div className="auth-content">
          <div className="mobile-brand" aria-hidden="true">
            <span className="brand-mark"><AudioLines size={18} strokeWidth={2.2} /></span>
            <span>Meetora</span>
          </div>

          <div className="auth-heading">
            <p className="eyebrow auth-eyebrow">YOUR HR WORKSPACE</p>
            <h2 id="auth-title">{creatingAccount ? "Create your hiring workspace" : "Welcome back"}</h2>
            <p>{creatingAccount ? "Start creating roles and receiving applications." : "Sign in to manage jobs and candidates."}</p>
          </div>

          <form className="auth-form" onSubmit={handleSubmit}>
            <label htmlFor="email">Work email</label>
            <input
              autoComplete="email"
              id="email"
              name="email"
              placeholder="you@company.com"
              required
              type="email"
            />

            <div className="password-label-row">
              <label htmlFor="password">Password</label>
              {!creatingAccount && (
                <button
                  className="text-action forgot-action"
                  type="button"
                  onClick={() => setNotice("Password reset can be enabled when authentication is connected.")}
                >
                  Forgot password?
                </button>
              )}
            </div>
            <div className="password-field">
              <input
                autoComplete={creatingAccount ? "new-password" : "current-password"}
                id="password"
                minLength={8}
                name="password"
                placeholder="Enter your password"
                required
                type={showPassword ? "text" : "password"}
              />
              <button
                aria-label={showPassword ? "Hide password" : "Show password"}
                className="password-toggle"
                onClick={() => setShowPassword((current) => !current)}
                title={showPassword ? "Hide password" : "Show password"}
                type="button"
              >
                {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
              </button>
            </div>

            <Button className="submit-button" size="lg" type="submit">
              {creatingAccount ? "Create account" : "Sign in"}
              <ArrowRight aria-hidden="true" size={17} />
            </Button>
          </form>

          <div className="divider"><span>OR CONTINUE WITH</span></div>

          <Button
            className="google-button"
            onClick={() => window.location.assign(`${API_BASE_URL}/auth/login`)}
            size="lg"
            type="button"
            variant="outline"
          >
            <span aria-hidden="true" className="google-mark">G</span>
            Continue with Google
          </Button>

          <p aria-live="polite" className={`auth-notice${notice ? " is-visible" : ""}`}>
            {notice || ""}
          </p>

          <p className="security-note">
            <LockKeyhole aria-hidden="true" size={14} />
            Your workspace stays private and secure.
          </p>
        </div>

        <footer className="auth-footer">
          <span>© 2026 Meetora</span>
          <a href="mailto:support@meetora.app">Need help?</a>
        </footer>
      </section>
    </main>
  )
}

export default App
