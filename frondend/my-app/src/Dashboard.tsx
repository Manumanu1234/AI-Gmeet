import { useCallback, useEffect, useState } from "react"
import {
  ArrowRight,
  AudioLines,
  BriefcaseBusiness,
  CalendarDays,
  Code2,
  ChevronDown,
  ChevronRight,
  Copy,
  ExternalLink,
  GitBranch,
  Mail,
  LayoutDashboard,
  LogOut,
  MapPin,
  Plus,
  Send,
  Settings,
  Users,
  Video,
  X,
} from "lucide-react"
import {
  Area,
  AreaChart,
  CartesianGrid,
  XAxis,
  YAxis,
} from "recharts"
import { Button } from "./components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "./components/ui/card"
import {
  ChartContainer,
  ChartTooltip,
  ChartTooltipContent,
  type ChartConfig,
} from "./components/ui/chart"
import { Progress } from "./components/ui/progress"

type DashboardSection = "Overview" | "Job posts" | "Applications" | "Shortlisted" | "Calendar" | "Company profile"

type GitHubAnalysis = {
  summary: string
  username: string
  bio: string
  followers: number
  public_repos: number
  analyzed_repos: number
  stars_in_analyzed_repos: number
  forks_in_analyzed_repos: number
  top_languages: Array<{ name: string; repository_count: number }>
  recent_repositories: Array<{
    name: string
    description: string
    language: string | null
    stars: number
    pushed_at: string | null
    url: string | null
  }>
}

type Applicant = {
  id: number
  name: string
  email: string
  phone: string
  experience: string
  resumeId: string | null
  resumeName: string
  resumeUrl: string | null
  githubUrl: string | null
  leetcodeUrl: string | null
  roleMatchScore: number | null
  roleMatchSummary: string | null
  roleMatchStrengths: string[]
  roleMatchGaps: string[]
  githubAnalysis: GitHubAnalysis | null
  interviewEventId: number | null
  interviewReviewStatus: string | null
  interviewReview: AfterInterviewReview | null
  appliedAt: string
  status: string
}

type AfterInterviewReview = {
  overall_score: number
  technical_score: number
  communication_score: number
  problem_solving_score: number
  role_alignment_score: number
  recommendation: string
  interview_summary: string
  overall_review: string
  communication_review: string
  strengths: string[]
  areas_for_improvement: string[]
  evidence: string[]
}

type JobPost = {
  id: number
  publicSlug: string
  title: string
  department: string
  location: string
  employmentType: string
  description: string
  status: "Open" | "Closed"
  createdAt: string
  applicants: Applicant[]
}

type ApiJob = {
  id: number
  public_slug: string
  title: string
  department: string
  location: string
  employment_type: string
  description: string
  status: "Open" | "Closed"
  applicant_count: number
  created_at: string
}

type ApiApplication = {
  id: number
  full_name: string
  email: string
  phone: string | null
  experience: string
  resume_id: string | null
  resume_name: string | null
  resume_url: string | null
  github_url?: string | null
  leetcode_url?: string | null
  role_match_score?: number | null
  role_match_summary?: string | null
  role_match_strengths?: string[] | null
  role_match_gaps?: string[] | null
  github_analysis?: GitHubAnalysis | null
  interview_event_id?: number | null
  interview_review_status?: string | null
  interview_review?: AfterInterviewReview | null
  applied_at: string
  status: string
}

type ApiEvent = {
  id: number
  title: string
  starts_at: string
  timezone: string
  meet_link: string
}

type CalendarEvent = { id: number; date: string; time: string; title: string; meetLink?: string }

const API_BASE_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "")

function safeProfileUrl(value: string | null) {
  if (!value) return null
  try {
    const url = new URL(value)
    return url.protocol === "http:" || url.protocol === "https:" ? url.href : null
  } catch {
    return null
  }
}

function getRoleMatchRating(score: number) {
  if (score >= 85) return "Excellent match"
  if (score >= 70) return "Strong match"
  if (score >= 50) return "Partial match"
  return "Limited match"
}

type DashboardProps = {
  profileName: string
  onSignOut: () => void
}

const navigation = [
  { label: "Overview", icon: LayoutDashboard },
  { label: "Job posts", icon: BriefcaseBusiness },
  { label: "Applications", icon: Users },
  { label: "Shortlisted", icon: Users },
  { label: "Calendar", icon: CalendarDays },
  { label: "Company profile", icon: Settings },
] as const

