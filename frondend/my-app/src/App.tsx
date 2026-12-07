import { useEffect, useState, type FormEvent } from "react"
import { ArrowRight, AudioLines, Eye, EyeOff, LockKeyhole, Mic2 } from "lucide-react"
import { Button } from "./components/ui/button"
import { Dashboard } from "./Dashboard"
import "./App.css"

const waveform = [9, 15, 23, 12, 30, 18, 38, 22, 14, 28, 42, 20, 33, 17, 26, 39, 19, 31, 12, 24, 36, 16, 28, 10]
const API_BASE_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "")

function App() {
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
          <a className="brand" href="#home" aria-label="AI-G-meet home">
            <span className="brand-mark"><AudioLines size={19} strokeWidth={2.2} /></span>
            <span>AI-G-meet</span>
          </a>

          <div className="story-copy">
            <p className="eyebrow">AI-POWERED, RESUME-LED INTERVIEW PREP</p>
            <h1 id="story-title">Practice that knows your experience.</h1>
            <p className="story-description">
              AI-G-meet analyzes your resume to create tailored interview questions, transcribes your answers, and gives you focused feedback.
            </p>
          </div>

          <section className="session-preview" aria-label="Sample AI-G-meet interview">
            <div className="preview-header">
              <div className="preview-label">
                <span className="live-dot" />
                <span>MOCK INTERVIEW</span>
              </div>
              <span className="preview-time">09:41</span>
            </div>

            <div className="session-title-row">
              <div>
                <p className="session-kicker">RESUME-BASED · FRONTEND ENGINEER</p>
                <h2>Tailored mock interview</h2>
              </div>
              <div className="participant-stack" aria-label="AI interviewer and you">
                <span>AI</span><span>YO</span>
              </div>
            </div>

            <div className="waveform" aria-hidden="true">
              {waveform.map((height, barIndex) => (
                <span key={barIndex} style={{ height: `${height}px` }} />
              ))}
            </div>

            <div className="transcript-preview">
              <div className="transcript-line">
                <span className="speaker-avatar">AI</span>
                <p><strong>AI interviewer</strong><span>Your resume mentions a checkout redesign. How did you measure its impact?</span></p>
                <time>09:38</time>
              </div>
              <div className="transcript-line">
                <span className="speaker-avatar speaker-avatar-light">YO</span>
                <p><strong>You</strong><span>I compared completion rates before and after launch and shared the results.</span></p>
                <time>09:40</time>
              </div>
            </div>

            <div className="preview-footer">
              <span><Mic2 size={15} /> Answer recorded</span>
              <span className="footer-separator" />
              <span>Feedback ready</span>
            </div>
          </section>

          <div className="story-footer">
            <span>PRACTICE IN PRIVATE</span>
            <span className="footer-rule" />
            <span>BUILT FOR BETTER INTERVIEWS</span>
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
            <span>meetbot</span>
          </div>

          <div className="auth-heading">
            <p className="eyebrow auth-eyebrow">YOUR MEETING WORKSPACE</p>
            <h2 id="auth-title">{creatingAccount ? "Create your account" : "Welcome back"}</h2>
            <p>{creatingAccount ? "Start keeping every conversation in view." : "Sign in to pick up where your team left off."}</p>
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
          <span>© 2026 Meetbot</span>
          <a href="mailto:support@meetbot.app">Need help?</a>
        </footer>
      </section>
    </main>
  )
}

export default App
