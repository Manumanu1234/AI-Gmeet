import { useEffect, useState, type ChangeEvent, type FormEvent } from "react"
import { ArrowLeft, BriefcaseBusiness, Check, Clock3, LoaderCircle, MapPin, Upload } from "lucide-react"
import { Button } from "./components/ui/button"

const API_BASE_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "")

type Applicant = {
  id: string
  name: string
  email: string
  phone: string
  experience: string
  resumeName: string
  appliedAt: string
}

type ApiCompanyProfile = {
  company_name: string
  company_description: string | null
  company_website: string | null
  company_logo_url: string | null
}

type ApiJobPost = {
  id: number
  public_slug: string
  title: string
  department: string
  location: string
  employment_type: string
  description: string
  status: "Open" | "Closed"
  company: ApiCompanyProfile | null
}

type JobPost = {
  id: number
  title: string
  department: string
  location: string
  employmentType: string
  description: string
  status: "Open" | "Closed"
  createdAt: string
  applicants: Applicant[]
  company: ApiCompanyProfile | null
}

export function JobApplicationPage({ jobId }: { jobId: string }) {
  const [submitted, setSubmitted] = useState(false)
  const [resumeName, setResumeName] = useState("")
  const [resumeFile, setResumeFile] = useState<File | null>(null)
  const [job, setJob] = useState<JobPost | null>(null)
  const [loading, setLoading] = useState(true)
  const [submissionError, setSubmissionError] = useState("")
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [alreadyApplied, setAlreadyApplied] = useState(false)
  const [checkingApplication, setCheckingApplication] = useState(false)

  useEffect(() => {
    let cancelled = false
    async function loadJob() {
      try {
        const response = await fetch(`${API_BASE_URL}/hr/public/jobs/${encodeURIComponent(jobId)}`)
        if (!response.ok) {
          if (!cancelled) setJob(null)
          return
        }
        const apiJob = await response.json() as ApiJobPost
        if (!cancelled) {
          setJob({
            id: apiJob.id,
            title: apiJob.title,
            department: apiJob.department,
            location: apiJob.location,
            employmentType: apiJob.employment_type,
            description: apiJob.description,
            status: apiJob.status,
            company: apiJob.company,
            createdAt: "",
            applicants: [],
          })
        }
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    void loadJob()
    return () => { cancelled = true }
  }, [jobId])

  function chooseResume(event: ChangeEvent<HTMLInputElement>) {
    const file = event.currentTarget.files?.[0] || null
    setResumeFile(file)
    setResumeName(file?.name || "")
  }

  async function checkExistingApplication(email: string, phone: string) {
    if (!email && !phone) return
    setCheckingApplication(true)
    try {
      const params = new URLSearchParams()
      if (email) params.set("email", email)
      if (phone) params.set("phone", phone)
      const response = await fetch(`${API_BASE_URL}/hr/public/jobs/${encodeURIComponent(jobId)}/applications/check?${params.toString()}`)
      if (response.ok) {
        const result = await response.json() as { applied: boolean }
        setAlreadyApplied(result.applied)
      }
    } finally {
      setCheckingApplication(false)
    }
  }

  async function submitApplication(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!job || job.status !== "Open" || isSubmitting) return

    setSubmissionError("")
    const form = new FormData(event.currentTarget)
    if (resumeFile) form.set("resume", resumeFile, resumeFile.name)

    setIsSubmitting(true)
    try {
      const response = await fetch(`${API_BASE_URL}/hr/public/jobs/${encodeURIComponent(jobId)}/applications`, {
        method: "POST",
        body: form,
      })
      if (response.ok) {
        setSubmitted(true)
        return
      }

      if (response.status === 409) {
        setAlreadyApplied(true)
        return
      }

      const result = await response.json().catch(() => null) as { detail?: Array<{ loc?: string[]; msg?: string }> | string } | null
      if (Array.isArray(result?.detail)) {
        const firstError = result.detail[0]
        const field = firstError.loc?.at(-1)?.replaceAll("_", " ")
        setSubmissionError(field ? `${field}: ${firstError.msg}` : firstError.msg || "Could not submit application")
      } else if (typeof result?.detail === "string") {
        setSubmissionError(result.detail)
      } else {
        setSubmissionError("Could not submit application")
      }
    } catch {
      setSubmissionError("Could not reach the server. Check your connection and try again.")
    } finally {
      setIsSubmitting(false)
    }
  }

  if (loading) {
    return <main className="application-page"><section className="application-shell application-not-found"><h1>Loading job post…</h1></section></main>
  }

  if (!job) {
    return (
      <main className="application-page"><section className="application-shell application-not-found"><BriefcaseBusiness size={28} /><h1>Job post not found</h1><p>This application link may be incomplete or the job post may have been removed.</p></section></main>
    )
  }

  const companyName = job.company?.company_name || "Meetora Hiring"
  const companyInitial = companyName.slice(0, 1).toUpperCase()

  return (
    <main className="application-page">
      <header className="application-header">
        <a className="application-brand" href="/">
          {job.company?.company_logo_url
            ? <img className="application-company-logo" src={job.company.company_logo_url} alt="" />
            : <span className="application-company-mark">{companyInitial}</span>}
          <span>{companyName}</span>
        </a>
      </header>
      <div className="application-shell">
        <aside className="application-job-summary">
          <button className="application-back" type="button" onClick={() => window.location.assign("/")}><ArrowLeft size={15} /> Back</button>
          <p className="dashboard-eyebrow">NOW HIRING AT {companyName}</p>
          <h1>{job.title}</h1>
          <div className="application-job-meta"><span><BriefcaseBusiness size={15} /> {job.department}</span><span><MapPin size={15} /> {job.location}</span><span>{job.employmentType}</span></div>
          {job.company?.company_description && <><h2>About {companyName}</h2><p>{job.company.company_description}</p></>}
          {job.company?.company_website && <a className="application-company-link" href={job.company.company_website} target="_blank" rel="noreferrer">Visit company website</a>}
          <h2>About the role</h2>
          <p>{job.description}</p>
        </aside>
        <section className="application-form-panel">
          {alreadyApplied ? (
            <div className="application-success"><span><Clock3 size={24} /></span><h2>You’ve already applied to this role</h2><p>Your application for the {job.title} role is already with the hiring team. You can still apply to a different role.</p></div>
          ) : submitted ? (
            <div className="application-success"><span><Check size={24} /></span><h2>Application submitted</h2><p>Thanks for applying for {job.title}. Your information has been added to the hiring workspace.</p></div>
          ) : job.status === "Closed" ? (
            <div className="application-success"><h2>This role is no longer accepting applications</h2><p>Please check back for future openings.</p></div>
          ) : (
            <>
              <p className="dashboard-eyebrow">APPLICATION</p>
              <h2>Tell us about yourself</h2>
              <form className="candidate-form" onSubmit={submitApplication}>
                <label>Full name<input name="full_name" placeholder="Your full name" autoComplete="name" minLength={2} maxLength={255} required /></label>
                <div className="candidate-form-grid">
                  <label>Email address<input name="email" type="email" placeholder="you@example.com" autoComplete="email" onBlur={(event) => void checkExistingApplication(event.currentTarget.value, (event.currentTarget.form?.elements.namedItem("phone") as HTMLInputElement)?.value || "")} required /></label>
                  <label>Phone number<input name="phone" placeholder="+1 555 000 0000" autoComplete="tel" onBlur={(event) => void checkExistingApplication((event.currentTarget.form?.elements.namedItem("email") as HTMLInputElement)?.value || "", event.currentTarget.value)} /></label>
                </div>
                <label>Experience<input name="experience" placeholder="e.g. 3 years in frontend development" minLength={2} maxLength={255} required /></label>
                <label className="candidate-resume" htmlFor="candidate-resume"><span className="upload-icon"><Upload size={18} /></span><strong>{resumeName || "Upload your resume"}</strong><small>PDF, DOC, or DOCX</small><input id="candidate-resume" name="resume" type="file" accept=".pdf,.doc,.docx" onChange={chooseResume} required /></label>
                {checkingApplication && <p className="application-form-error" role="status">Checking application status…</p>}
                {submissionError && <p className="application-form-error" role="alert">{submissionError}</p>}
                <Button className="dashboard-primary-button application-submit" type="submit" disabled={isSubmitting} aria-busy={isSubmitting}>
                  {isSubmitting && <LoaderCircle className="application-submit-spinner" size={15} aria-hidden="true" />}
                  {isSubmitting ? "Submitting application…" : "Submit application"}
                </Button>
              </form>
            </>
          )}
        </section>
      </div>
    </main>
  )
}