export function Dashboard({ profileName, onSignOut }: DashboardProps) {
  const [activeSection, setActiveSection] = useState<DashboardSection>("Overview")
  const [jobs, setJobs] = useState<JobPost[]>([])
  const [createJobOpen, setCreateJobOpen] = useState(false)

  const loadJobs = useCallback(async () => {
    const response = await fetch(`${API_BASE_URL}/hr/jobs`, { credentials: "include" })
    if (!response.ok) throw new Error("Could not load job posts")
    const apiJobs = await response.json() as ApiJob[]

    const loadedJobs = await Promise.all(apiJobs.map(async (job) => {
      const applicationsResponse = await fetch(`${API_BASE_URL}/hr/jobs/${job.id}/applications`, { credentials: "include" })
      const apiApplications = applicationsResponse.ok ? await applicationsResponse.json() as ApiApplication[] : []
      return {
        id: job.id,
        publicSlug: job.public_slug,
        title: job.title,
        department: job.department,
        location: job.location,
        employmentType: job.employment_type,
        description: job.description,
        status: job.status,
        createdAt: job.created_at,
        applicants: apiApplications.map((application) => ({
          id: application.id,
          name: application.full_name,
          email: application.email,
          phone: application.phone || "",
          experience: application.experience,
          resumeId: application.resume_id,
          resumeName: application.resume_name || "Resume not attached",
          resumeUrl: application.resume_url,
          githubUrl: application.github_url || null,
          leetcodeUrl: application.leetcode_url || null,
          roleMatchScore: application.role_match_score ?? null,
          roleMatchSummary: application.role_match_summary || null,
          roleMatchStrengths: application.role_match_strengths || [],
          roleMatchGaps: application.role_match_gaps || [],
          githubAnalysis: application.github_analysis || null,
          interviewEventId: application.interview_event_id ?? null,
          interviewReviewStatus: application.interview_review_status ?? null,
          interviewReview: application.interview_review ?? null,
          appliedAt: application.applied_at,
          status: application.status,
        })),
      }
    }))
    setJobs(loadedJobs)
  }, [])

  useEffect(() => {
    void loadJobs().catch((error: unknown) => {
      console.error("Could not load dashboard jobs", error)
    })
  }, [loadJobs])

  useEffect(() => {
    if (activeSection !== "Shortlisted") return
    const refresh = window.setInterval(() => {
      void loadJobs().catch((error: unknown) => {
        console.error("Could not refresh shortlisted candidates", error)
      })
    }, 15_000)
    return () => window.clearInterval(refresh)
  }, [activeSection, loadJobs])

  async function saveJobs(nextJobs: JobPost[]) {
    setJobs(nextJobs)
  }

  async function createJob(job: Omit<JobPost, "id" | "publicSlug" | "createdAt" | "applicants">) {
    const response = await fetch(`${API_BASE_URL}/hr/jobs`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: job.title,
        department: job.department,
        location: job.location,
        employment_type: job.employmentType,
        description: job.description,
      }),
    })
    if (!response.ok) throw new Error("Could not create job post")
    await loadJobs()
    setCreateJobOpen(false)
  }

  return (
    <main className="dashboard-shell">
      <aside className="dashboard-sidebar">
        <a className="dashboard-brand" href="#overview" onClick={() => setActiveSection("Overview")}>
          <span className="dashboard-brand-mark"><AudioLines size={18} strokeWidth={2.2} /></span>
          <span>Meetora</span>
        </a>

        <div className="workspace-switcher">
          <span className="workspace-avatar">{profileName.slice(0, 1).toUpperCase()}</span>
          <span className="workspace-name"><strong>{profileName}</strong><small>Hiring workspace</small></span>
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
            <span className="dashboard-topbar-caption">{profileName}</span>
            <span className="topbar-avatar" aria-label={`Signed in as ${profileName}`}>{profileName.slice(0, 1).toUpperCase()}</span>
          </div>
        </header>

        <div className="dashboard-content">
          {activeSection === "Overview" && (
            <JobsOverview jobs={jobs} profileName={profileName} onCreateJob={() => setCreateJobOpen(true)} onViewJobs={() => setActiveSection("Job posts")} />
          )}
          {activeSection === "Job posts" && (
            <JobPostsSection jobs={jobs} onCreateJob={() => setCreateJobOpen(true)} onSaveJobs={saveJobs} />
          )}
          {activeSection === "Applications" && <ApplicationsSection jobs={jobs} profileName={profileName} onInterviewScheduled={loadJobs} />}
          {activeSection === "Shortlisted" && <ShortlistedSection jobs={jobs} />}
          {activeSection === "Calendar" && <CalendarSection />}
          {activeSection === "Company profile" && <CompanyProfileSection profileName={profileName} />}
        </div>
      </section>
      {createJobOpen && <CreateJobModal onClose={() => setCreateJobOpen(false)} onCreate={createJob} />}
    </main>
  )
}

