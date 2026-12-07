import { useState, type ChangeEvent } from "react"
import {
  Activity,
  ArrowRight,
  AudioLines,
  BarChart3,
  Captions,
  ChevronRight,
  Clock3,
  FileText,
  LayoutDashboard,
  LogOut,
  MessagesSquare,
  Plus,
  Settings,
  Sparkles,
  Upload,
} from "lucide-react"
import { Button } from "./components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "./components/ui/card"

type DashboardSection = "Overview" | "Mock interviews" | "Resume profile" | "Feedback" | "Transcripts"

type DashboardProps = {
  profileName: string
  onSignOut: () => void
}

const navigation = [
  { label: "Overview", icon: LayoutDashboard },
  { label: "Mock interviews", icon: MessagesSquare },
  { label: "Resume profile", icon: FileText },
  { label: "Feedback", icon: BarChart3 },
  { label: "Transcripts", icon: Captions },
] as const

export function Dashboard({ profileName, onSignOut }: DashboardProps) {
  const [activeSection, setActiveSection] = useState<DashboardSection>("Overview")
  const [resumeName, setResumeName] = useState("")

  function chooseResume(event: ChangeEvent<HTMLInputElement>) {
    setResumeName(event.currentTarget.files?.[0]?.name ?? "")
  }

  function startInterview() {
    setActiveSection("Mock interviews")
  }

  return (
    <main className="dashboard-shell">
      <aside className="dashboard-sidebar">
        <a className="dashboard-brand" href="#overview" onClick={() => setActiveSection("Overview")}>
          <span className="dashboard-brand-mark"><AudioLines size={18} strokeWidth={2.2} /></span>
          <span>AI-G-meet</span>
        </a>

        <div className="workspace-switcher">
          <span className="workspace-avatar">{profileName.slice(0, 1).toUpperCase()}</span>
          <span className="workspace-name"><strong>{profileName}</strong><small>Personal workspace</small></span>
          <ChevronRight aria-hidden="true" size={15} />
        </div>

        <p className="sidebar-label">WORKSPACE</p>
        <nav className="dashboard-nav" aria-label="Workspace navigation">
          {navigation.map(({ label, icon: Icon }) => (
            <Button
              aria-current={activeSection === label ? "page" : undefined}
              className={`dashboard-nav-item${activeSection === label ? " is-active" : ""}`}
              key={label}
              onClick={() => setActiveSection(label)}
              variant="ghost"
            >
              <Icon aria-hidden="true" size={17} strokeWidth={1.8} />
              <span>{label}</span>
            </Button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-plan">
            <div className="sidebar-plan-icon"><Sparkles size={16} /></div>
            <div><strong>Make every answer count</strong><span>Your practice space is ready.</span></div>
          </div>
          <Button className="dashboard-nav-item" onClick={() => setActiveSection("Overview")} variant="ghost">
            <Settings aria-hidden="true" size={17} strokeWidth={1.8} />
            <span>Settings</span>
          </Button>
          <Button className="dashboard-nav-item signout-item" onClick={onSignOut} variant="ghost">
            <LogOut aria-hidden="true" size={17} strokeWidth={1.8} />
            <span>Sign out</span>
          </Button>
        </div>
      </aside>

      <section className="dashboard-main">
        <header className="dashboard-topbar">
          <div className="dashboard-breadcrumb"><span>Workspace</span><ChevronRight size={14} /><strong>{activeSection}</strong></div>
          <div className="dashboard-topbar-right">
            <span className="dashboard-topbar-caption">AI INTERVIEW COACH</span>
            <span className="topbar-avatar" aria-label={`Signed in as ${profileName}`}>{profileName.slice(0, 1).toUpperCase()}</span>
          </div>
        </header>

        <div className="dashboard-content">
          {activeSection === "Overview" && (
            <Overview profileName={profileName} resumeName={resumeName} onStartInterview={startInterview} onResume={() => setActiveSection("Resume profile")} />
          )}
          {activeSection === "Mock interviews" && <InterviewSection onStartInterview={() => setActiveSection("Resume profile")} />}
          {activeSection === "Resume profile" && <ResumeSection resumeName={resumeName} onChooseResume={chooseResume} />}
          {activeSection === "Feedback" && <EmptySection icon={BarChart3} title="Feedback" description="Your scorecards and coaching notes will appear here after your first mock interview." />}
          {activeSection === "Transcripts" && <EmptySection icon={Captions} title="Live transcripts" description="Questions, answers, and session transcripts will be collected here as you practice." />}
        </div>
      </section>
    </main>
  )
}

function Overview({
  profileName,
  resumeName,
  onStartInterview,
  onResume,
}: {
  profileName: string
  resumeName: string
  onStartInterview: () => void
  onResume: () => void
}) {
  return (
    <>
      <div className="dashboard-page-heading">
        <div>
          <p className="dashboard-eyebrow">YOUR INTERVIEW WORKSPACE</p>
          <h1>Good to see you, {profileName.split(" ")[0]}.</h1>
          <p>Build confidence one thoughtful answer at a time.</p>
        </div>
        <Button className="dashboard-primary-button" onClick={onStartInterview}>
          <Plus aria-hidden="true" size={17} /> Start mock interview
        </Button>
      </div>

      <section className="dashboard-hero" aria-labelledby="dashboard-hero-title">
        <div className="dashboard-hero-copy">
          <span className="hero-kicker"><Sparkles size={14} /> PERSONALIZED PRACTICE</span>
          <h2 id="dashboard-hero-title">Your next interview, built around you.</h2>
          <p>Let your resume guide realistic questions, live transcripts, and clear feedback on every answer.</p>
          <Button className="hero-action" onClick={onStartInterview}>
            Prepare a session <ArrowRight aria-hidden="true" size={16} />
          </Button>
        </div>
        <div className="hero-visual" aria-hidden="true">
          <div className="hero-orbit hero-orbit-outer" />
          <div className="hero-orbit hero-orbit-inner" />
          <div className="hero-signal"><AudioLines size={34} strokeWidth={1.5} /></div>
          <span className="hero-signal-dot dot-one" />
          <span className="hero-signal-dot dot-two" />
          <span className="hero-signal-dot dot-three" />
        </div>
      </section>

      <div className="dashboard-section-heading">
        <div><h2>Your progress</h2><p>Insights from your practice sessions</p></div>
        <span className="demo-label">NEW WORKSPACE</span>
      </div>

      <div className="dashboard-metrics">
        <MetricCard icon={MessagesSquare} label="Mock interviews" value="0" detail="Your sessions" />
        <MetricCard icon={Activity} label="Answers practiced" value="0" detail="Across all sessions" />
        <MetricCard icon={BarChart3} label="Average score" value="—" detail="Available after practice" />
        <MetricCard icon={Clock3} label="Practice time" value="0 min" detail="Time well invested" />
      </div>

      <div className="dashboard-lower-grid">
        <Card className="dashboard-card activity-card">
          <CardHeader className="dashboard-card-header">
            <div><CardTitle>Recent interviews</CardTitle><CardDescription>Your latest practice sessions</CardDescription></div>
            <span className="card-header-icon"><Clock3 size={16} /></span>
          </CardHeader>
          <CardContent>
            <div className="empty-activity">
              <div className="empty-activity-icon"><MessagesSquare size={20} /></div>
              <strong>Your first session starts here</strong>
              <p>Practice with questions shaped around your experience.</p>
              <Button className="text-button" onClick={onStartInterview} variant="ghost">
                Start practicing <ArrowRight size={15} />
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card className="dashboard-card resume-card">
          <CardHeader className="dashboard-card-header">
            <div><CardTitle>Resume profile</CardTitle><CardDescription>Personalize your questions</CardDescription></div>
            <span className="card-header-icon"><FileText size={16} /></span>
          </CardHeader>
          <CardContent>
            <div className="resume-status-row">
              <span className={`resume-status-dot${resumeName ? " is-ready" : ""}`} />
              <span>{resumeName ? "Resume selected" : "No resume added yet"}</span>
            </div>
            <p className="resume-card-copy">Add your resume to help AI-G-meet tailor interview questions to your experience.</p>
            {resumeName && <p className="resume-file-name">{resumeName}</p>}
            <Button className="resume-link" onClick={onResume} variant="outline">
              {resumeName ? "View resume profile" : "Set up resume profile"} <ChevronRight size={15} />
            </Button>
          </CardContent>
        </Card>
      </div>
    </>
  )
}

function MetricCard({
  icon: Icon,
  label,
  value,
  detail,
}: {
  icon: typeof Activity
  label: string
  value: string
  detail: string
}) {
  return (
    <Card className="dashboard-card metric-card">
      <CardContent>
        <div className="metric-topline"><span>{label}</span><Icon aria-hidden="true" size={16} strokeWidth={1.7} /></div>
        <strong className="metric-value">{value}</strong>
        <span className="metric-detail">{detail}</span>
      </CardContent>
    </Card>
  )
}

function InterviewSection({ onStartInterview }: { onStartInterview: () => void }) {
  return (
    <SectionPage eyebrow="PRACTICE ROOM" title="Mock interviews" description="Prepare for the real thing with focused, resume-aware practice.">
      <Card className="dashboard-card section-empty-card">
        <CardContent>
          <div className="section-empty-icon"><MessagesSquare size={22} /></div>
          <h2>Ready when you are</h2>
          <p>Your interview history will show here. Add a resume first so your questions can reflect your experience.</p>
          <Button className="dashboard-primary-button" onClick={onStartInterview}><FileText size={16} /> Set up resume profile</Button>
        </CardContent>
      </Card>
    </SectionPage>
  )
}

function ResumeSection({
  resumeName,
  onChooseResume,
}: {
  resumeName: string
  onChooseResume: (event: ChangeEvent<HTMLInputElement>) => void
}) {
  return (
    <SectionPage eyebrow="YOUR EXPERIENCE" title="Resume profile" description="Give your AI interviewer the context to ask better questions.">
      <Card className="dashboard-card resume-setup-card">
        <CardHeader><CardTitle>Build your interview profile</CardTitle><CardDescription>Choose a resume file to personalize your practice.</CardDescription></CardHeader>
        <CardContent>
          <label className="resume-dropzone" htmlFor="resume-file">
            <span className="upload-icon"><Upload size={19} /></span>
            <strong>{resumeName || "Choose your resume"}</strong>
            <span>PDF, DOC, or DOCX</span>
            <input id="resume-file" type="file" accept=".pdf,.doc,.docx" onChange={onChooseResume} />
          </label>
          <p className="local-file-note">File selection is local in this preview; resume upload needs a backend endpoint.</p>
        </CardContent>
      </Card>
    </SectionPage>
  )
}

function EmptySection({
  icon: Icon,
  title,
  description,
}: {
  icon: typeof Activity
  title: string
  description: string
}) {
  return (
    <SectionPage eyebrow="SESSION INSIGHTS" title={title} description={description}>
      <Card className="dashboard-card section-empty-card">
        <CardContent>
          <div className="section-empty-icon"><Icon size={22} /></div>
          <h2>Nothing here yet</h2>
          <p>Complete a mock interview and this space will fill with useful insights.</p>
        </CardContent>
      </Card>
    </SectionPage>
  )
}

function SectionPage({
  eyebrow,
  title,
  description,
  children,
}: {
  eyebrow: string
  title: string
  description: string
  children: React.ReactNode
}) {
  return (
    <>
      <div className="dashboard-page-heading section-page-heading">
        <div><p className="dashboard-eyebrow">{eyebrow}</p><h1>{title}</h1><p>{description}</p></div>
      </div>
      {children}
    </>
  )
}