function JobsOverview({
  jobs,
  profileName,
  onCreateJob,
  onViewJobs,
}: {
  jobs: JobPost[]
  profileName: string
  onCreateJob: () => void
  onViewJobs: () => void
}) {
  const applicantCount = jobs.reduce((total, job) => total + job.applicants.length, 0)
  const pipelineCount = jobs.reduce((total, job) => total + job.applicants.filter((applicant) => applicant.status !== "Rejected" && applicant.status !== "Hired").length, 0)
  const openJobs = jobs.filter((job) => job.status === "Open").length
  const applicantTrend = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"].map((month, index) => ({
    month,
    applications: index === 5 ? applicantCount : 0,
  }))
  const applicationsByRole = jobs.slice(0, 5).map((job) => ({
    role: job.title,
    applications: job.applicants.length,
  }))
  const maxRoleApplications = Math.max(...applicationsByRole.map(({ applications }) => applications), 0)
  const roleChartScale = Math.max(4, Math.ceil(maxRoleApplications / 4) * 4)
  const roleChartTicks = [roleChartScale, roleChartScale * 0.75, roleChartScale * 0.5, roleChartScale * 0.25, 0]
  const chartConfig = {
    applications: { label: "Applications", color: "#171717" },
  } satisfies ChartConfig

  return (
    <>
      <div className="dashboard-page-heading">
        <div>
          <p className="dashboard-eyebrow">HIRING WORKSPACE</p>
          <h1>Good to see you, {profileName.split(" ")[0]}.</h1>
          <p>Manage open roles and review candidates in one place.</p>
        </div>
        <Button className="dashboard-primary-button" onClick={onCreateJob}>
          <Plus aria-hidden="true" size={17} /> Create job post
        </Button>
      </div>

      <div className="dashboard-metrics hr-metrics">
        <MetricCard icon={BriefcaseBusiness} label="Open positions" value={String(openJobs)} detail="Active job posts" />
        <MetricCard icon={Users} label="Applications" value={String(applicantCount)} detail="Across all roles" />
        <MetricCard icon={LayoutDashboard} label="Job posts" value={String(jobs.length)} detail="Published and draft" />
        <MetricCard icon={BriefcaseBusiness} label="Hiring pipeline" value={String(pipelineCount)} detail="Active candidates" />
      </div>

      <div className="overview-analytics-grid">
        <Card className="dashboard-card overview-chart-card">
          <CardHeader className="dashboard-card-header">
            <div><CardTitle>Application activity</CardTitle><CardDescription>Applications received over time</CardDescription></div>
            <span className="overview-chart-total">{applicantCount} total</span>
          </CardHeader>
          <CardContent>
            <ChartContainer config={chartConfig} className="overview-chart">
              <AreaChart data={applicantTrend} margin={{ top: 12, right: 4, left: -20, bottom: 0 }}>
                <CartesianGrid vertical={false} stroke="#ecece9" />
                <XAxis dataKey="month" axisLine={false} tickLine={false} tick={{ fill: "#888", fontSize: 9 }} dy={8} />
                <YAxis allowDecimals={false} axisLine={false} tickLine={false} tick={{ fill: "#888", fontSize: 9 }} />
                <ChartTooltip cursor={{ stroke: "#b8b8b3", strokeDasharray: "3 3" }} content={<ChartTooltipContent />} />
                <Area type="monotone" dataKey="applications" name="Applications" stroke="var(--color-applications)" fill="var(--color-applications)" fillOpacity={0.09} strokeWidth={2} activeDot={{ r: 4, fill: "#171717", stroke: "#fff", strokeWidth: 2 }} />
              </AreaChart>
            </ChartContainer>
          </CardContent>
        </Card>

        <Card className="dashboard-card overview-chart-card">
          <CardHeader className="dashboard-card-header">
            <div><CardTitle>Applications by role</CardTitle><CardDescription>Candidate distribution</CardDescription></div>
          </CardHeader>
          <CardContent>
            {applicationsByRole.length ? (
              <div className="overview-role-chart" role="img" aria-label="Bar chart showing applications by role">
                <div className="overview-role-axis" aria-hidden="true">
                  {roleChartTicks.map((tick, index) => <span key={index}>{Number.isInteger(tick) ? tick : tick.toFixed(1)}</span>)}
                </div>
                <div className="overview-role-plot">
                  <div className="overview-role-gridlines" aria-hidden="true">
                    {roleChartTicks.map((_, index) => <i key={index} />)}
                  </div>
                  <div className="overview-role-bars">
                    {applicationsByRole.map(({ role, applications }) => {
                      const barHeight = applications ? Math.max(4, (applications / roleChartScale) * 100) : 1
                      return (
                        <div className="overview-role-bar-column" key={role} title={`${role}: ${applications} applications`}>
                          <div className="overview-role-bar-stack">
                            <span className="overview-role-count">{applications}</span>
                            <span className="overview-role-bar" style={{ height: `${barHeight}%` }} />
                          </div>
                        </div>
                      )
                    })}
                  </div>
                </div>
                <div className="overview-role-labels" aria-hidden="true">
                  {applicationsByRole.map(({ role }) => <span key={role} title={role}>{role}</span>)}
                </div>
              </div>
            ) : (
              <div className="overview-chart-empty"><strong>No application data</strong><p>Create a role to start your analytics.</p></div>
            )}
          </CardContent>
        </Card>
      </div>

      <Card className="dashboard-card hr-recent-card">
        <CardHeader className="dashboard-card-header">
          <div><CardTitle>Recent job posts</CardTitle><CardDescription>Roles currently in your hiring workspace</CardDescription></div>
          <Button className="text-button" onClick={onViewJobs} variant="ghost">View all <ArrowRight size={15} /></Button>
        </CardHeader>
        <CardContent>
          {jobs.length === 0 ? (
            <div className="empty-activity"><strong>No job posts yet</strong><p>Create the first role and share its application link.</p></div>
          ) : (
            <div className="recent-job-list">
              {jobs.slice(0, 3).map((job) => (
                <div className="recent-job-row" key={job.id}>
                  <div><strong>{job.title}</strong><span>{job.department} · {job.location}</span></div>
                  <span className={`job-status ${job.status.toLowerCase()}`}>{job.status}</span>
                  <span className="recent-applicant-count"><Users size={14} /> {job.applicants.length}</span>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </>
  )
}

function MetricCard({
  icon: Icon,
  label,
  value,
  detail,
}: {
  icon: typeof LayoutDashboard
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

function JobPostsSection({
  jobs,
  onCreateJob,
  onSaveJobs,
}: {
  jobs: JobPost[]
  onCreateJob: () => void
  onSaveJobs: (jobs: JobPost[]) => void
}) {
  const [copiedId, setCopiedId] = useState<number | null>(null)

  async function copyLink(job: JobPost) {
    const link = `${window.location.origin}${window.location.pathname}?apply=${encodeURIComponent(job.publicSlug)}`
    await navigator.clipboard?.writeText(link)
    setCopiedId(job.id)
    window.setTimeout(() => setCopiedId(null), 1600)
  }

  async function toggleStatus(jobId: number) {
    const job = jobs.find((item) => item.id === jobId)
    if (!job) return
    const status = job.status === "Open" ? "Closed" : "Open"
    const response = await fetch(`${API_BASE_URL}/hr/jobs/${jobId}`, {
      method: "PATCH",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    })
    if (response.ok) {
      onSaveJobs(jobs.map((item) => item.id === jobId ? { ...item, status } : item))
    }
  }

  return (
    <SectionPage eyebrow="RECRUITING" title="Job posts" description="Create roles and share a single application link for each position.">
      <div className="section-heading-action">
        <span>{jobs.length} {jobs.length === 1 ? "job post" : "job posts"}</span>
        <Button className="dashboard-primary-button" onClick={onCreateJob}><Plus size={16} /> Create job post</Button>
      </div>
      {jobs.length === 0 ? (
        <Card className="dashboard-card section-empty-card"><CardContent><div className="section-empty-icon"><BriefcaseBusiness size={22} /></div><h2>Create your first job post</h2><p>Add the role details, publish it, and share the public application link.</p><Button className="dashboard-primary-button" onClick={onCreateJob}><Plus size={16} /> Create job post</Button></CardContent></Card>
      ) : (
        <div className="job-card-grid">
          {jobs.map((job) => (
            <Card className="dashboard-card job-card" key={job.id}>
              <CardHeader className="job-card-header">
                <div><span className={`job-status ${job.status.toLowerCase()}`}>{job.status}</span><CardTitle>{job.title}</CardTitle><CardDescription>{job.department}</CardDescription></div>
                <Button className="icon-text-button" variant="ghost" onClick={() => toggleStatus(job.id)}>{job.status === "Open" ? "Close" : "Reopen"}</Button>
              </CardHeader>
              <CardContent>
                <div className="job-meta"><span><MapPin size={14} /> {job.location}</span><span><BriefcaseBusiness size={14} /> {job.employmentType}</span></div>
                <p className="job-description">{job.description}</p>
                <div className="job-card-footer">
                  <span><Users size={15} /> {job.applicants.length} applicants</span>
                  <Button className="copy-link-button" variant="outline" onClick={() => void copyLink(job)}><Copy size={14} /> {copiedId === job.id ? "Copied" : "Copy link"}</Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </SectionPage>
  )
}

function ApplicationsSection({ jobs, profileName, onInterviewScheduled }: { jobs: JobPost[]; profileName: string; onInterviewScheduled: () => Promise<void> }) {
  const [selectedJobId, setSelectedJobId] = useState<number>(jobs[0]?.id || 0)
  const [selectedApplicantId, setSelectedApplicantId] = useState<number | null>(null)
  const [applicantSort, setApplicantSort] = useState<"newest" | "match">("newest")
  const [scheduleOpen, setScheduleOpen] = useState(false)
  const [emailPreview, setEmailPreview] = useState(false)
  const [interviewDate, setInterviewDate] = useState("")
  const [interviewTime, setInterviewTime] = useState("10:00")
  const [meetLink, setMeetLink] = useState("")
  const [scheduleError, setScheduleError] = useState("")
  const [scheduleSuccess, setScheduleSuccess] = useState("")
  const [sendingInvitation, setSendingInvitation] = useState(false)

  async function downloadResume(applicationId: number, fallbackName: string) {
    const response = await fetch(`${API_BASE_URL}/hr/applications/${applicationId}/resume`, { credentials: "include" })
    if (!response.ok) return
    const blob = await response.blob()
    const downloadUrl = URL.createObjectURL(blob)
    const link = document.createElement("a")
    link.href = downloadUrl
    link.download = fallbackName
    link.click()
    URL.revokeObjectURL(downloadUrl)
  }
  const selectedJob = jobs.find((job) => job.id === selectedJobId) || jobs[0]
  const selectedApplicant = selectedJob?.applicants.find((applicant) => applicant.id === selectedApplicantId)
  const sortedApplicants = [...(selectedJob?.applicants || [])].sort((left, right) => {
    if (applicantSort === "match") {
      return (right.roleMatchScore ?? -1) - (left.roleMatchScore ?? -1)
    }
    return Date.parse(right.appliedAt) - Date.parse(left.appliedAt)
  })
  const hasScheduledInterview = selectedApplicant?.status === "Shortlisted" || selectedApplicant?.status === "Accepted"
  const interviewDateTime = interviewDate && interviewTime
    ? new Date(`${interviewDate}T${interviewTime}`).toLocaleString(undefined, { dateStyle: "full", timeStyle: "short" })
    : ""

  function openSchedule() {
    setInterviewDate("")
    setInterviewTime("10:00")
    setMeetLink("")
    setEmailPreview(false)
    setScheduleError("")
    setScheduleSuccess("")
    setScheduleOpen(true)
  }

  async function sendInterviewInvitation() {
    if (!selectedApplicant || !interviewDate || !interviewTime) return
    setScheduleError("")
    setSendingInvitation(true)
    try {
      const response = await fetch(`${API_BASE_URL}/hr/applications/${selectedApplicant.id}/events`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          starts_at: new Date(`${interviewDate}T${interviewTime}`).toISOString(),
          timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
          meet_link: meetLink,
        }),
      })
      if (!response.ok) {
        const result = await response.json().catch(() => null) as { detail?: string } | null
        setScheduleError(result?.detail || "Could not send the interview invitation")
        return
      }
      setScheduleSuccess("Invitation sent and interview added to the calendar.")
      setScheduleOpen(false)
      try {
        await onInterviewScheduled()
      } catch {
        setScheduleSuccess("Invitation sent and saved. Refresh the page to update the application status.")
      }
    } catch {
      setScheduleError("Could not reach the server. Check your connection and try again.")
    } finally {
      setSendingInvitation(false)
    }
  }

  return (
    <SectionPage eyebrow="CANDIDATES" title="Applications" description="Review applicants submitted through each public job link.">
      {jobs.length === 0 ? (
        <Card className="dashboard-card section-empty-card"><CardContent><div className="section-empty-icon"><Users size={22} /></div><h2>No applications yet</h2><p>Create a job post and share its application link to start receiving candidates.</p></CardContent></Card>
      ) : (
        <div className="applications-layout">
          <Card className="dashboard-card applications-sidebar-card">
            <CardHeader className="applications-filter-header">
              <div><CardTitle>Candidate pool</CardTitle><CardDescription>{selectedJob?.applicants.length || 0} applications</CardDescription></div>
            </CardHeader>
            <CardContent>
              <label className="applications-job-label" htmlFor="job-filter">Job post</label>
              <select id="job-filter" className="applications-job-select" value={selectedJob?.id || ""} onChange={(event) => { setSelectedJobId(Number(event.target.value)); setSelectedApplicantId(null) }}>
                {jobs.map((job) => <option value={job.id} key={job.id}>{job.title} ({job.applicants.length})</option>)}
              </select>
              <label className="applications-job-label applications-sort-label" htmlFor="applicant-sort">Sort applicants</label>
              <select id="applicant-sort" className="applications-sort-select" value={applicantSort} onChange={(event) => setApplicantSort(event.target.value as "newest" | "match")}>
                <option value="newest">Newest first</option>
                <option value="match">Best role match</option>
              </select>
              <div className="applicant-card-list">
                {sortedApplicants.length ? sortedApplicants.map((applicant) => (
                  <Card
                    className={`applicant-card${selectedApplicantId === applicant.id ? " is-active" : ""}`}
                    key={applicant.id}
                    size="sm"
                    role="button"
                    tabIndex={0}
                    onClick={() => setSelectedApplicantId(applicant.id)}
                    onKeyDown={(event) => { if (event.key === "Enter" || event.key === " ") setSelectedApplicantId(applicant.id) }}
                  >
                    <CardContent>
                      <span className="applicant-avatar">{applicant.name.slice(0, 1).toUpperCase()}</span>
                      <span className="applicant-card-copy"><strong>{applicant.name}</strong><small>{applicant.experience}</small>{applicant.roleMatchScore !== null && <small className="applicant-card-match">{getRoleMatchRating(applicant.roleMatchScore)}</small>}</span>
                      <ChevronRight aria-hidden="true" size={14} />
                    </CardContent>
                  </Card>
                )) : <Card className="no-applicant-card"><CardContent><Users size={20} /><strong>No applicants for this role</strong><p>Applications submitted through the link appear here.</p></CardContent></Card>}
              </div>
            </CardContent>
          </Card>

          <Card className="dashboard-card applicant-detail-card">
            {selectedApplicant ? (
              <>
                <CardHeader className="applicant-detail-header">
                  <div className="applicant-profile-heading">
                    <span className="applicant-avatar large">{selectedApplicant.name.slice(0, 1).toUpperCase()}</span>
                    <div><CardTitle>{selectedApplicant.name}</CardTitle><CardDescription>{selectedApplicant.experience}</CardDescription></div>
                  </div>
                  <div className="applicant-header-badges">
                    {selectedApplicant.roleMatchScore !== null && <span className="applicant-role-match-badge">{getRoleMatchRating(selectedApplicant.roleMatchScore)}</span>}
                    <span className="applicant-status-badge">{selectedApplicant.status}</span>
                  </div>
                </CardHeader>
                <CardContent>
                  <dl className="applicant-details">
                    <div className="applicant-detail-field"><dt>Email</dt><dd>{selectedApplicant.email}</dd></div>
                    <div className="applicant-detail-field"><dt>Phone</dt><dd>{selectedApplicant.phone || "Not provided"}</dd></div>
                    <div className="applicant-detail-field"><dt>Experience</dt><dd>{selectedApplicant.experience}</dd></div>
                    <div className="applicant-detail-field"><dt>Applied</dt><dd>{new Date(selectedApplicant.appliedAt).toLocaleString()}</dd></div>
                    <div className="applicant-detail-field applicant-resume-field"><dt>Resume</dt><dd>{selectedApplicant.resumeId ? <button className="resume-download-link" type="button" onClick={() => void downloadResume(selectedApplicant.id, selectedApplicant.resumeName)}>{selectedApplicant.resumeName}</button> : "Resume not attached"}</dd></div>
                  </dl>
                  {selectedApplicant.roleMatchScore !== null && <section className="applicant-fit-analysis" aria-label="AI role match analysis">
                    <div className="applicant-fit-header">
                      <div className="applicant-fit-title"><span>RESUME REVIEW</span><strong>Role match</strong></div>
                      <div className="applicant-fit-score">
                        <strong>{getRoleMatchRating(selectedApplicant.roleMatchScore)}</strong>
                        <span>{selectedApplicant.roleMatchScore}<small> / 100</small></span>
                      </div>
                    </div>
                    <Progress
                      className="applicant-fit-progress"
                      aria-label="AI role match score"
                      getAriaValueText={() => `${selectedApplicant.roleMatchScore} out of 100`}
                      max={100}
                      value={selectedApplicant.roleMatchScore}
                    />
                    {selectedApplicant.roleMatchSummary && <p className="applicant-fit-summary">{selectedApplicant.roleMatchSummary}</p>}
                    {(selectedApplicant.roleMatchStrengths.length > 0 || selectedApplicant.roleMatchGaps.length > 0) && <div className="applicant-fit-assessments">
                      {selectedApplicant.roleMatchStrengths.length > 0 && <div className="applicant-fit-assessment is-evidence"><strong>Evidence</strong><ul>{selectedApplicant.roleMatchStrengths.map((item) => <li key={item}>{item}</li>)}</ul></div>}
                      {selectedApplicant.roleMatchGaps.length > 0 && <div className="applicant-fit-assessment is-gaps"><strong>Areas to explore</strong><ul>{selectedApplicant.roleMatchGaps.map((item) => <li key={item}>{item}</li>)}</ul></div>}
                    </div>}
                  </section>}
                  <details className="applicant-more-details" key={selectedApplicant.id}>
                    <summary>
                      <span>Show more details</span>
                      <span className="profile-count">{Number(Boolean(safeProfileUrl(selectedApplicant.githubUrl))) + Number(Boolean(safeProfileUrl(selectedApplicant.leetcodeUrl)))} of 2 available</span>
                      <ChevronDown aria-hidden="true" size={15} />
                    </summary>
                    <div className="applicant-profile-insights">
                      {safeProfileUrl(selectedApplicant.githubUrl) ? <a className="applicant-profile-link" href={safeProfileUrl(selectedApplicant.githubUrl)!} target="_blank" rel="noreferrer">
                        <GitBranch aria-hidden="true" size={17} />
                        <span><strong>GitHub</strong><small>{selectedApplicant.githubAnalysis?.username ? `@${selectedApplicant.githubAnalysis.username}` : "Open profile"}</small></span>
                        <ExternalLink aria-hidden="true" size={14} />
                      </a> : <div className="applicant-profile-link is-unavailable">
                        <GitBranch aria-hidden="true" size={17} />
                        <span><strong>GitHub</strong><small>Not available</small></span>
                      </div>}
                      {safeProfileUrl(selectedApplicant.leetcodeUrl) ? <a className="applicant-profile-link" href={safeProfileUrl(selectedApplicant.leetcodeUrl)!} target="_blank" rel="noreferrer">
                        <Code2 aria-hidden="true" size={17} />
                        <span><strong>LeetCode</strong><small>Open profile</small></span>
                        <ExternalLink aria-hidden="true" size={14} />
                      </a> : <div className="applicant-profile-link is-unavailable">
                        <Code2 aria-hidden="true" size={17} />
                        <span><strong>LeetCode</strong><small>Not available</small></span>
                      </div>}
                      {selectedApplicant.githubAnalysis && <section className="profile-analysis-section">
                        <div className="profile-analysis-heading"><strong>GitHub activity</strong><span>{selectedApplicant.githubAnalysis.analyzed_repos} repositories reviewed</span></div>
                        {selectedApplicant.githubAnalysis.bio && <p className="profile-analysis-summary">{selectedApplicant.githubAnalysis.bio}</p>}
                        <dl className="profile-metrics">
                          <div><dt>Public repos</dt><dd>{selectedApplicant.githubAnalysis.public_repos}</dd></div>
                          <div><dt>Stars</dt><dd>{selectedApplicant.githubAnalysis.stars_in_analyzed_repos}</dd></div>
                          <div><dt>Followers</dt><dd>{selectedApplicant.githubAnalysis.followers}</dd></div>
                          <div><dt>Forks</dt><dd>{selectedApplicant.githubAnalysis.forks_in_analyzed_repos}</dd></div>
                        </dl>
                        {selectedApplicant.githubAnalysis.top_languages.length > 0 && <div className="profile-language-list" aria-label="Top programming languages">
                          {selectedApplicant.githubAnalysis.top_languages.map((language) => <span key={language.name}>{language.name}<small>{language.repository_count}</small></span>)}
                        </div>}
                        {selectedApplicant.githubAnalysis.recent_repositories.length > 0 && <div className="profile-repositories">
                          <strong>Recently active repositories</strong>
                          <ul>{selectedApplicant.githubAnalysis.recent_repositories.slice(0, 4).map((repository) => <li key={repository.name}>
                            {safeProfileUrl(repository.url) ? <a href={safeProfileUrl(repository.url)!} target="_blank" rel="noreferrer">{repository.name}</a> : <span>{repository.name}</span>}
                            <span>{repository.language || "Repository"}</span><span>{repository.stars} stars</span>
                          </li>)}</ul>
                        </div>}
                        <p className="profile-analysis-summary">{selectedApplicant.githubAnalysis.summary}</p>
                      </section>}
                    </div>
                  </details>
                  <div className="applicant-schedule-action"><Button className="dashboard-primary-button" type="button" onClick={openSchedule}><CalendarDays size={15} /> {hasScheduledInterview ? "Reschedule & resend" : "Schedule & email"}</Button></div>
                  {scheduleSuccess && <p className="schedule-success" role="status">{scheduleSuccess}</p>}
                </CardContent>
              </>
            ) : (
              <CardContent><div className="applicant-detail-empty"><Users size={24} /><strong>Select an applicant</strong><p>Candidate contact details and resume information will appear here.</p></div></CardContent>
            )}
          </Card>
        </div>
      )}
      {scheduleOpen && selectedApplicant && selectedJob && (
        <div className="modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setScheduleOpen(false) }}>
          <section className="schedule-modal" role="dialog" aria-modal="true" aria-labelledby="schedule-title">
            <div className="modal-header">
              <div><p className="dashboard-eyebrow">INTERVIEW</p><h2 id="schedule-title">{emailPreview ? (hasScheduledInterview ? "Review updated invitation" : "Review invitation") : (hasScheduledInterview ? "Reschedule interview" : "Schedule interview")}</h2></div>
              <button className="modal-close" type="button" onClick={() => setScheduleOpen(false)} aria-label="Close"><X size={18} /></button>
            </div>
            {!emailPreview ? (
              <form className="schedule-form" onSubmit={(event) => { event.preventDefault(); setEmailPreview(true) }}>
                <p className="schedule-recipient"><strong>{selectedApplicant.name}</strong><span>{selectedApplicant.email}</span></p>
                <div className="schedule-fields">
                  <label>Date<input type="date" value={interviewDate} min={new Date().toLocaleDateString("en-CA")} onChange={(event) => setInterviewDate(event.target.value)} required /></label>
                  <label>Time<input type="time" value={interviewTime} onChange={(event) => setInterviewTime(event.target.value)} required /></label>
                </div>
                <label className="schedule-label">Google Meet link<input type="url" value={meetLink} onChange={(event) => setMeetLink(event.target.value)} placeholder="https://meet.google.com/..." required /></label>
                {scheduleError && <p className="schedule-error" role="alert">{scheduleError}</p>}
                <div className="schedule-actions"><Button type="button" variant="outline" onClick={() => setScheduleOpen(false)}>Cancel</Button><Button className="dashboard-primary-button" type="submit"><Mail size={15} /> Preview email</Button></div>
              </form>
            ) : (
              <div className="email-preview-panel">
                <div className="email-preview-meta"><span>To</span><strong>{selectedApplicant.name} &lt;{selectedApplicant.email}&gt;</strong></div>
                <div className="email-preview-meta"><span>Subject</span><strong>{hasScheduledInterview ? "Updated interview invitation" : "Interview invitation"}: {selectedJob.title}</strong></div>
                <div className="email-preview-body">
                  <p>Hi {selectedApplicant.name},</p>
                  <p>{hasScheduledInterview ? "We would like to update the time for your interview for" : "Thank you for applying for the"} <strong>{selectedJob.title}</strong>{hasScheduledInterview ? "." : " role. We would like to invite you to an interview."}</p>
                  <p><strong>Date and time:</strong> {interviewDateTime} ({Intl.DateTimeFormat().resolvedOptions().timeZone})<br /><strong>Google Meet:</strong> <a href={meetLink} target="_blank" rel="noreferrer">{meetLink}</a></p>
                  <p>Please let us know if this time works for you. We look forward to speaking with you.</p>
                  <p>Best,<br />{profileName}</p>
                </div>
                {scheduleError && <p className="schedule-error" role="alert">{scheduleError}</p>}
                <div className="schedule-actions"><Button type="button" variant="outline" onClick={() => setEmailPreview(false)} disabled={sendingInvitation}>Back</Button><Button className="dashboard-primary-button" type="button" onClick={() => void sendInterviewInvitation()} disabled={sendingInvitation}><Send size={15} /> {sendingInvitation ? "Sending…" : hasScheduledInterview ? "Resend invitation" : "Send invitation"}</Button></div>
              </div>
            )}
          </section>
        </div>
      )}
    </SectionPage>
  )
}

function ShortlistedSection({ jobs }: { jobs: JobPost[] }) {
  const shortlisted = jobs.flatMap((job) => job.applicants
    .filter((applicant) => applicant.status === "Shortlisted" || applicant.status === "Accepted")
    .map((applicant) => ({ ...applicant, jobTitle: job.title })))
  const [selectedApplicantId, setSelectedApplicantId] = useState<number | null>(null)
  const selectedApplicant = shortlisted.find((applicant) => applicant.id === selectedApplicantId) || shortlisted[0]

  return (
    <SectionPage eyebrow="CANDIDATES" title="Shortlisted" description="Candidates with scheduled interviews and their current review.">
      {shortlisted.length === 0 ? (
        <Card className="dashboard-card section-empty-card"><CardContent><div className="section-empty-icon"><Users size={22} /></div><h2>No shortlisted candidates</h2><p>Scheduling an interview adds that candidate to this list.</p></CardContent></Card>
      ) : (
        <div className="shortlisted-layout">
          <Card className="dashboard-card shortlisted-list-card">
            <CardHeader className="applications-filter-header">
              <div><CardTitle>Shortlisted candidates</CardTitle><CardDescription>{shortlisted.length} candidates</CardDescription></div>
            </CardHeader>
            <CardContent>
              <div className="shortlisted-candidate-list">
                {shortlisted.map((applicant) => (
                  <button
                    aria-pressed={selectedApplicant?.id === applicant.id}
                    className={`shortlisted-candidate${selectedApplicant?.id === applicant.id ? " is-active" : ""}`}
                    key={applicant.id}
                    onClick={() => setSelectedApplicantId(applicant.id)}
                    type="button"
                  >
                    <span className="applicant-avatar">{applicant.name.slice(0, 1).toUpperCase()}</span>
                    <span className="shortlisted-candidate-copy"><strong>{applicant.name}</strong><small>{applicant.jobTitle}</small></span>
                    {applicant.roleMatchScore !== null && <span className="shortlisted-match-score">{applicant.roleMatchScore}/100</span>}
                  </button>
                ))}
              </div>
            </CardContent>
          </Card>

          {selectedApplicant && <Card className="dashboard-card shortlisted-review-card">
            <CardHeader className="applicant-detail-header">
              <div className="applicant-profile-heading">
                <span className="applicant-avatar large">{selectedApplicant.name.slice(0, 1).toUpperCase()}</span>
                <div><CardTitle>{selectedApplicant.name}</CardTitle><CardDescription>{selectedApplicant.jobTitle}</CardDescription></div>
              </div>
              <span className="applicant-status-badge">{selectedApplicant.status}</span>
            </CardHeader>
            <CardContent className="shortlisted-review-content">
              <dl className="shortlisted-candidate-facts">
                <div><dt>Email</dt><dd>{selectedApplicant.email}</dd></div>
                <div><dt>Experience</dt><dd>{selectedApplicant.experience}</dd></div>
                <div><dt>Applied</dt><dd>{new Date(selectedApplicant.appliedAt).toLocaleDateString()}</dd></div>
              </dl>
              <details className="shortlisted-ai-review">
                <summary>
                  <strong>Current role review</strong>
                  {selectedApplicant.roleMatchScore !== null && <span>{getRoleMatchRating(selectedApplicant.roleMatchScore)} · {selectedApplicant.roleMatchScore}/100</span>}
                  <ChevronDown aria-hidden="true" size={15} />
                </summary>
                <div className="shortlisted-ai-review-content">
                  {selectedApplicant.roleMatchSummary ? <p>{selectedApplicant.roleMatchSummary}</p> : <p className="shortlisted-review-empty">No role review is available yet.</p>}
                  {(selectedApplicant.roleMatchStrengths.length > 0 || selectedApplicant.roleMatchGaps.length > 0) && <div className="shortlisted-review-signals">
                    {selectedApplicant.roleMatchStrengths.length > 0 && <div><strong>Evidence</strong><ul>{selectedApplicant.roleMatchStrengths.map((item) => <li key={item}>{item}</li>)}</ul></div>}
                    {selectedApplicant.roleMatchGaps.length > 0 && <div><strong>Follow-up areas</strong><ul>{selectedApplicant.roleMatchGaps.map((item) => <li key={item}>{item}</li>)}</ul></div>}
                  </div>}
                </div>
              </details>
              <details className="shortlisted-overall-review">
                <summary>
                  <strong>Overall review</strong>
                  {selectedApplicant.interviewReview && <span>{selectedApplicant.interviewReview.recommendation} · {selectedApplicant.interviewReview.overall_score}/100</span>}
                  <ChevronDown aria-hidden="true" size={15} />
                </summary>
                <div className="shortlisted-overall-review-content">
                  {selectedApplicant.interviewReview ? (
                    <>
                      <section className="interview-review-summary">
                        <span>INTERVIEW SUMMARY</span>
                        <p>{selectedApplicant.interviewReview.interview_summary}</p>
                      </section>
                      <section className="interview-review-assessment">
                        <h3>Overall review</h3>
                        <p>{selectedApplicant.interviewReview.overall_review?.trim() || "No overall review text is available for this saved interview review."}</p>
                        <p><strong>Communication</strong>{selectedApplicant.interviewReview.communication_review}</p>
                      </section>
                      <div className="shortlisted-review-signals">
                        <section className="interview-review-scores">
                          <h3>Score breakdown</h3>
                          {([
                            ["Technical", selectedApplicant.interviewReview.technical_score],
                            ["Communication", selectedApplicant.interviewReview.communication_score],
                            ["Problem solving", selectedApplicant.interviewReview.problem_solving_score],
                            ["Role alignment", selectedApplicant.interviewReview.role_alignment_score],
                          ] as const).map(([label, score]) => (
                            <div className="interview-review-score" key={label}>
                              <div><span>{label}</span><strong>{score}/100</strong></div>
                              <div className="interview-review-score-track" aria-hidden="true">
                                <span style={{ width: `${score}%` }} />
                              </div>
                            </div>
                          ))}
                        </section>
                        {selectedApplicant.interviewReview.strengths.length > 0 && <div><strong>Strengths</strong><ul>{selectedApplicant.interviewReview.strengths.map((item) => <li key={item}>{item}</li>)}</ul></div>}
                        {selectedApplicant.interviewReview.areas_for_improvement.length > 0 && <div><strong>Development areas</strong><ul>{selectedApplicant.interviewReview.areas_for_improvement.map((item) => <li key={item}>{item}</li>)}</ul></div>}
                        {selectedApplicant.interviewReview.evidence.length > 0 && <div><strong>Interview evidence</strong><ul>{selectedApplicant.interviewReview.evidence.map((item) => <li key={item}>{item}</li>)}</ul></div>}
                      </div>
                    </>
                  ) : <p>
                    {selectedApplicant.interviewReviewStatus === "generating"
                      ? "The interview review is being generated."
                      : selectedApplicant.interviewReviewStatus === "failed"
                        ? "The interview review could not be generated."
                        : "No overall review is available yet. It will appear after the interview is complete."}
                  </p>}
                </div>
              </details>
            </CardContent>
          </Card>}
        </div>
      )}
    </SectionPage>
  )
}

function CalendarSection() {
  const today = new Date()
  const [visibleMonth, setVisibleMonth] = useState(new Date(today.getFullYear(), today.getMonth(), 1))
  const [selectedDate, setSelectedDate] = useState(today)
  const [events, setEvents] = useState<CalendarEvent[]>([])
  const [eventsLoading, setEventsLoading] = useState(true)
  const [eventsError, setEventsError] = useState("")
  const [eventTitle, setEventTitle] = useState("")
  const [eventTime, setEventTime] = useState("09:00")

  const dateKey = (date: Date) => `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`

  useEffect(() => {
    let cancelled = false
    async function loadEvents() {
      try {
        const response = await fetch(`${API_BASE_URL}/hr/events`, { credentials: "include" })
        if (!response.ok) throw new Error("Could not load calendar events")
        const apiEvents = await response.json() as ApiEvent[]
        if (cancelled) return
        setEvents(apiEvents.map((event) => {
          const startsAt = new Date(event.starts_at)
          const dateParts = new Intl.DateTimeFormat("en-CA", {
            timeZone: event.timezone,
            year: "numeric",
            month: "2-digit",
            day: "2-digit",
          }).formatToParts(startsAt)
          const datePart = (type: string) => dateParts.find((part) => part.type === type)?.value || ""
          return {
            id: event.id,
            date: `${datePart("year")}-${datePart("month")}-${datePart("day")}`,
            time: startsAt.toLocaleTimeString(undefined, { timeZone: event.timezone, hour: "2-digit", minute: "2-digit" }),
            title: event.title,
            meetLink: event.meet_link,
          }
        }))
      } catch {
        if (!cancelled) setEventsError("Could not load scheduled interviews.")
      } finally {
        if (!cancelled) setEventsLoading(false)
      }
    }
    void loadEvents()
    return () => { cancelled = true }
  }, [])

  const monthLabel = visibleMonth.toLocaleDateString(undefined, { month: "long", year: "numeric" })
  const firstDay = new Date(visibleMonth.getFullYear(), visibleMonth.getMonth(), 1).getDay()
  const daysInMonth = new Date(visibleMonth.getFullYear(), visibleMonth.getMonth() + 1, 0).getDate()
  const calendarCells = Array.from({ length: 42 }, (_, index) => {
    const day = index - firstDay + 1
    return day > 0 && day <= daysInMonth ? new Date(visibleMonth.getFullYear(), visibleMonth.getMonth(), day) : null
  })
  const selectedKey = dateKey(selectedDate)
  const selectedEvents = events.filter((event) => event.date === selectedKey)

  function changeMonth(offset: number) {
    setVisibleMonth(new Date(visibleMonth.getFullYear(), visibleMonth.getMonth() + offset, 1))
  }

  function addEvent(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!eventTitle.trim()) return
    setEvents((current) => [...current, { id: Date.now(), date: selectedKey, time: eventTime, title: eventTitle.trim() }])
    setEventTitle("")
  }

  return (
    <SectionPage eyebrow="SCHEDULING" title="Calendar" description="Plan interviews and hiring meetings.">
      <div className="calendar-layout">
        <Card className="dashboard-card calendar-card">
          <CardHeader className="calendar-card-header">
            <div><CardTitle>{monthLabel}</CardTitle><CardDescription>Select a date to schedule or review events</CardDescription></div>
            <div className="calendar-controls">
              <Button type="button" variant="outline" onClick={() => changeMonth(-1)} aria-label="Previous month">‹</Button>
              <Button type="button" variant="outline" onClick={() => setVisibleMonth(new Date(today.getFullYear(), today.getMonth(), 1))}>Today</Button>
              <Button type="button" variant="outline" onClick={() => changeMonth(1)} aria-label="Next month">›</Button>
            </div>
          </CardHeader>
          <CardContent>
            <div className="calendar-weekdays" aria-hidden="true">
              {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map((day) => <span key={day}>{day}</span>)}
            </div>
            <div className="calendar-grid">
              {calendarCells.map((date, index) => {
                if (!date) return <span className="calendar-day is-empty" key={`empty-${index}`} />
                const key = dateKey(date)
                const isSelected = key === selectedKey
                const hasEvents = events.some((event) => event.date === key)
                const isToday = key === dateKey(today)
                return (
                  <button
                    type="button"
                    className={`calendar-day${isSelected ? " is-selected" : ""}${isToday ? " is-today" : ""}`}
                    key={key}
                    onClick={() => setSelectedDate(date)}
                  >
                    <span>{date.getDate()}</span>
                    {hasEvents && <i aria-label="Scheduled event" />}
                  </button>
                )
              })}
            </div>
          </CardContent>
        </Card>

        <Card className="dashboard-card calendar-agenda-card">
          <CardHeader className="calendar-agenda-header">
            <div><CardTitle>{selectedDate.toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" })}</CardTitle><CardDescription>{selectedEvents.length} {selectedEvents.length === 1 ? "event" : "events"}</CardDescription></div>
          </CardHeader>
          <CardContent>
            <div className="calendar-event-list">
              {eventsLoading ? <div className="calendar-empty"><strong>Loading events…</strong></div> : eventsError ? <div className="calendar-empty"><strong>{eventsError}</strong></div> : selectedEvents.length ? selectedEvents.map((event) => (
                <div className="calendar-event" key={event.id}><time>{event.time}</time><div className="calendar-event-copy"><strong>{event.title}</strong>{event.meetLink && <a href={event.meetLink} target="_blank" rel="noreferrer"><Video size={12} /> Join meeting</a>}</div></div>
              )) : <div className="calendar-empty"><CalendarDays size={20} /><strong>No events scheduled</strong><p>Add an interview or meeting for this date.</p></div>}
            </div>
            <form className="calendar-event-form" onSubmit={addEvent}>
              <label>Event name<input value={eventTitle} onChange={(event) => setEventTitle(event.target.value)} placeholder="Candidate interview" required /></label>
              <label>Time<input value={eventTime} onChange={(event) => setEventTime(event.target.value)} type="time" required /></label>
              <Button className="dashboard-primary-button" type="submit">Add event</Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </SectionPage>
  )
}

function CreateJobModal({ onClose, onCreate }: { onClose: () => void; onCreate: (job: Omit<JobPost, "id" | "publicSlug" | "createdAt" | "applicants">) => void }) {
  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    onCreate({
      title: String(form.get("title") || ""),
      department: String(form.get("department") || ""),
      location: String(form.get("location") || ""),
      employmentType: String(form.get("employmentType") || "Full-time"),
      description: String(form.get("description") || ""),
      status: "Open",
    })
  }

  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose() }}>
      <section className="create-job-modal" role="dialog" aria-modal="true" aria-labelledby="create-job-title">
        <div className="modal-header"><div><p className="dashboard-eyebrow">NEW ROLE</p><h2 id="create-job-title">Create job post</h2></div><button className="modal-close" type="button" onClick={onClose} aria-label="Close"><X size={18} /></button></div>
        <form className="job-form" onSubmit={handleSubmit}>
          <label>Job title<input name="title" placeholder="e.g. Product Designer" required /></label>
          <div className="job-form-grid"><label>Department<input name="department" placeholder="e.g. Design" required /></label><label>Location<input name="location" placeholder="e.g. Remote" required /></label></div>
          <label>Employment type<select name="employmentType"><option>Full-time</option><option>Part-time</option><option>Contract</option><option>Internship</option></select></label>
          <label>Job description<textarea name="description" placeholder="Describe the role, responsibilities, and requirements" rows={5} required /></label>
          <div className="modal-actions"><Button type="button" variant="outline" onClick={onClose}>Cancel</Button><Button className="dashboard-primary-button" type="submit"><Plus size={15} /> Publish job post</Button></div>
        </form>
      </section>
    </div>
  )
}

function CompanyProfileSection({ profileName }: { profileName: string }) {
  const [companyName, setCompanyName] = useState("Meetora Hiring")
  const [description, setDescription] = useState("")
  const [website, setWebsite] = useState("")
  const [logoUrl, setLogoUrl] = useState("")
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    let cancelled = false
    async function loadProfile() {
      const response = await fetch(`${API_BASE_URL}/hr/company-profile`, { credentials: "include" })
      if (!response.ok) return
      const profile = await response.json() as {
        company_name: string
        company_description: string | null
        company_website: string | null
        company_logo_url: string | null
      }
      if (cancelled) return
      setCompanyName(profile.company_name)
      setDescription(profile.company_description || "")
      setWebsite(profile.company_website || "")
      setLogoUrl(profile.company_logo_url || "")
    }
    void loadProfile()
    return () => { cancelled = true }
  }, [])

  async function saveProfile(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSaving(true)
    setSaved(false)
    const response = await fetch(`${API_BASE_URL}/hr/company-profile`, {
      method: "PUT",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        company_name: companyName,
        company_description: description || null,
        company_website: website || null,
        company_logo_url: logoUrl || null,
      }),
    })
    setSaving(false)
    if (response.ok) setSaved(true)
  }

  return (
    <SectionPage eyebrow="ORGANIZATION" title="Company profile" description="Workspace details for candidates and hiring team members.">
      <Card className="dashboard-card company-profile-card">
        <CardHeader className="company-profile-header"><CardTitle>Hiring workspace</CardTitle><CardDescription>Public-facing company information</CardDescription></CardHeader>
        <CardContent className="company-profile-content">
          <dl className="company-owner-details">
            <div><dt>Workspace owner</dt><dd>{profileName}</dd></div>
            <div><dt>Application mode</dt><dd>Public job links</dd></div>
          </dl>
          <form className="company-profile-form" onSubmit={saveProfile}>
            <label>Company name<input value={companyName} onChange={(event) => setCompanyName(event.target.value)} minLength={2} maxLength={255} required /></label>
            <label>Company description<textarea value={description} onChange={(event) => setDescription(event.target.value)} maxLength={5000} rows={4} placeholder="Tell candidates about your company" /></label>
            <div className="company-profile-grid">
              <label>Website<input value={website} onChange={(event) => setWebsite(event.target.value)} type="url" maxLength={2048} placeholder="https://company.com" /></label>
              <label>Logo URL<input value={logoUrl} onChange={(event) => setLogoUrl(event.target.value)} type="url" maxLength={2048} placeholder="https://company.com/logo.png" /></label>
            </div>
            <div className="company-profile-actions">
              {saved && <span className="company-save-status">Profile saved</span>}
              <Button className="dashboard-primary-button" type="submit" disabled={saving}>{saving ? "Saving…" : "Save changes"}</Button>
            </div>
          </form>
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