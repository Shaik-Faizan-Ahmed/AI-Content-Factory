import { useCallback, useEffect, useMemo, useState } from "react"
import { useNavigate, useSearchParams } from "react-router-dom"
import Navbar from "../components/Navbar"
import {
    cancelPublication, getCalendarPublications, getProjects, getProjectTracks,
    getTrackState, reschedulePublication, schedulePublication,
} from "../services/projectService"
import "./CalendarPage.css"

const FORMATS = ["video", "social", "blog"]
const FORMAT_NAME = { video: "Video", social: "Shorts & Reels", blog: "Blog" }
const STATUS = ["all", "scheduling", "scheduled", "published", "failed", "cancelled"]
const pad = (n) => String(n).padStart(2, "0")
const dayStart = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate())
const monday = (d) => { const x = dayStart(d); x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); return x }
const plusDays = (d, n) => { const x = new Date(d); x.setDate(x.getDate() + n); return x }
const dateKey = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
const isoLocalInput = (date) => `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`
const dateLabel = (d, opts) => d.toLocaleDateString(undefined, opts)

export default function CalendarPage() {
    const navigate = useNavigate()
    const [searchParams] = useSearchParams()
    const initialProjectId = searchParams.get("project_id") || ""
    const [anchor, setAnchor] = useState(dayStart(new Date()))
    const [view, setView] = useState("week")
    const [formatFilter, setFormatFilter] = useState("all")
    const [platformFilter, setPlatformFilter] = useState("all")
    const [statusFilter, setStatusFilter] = useState("all")
    const [events, setEvents] = useState([])
    const [projects, setProjects] = useState([])
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState("")
    const [selected, setSelected] = useState(null)
    const [showCreate, setShowCreate] = useState(() => Boolean(initialProjectId))
    const [projectId, setProjectId] = useState(initialProjectId)
    const [trackOptions, setTrackOptions] = useState([])
    const [format, setFormat] = useState("")
    const [when, setWhen] = useState("")
    const [minimumDateTime, setMinimumDateTime] = useState("")
    const [rescheduleDraft, setRescheduleDraft] = useState({ id: "", value: "" })
    const [saving, setSaving] = useState(false)
    const [toast, setToast] = useState("")

    const range = useMemo(() => {
        if (view === "month") {
            const first = new Date(anchor.getFullYear(), anchor.getMonth(), 1)
            const start = monday(first)
            return { start, end: plusDays(start, 42), days: Array.from({ length: 42 }, (_, i) => plusDays(start, i)) }
        }
        if (view === "day") return { start: dayStart(anchor), end: plusDays(anchor, 1), days: [dayStart(anchor)] }
        const start = monday(anchor)
        return { start, end: plusDays(start, 7), days: Array.from({ length: 7 }, (_, i) => plusDays(start, i)) }
    }, [anchor, view])

    const load = useCallback(async (showLoading = false) => {
        if (showLoading) setLoading(true)
        try {
            const params = {
                start: range.start.toISOString(), end: range.end.toISOString(),
                format: formatFilter, platform: platformFilter, status: statusFilter,
            }
            const rows = await getCalendarPublications(params)
            setEvents(rows)
            setError("")
        } catch (e) {
            setError(e?.response?.data?.detail || "Calendar could not be loaded. Please try again.")
        } finally { setLoading(false) }
    }, [range, formatFilter, platformFilter, statusFilter])

    useEffect(() => {
        const timer = window.setTimeout(() => load(true), 0)
        return () => window.clearTimeout(timer)
    }, [load])
    useEffect(() => {
        const timer = window.setInterval(() => load(false), 60000)
        return () => window.clearInterval(timer)
    }, [load])

    const openCreate = async () => {
        setError("")
        setShowCreate(true)
        const now = new Date()
        setMinimumDateTime(isoLocalInput(new Date(now.getTime() + 60000)))
        setWhen(isoLocalInput(new Date(now.getTime() + 60 * 60 * 1000)))
    }
    const chooseProject = useCallback(async (id) => {
        setProjectId(id); setFormat(""); setTrackOptions([])
        if (!id) return
        try {
            const project = projects.find(p => (p.project_id || p.id) === id)
            const formats = typeof project?.formats === "string" ? JSON.parse(project.formats) : (project?.formats || ["video"])
            const tracks = await getProjectTracks(id)
            const rows = Array.isArray(tracks) ? tracks : (tracks.tracks || [])
            const eligible = FORMATS.filter(f => formats.includes(f)).filter(f => {
                const track = rows.find(t => t.format === f)
                const status = track?.status || (f === "video" ? project?.status : undefined)
                return ["completed", "awaiting_publish", "published"].includes(status)
            })
            const available = []
            for (const f of eligible) {
                try {
                    const state = await getTrackState(id, f)
                    const data = state?.state || state
                    if (f === "blog" ? data?.blog_content?.title : data?.video_path) available.push(f)
                } catch { /* A track without a saved output is not schedulable. */ }
            }
            setTrackOptions(available)
            if (available.length) setFormat(available[0])
        } catch { setError("Could not check this project's ready formats.") }
    }, [projects])
    useEffect(() => {
        if (!initialProjectId || projectId !== initialProjectId || !projects.length) return
        const timer = window.setTimeout(() => {
            const now = new Date()
            setMinimumDateTime(isoLocalInput(new Date(now.getTime() + 60000)))
            setWhen(isoLocalInput(new Date(now.getTime() + 60 * 60 * 1000)))
            chooseProject(initialProjectId)
        }, 0)
        return () => window.clearTimeout(timer)
    }, [initialProjectId, projectId, projects, chooseProject])
    useEffect(() => { getProjects().then(setProjects).catch(() => {}) }, [])
    const submitSchedule = async (e) => {
        e.preventDefault()
        if (!projectId || !format || !when) return
        setSaving(true); setError("")
        try {
            await schedulePublication({
                project_id: projectId, format,
                scheduled_at: new Date(when).toISOString(),
                timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC",
            })
            setShowCreate(false); setToast("Schedule submitted. Nova is sending it to the platform.")
            await load(false)
            window.setTimeout(() => setToast(""), 4500)
        } catch (e2) { setError(e2?.response?.data?.detail || "Could not schedule this publication.") }
        finally { setSaving(false) }
    }
    const move = (step) => setAnchor(d => view === "month" ? new Date(d.getFullYear(), d.getMonth() + step, 1) : plusDays(d, step * (view === "day" ? 1 : 7)))
    const title = view === "month" ? dateLabel(anchor, { month: "long", year: "numeric" }) : view === "day" ? dateLabel(anchor, { weekday: "long", month: "long", day: "numeric", year: "numeric" }) : `${dateLabel(range.start, { month: "short", day: "numeric" })} – ${dateLabel(plusDays(range.start, 6), { month: "short", day: "numeric", year: "numeric" })}`
    const eventsFor = (d) => events.filter(ev => dateKey(new Date(ev.event_at || ev.scheduled_at || ev.published_at)) === dateKey(d))
    const currentSelected = selected && events.find(e => e.id === selected.id) || selected

    const cancel = async (event) => {
        try { await cancelPublication(event.id); setSelected(null); await load(false); setToast("Scheduled publication cancelled."); window.setTimeout(() => setToast(""), 3500) }
        catch (e) { setError(e?.response?.data?.detail || "Could not cancel this schedule.") }
    }
    const reschedule = async (event, value) => {
        try {
            await reschedulePublication(event.id, { scheduled_at: new Date(value).toISOString(), timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC" })
            setSelected(null); await load(false); setToast("Publish time updated."); window.setTimeout(() => setToast(""), 3500)
        } catch (e) { setError(e?.response?.data?.detail || "Could not update this schedule.") }
    }

    return <div className="nova-calendar-page">
        <Navbar />
        <div className="calendar-shell">
            <aside className="calendar-sidebar">
                <button className="calendar-create" onClick={openCreate}><span>＋</span> Schedule content</button>
                <div className="mini-calendar-head"><strong>{dateLabel(anchor, { month: "long", year: "numeric" })}</strong><span><button onClick={() => move(-1)}>‹</button><button onClick={() => move(1)}>›</button></span></div>
                <div className="mini-calendar-grid mini-weekdays">{"SMTWTFS".split("").map((d, i) => <span key={i}>{d}</span>)}</div>
                <div className="mini-calendar-grid">{Array.from({ length: 35 }, (_, i) => {
                    const first = new Date(anchor.getFullYear(), anchor.getMonth(), 1)
                    const start = new Date(first.getFullYear(), first.getMonth(), 1 - first.getDay())
                    const date = plusDays(start, i)
                    return <button key={i} className={`${date.getMonth() !== anchor.getMonth() ? "muted" : ""} ${dateKey(date) === dateKey(anchor) ? "picked" : ""}`} onClick={() => { setAnchor(date); setView("day") }}>{date.getDate()}</button>
                })}</div>
                <div className="filter-title">FILTERS</div>
                <label className="calendar-filter">Format<select value={formatFilter} onChange={e => setFormatFilter(e.target.value)}><option value="all">All formats</option>{FORMATS.map(f => <option key={f} value={f}>{FORMAT_NAME[f]}</option>)}</select></label>
                <label className="calendar-filter">Platform<select value={platformFilter} onChange={e => setPlatformFilter(e.target.value)}><option value="all">All platforms</option><option value="youtube">YouTube</option><option value="wordpress">WordPress</option></select></label>
                <label className="calendar-filter">Status<select value={statusFilter} onChange={e => setStatusFilter(e.target.value)}>{STATUS.map(s => <option key={s} value={s}>{s === "all" ? "All statuses" : s[0].toUpperCase() + s.slice(1)}</option>)}</select></label>
                <div className="calendar-legend"><span><i className="legend-dot youtube"/>YouTube</span><span><i className="legend-dot wordpress"/>WordPress</span></div>
            </aside>
            <main className="calendar-main">
                <header className="calendar-toolbar"><div className="calendar-toolbar-left"><button className="today-button" onClick={() => setAnchor(dayStart(new Date()))}>Today</button><button className="nav-arrow" onClick={() => move(-1)}>‹</button><button className="nav-arrow" onClick={() => move(1)}>›</button><h1>{title}</h1></div><div className="calendar-view-switch">{["day", "week", "month"].map(v => <button key={v} className={view === v ? "active" : ""} onClick={() => setView(v)}>{v[0].toUpperCase() + v.slice(1)}</button>)}</div></header>
                {error && <div className="calendar-error">{error}<button onClick={() => setError("")}>×</button></div>}
                {loading ? <div className="calendar-loading">Loading your calendar…</div> : view === "month" ? <div className="month-calendar"><div className="month-weekdays">{"Sunday_Monday_Tuesday_Wednesday_Thursday_Friday_Saturday".split("_").map(d => <span key={d}>{d}</span>)}</div><div className="month-days">{range.days.map(d => <div key={dateKey(d)} className={`month-cell ${d.getMonth() !== anchor.getMonth() ? "outside" : ""} ${dateKey(d) === dateKey(new Date()) ? "is-today" : ""}`}><button className="month-date" onClick={() => { setAnchor(d); setView("day") }}>{d.getDate()}</button>{eventsFor(d).slice(0, 4).map(ev => <EventChip key={ev.id} event={ev} onClick={() => setSelected(ev)} />)}{eventsFor(d).length > 4 && <small>+{eventsFor(d).length - 4} more</small>}</div>)}</div></div> : <div className="week-calendar"><div className="week-head"><div className="time-gutter"/>{range.days.map(d => <div key={dateKey(d)} className={dateKey(d) === dateKey(new Date()) ? "today-column" : ""}><span>{dateLabel(d, { weekday: "short" }).toUpperCase()}</span><b>{d.getDate()}</b></div>)}</div><div className="week-body"><div className="time-labels">{Array.from({ length: 16 }, (_, i) => <div key={i}>{`${pad(i + 6)}:00`}</div>)}</div><div className="week-columns">{range.days.map(d => <div className="week-day-column" key={dateKey(d)}>{Array.from({ length: 16 }, (_, i) => <div key={i} className="hour-line"/>)}{eventsFor(d).map(ev => { const t = new Date(ev.event_at || ev.scheduled_at || ev.published_at); const hour = Math.max(6, Math.min(21, t.getHours() + t.getMinutes() / 60)); return <button key={ev.id} className={`timed-event ${ev.platform}`} style={{ top: `${(hour - 6) * 52 + 3}px` }} onClick={() => setSelected(ev)}><b>{pad(t.getHours())}:{pad(t.getMinutes())}</b> {ev.title || ev.project_topic}</button> })}</div>)}</div></div></div>}
            </main>
        </div>
        {toast && <div className="calendar-toast">{toast}</div>}
        {showCreate && <div className="calendar-overlay" onMouseDown={e => e.target === e.currentTarget && setShowCreate(false)}><form className="calendar-modal" onSubmit={submitSchedule}><button type="button" className="modal-close" onClick={() => setShowCreate(false)}>×</button><p className="eyebrow">PUBLISH PLANNER</p><h2>Schedule content</h2><p className="modal-copy">Choose a finished Nova output and publish it to its connected platform at a future time.</p>{error && <div className="calendar-error">{error}</div>}<label>Project<select required value={projectId} onChange={e => chooseProject(e.target.value)}><option value="">Choose a project…</option>{projects.map(p => <option key={p.project_id || p.id} value={p.project_id || p.id}>{p.topic}</option>)}</select></label>{projectId && <label>Format<select required value={format} onChange={e => setFormat(e.target.value)}><option value="">Choose a ready format…</option>{trackOptions.map(f => <option key={f} value={f}>{FORMAT_NAME[f]} · {f === "blog" ? "WordPress" : "YouTube"}</option>)}</select></label>}<label>Publish date and time<input required type="datetime-local" min={minimumDateTime} value={when} onChange={e => setWhen(e.target.value)}/></label><p className="timezone-note">Time shown in {Intl.DateTimeFormat().resolvedOptions().timeZone || "your local timezone"}. Content uploads now and the platform publishes it at this time.</p><button className="modal-submit" disabled={saving || !trackOptions.length || !format}>{saving ? "Scheduling…" : "Schedule publication"}</button></form></div>}
        {currentSelected && <div className="calendar-overlay" onMouseDown={e => e.target === e.currentTarget && setSelected(null)}><div className="calendar-modal"><button className="modal-close" onClick={() => setSelected(null)}>×</button><p className="eyebrow">{FORMAT_NAME[currentSelected.format] || currentSelected.format} · {currentSelected.platform}</p><h2>{currentSelected.title || currentSelected.project_topic}</h2><p className="modal-copy">{currentSelected.status[0].toUpperCase() + currentSelected.status.slice(1)} · {new Date(currentSelected.event_at).toLocaleString()}</p>{currentSelected.last_error && <div className="calendar-error">{currentSelected.last_error}</div>}<div className="detail-actions"><button onClick={() => navigate(`/projects/${currentSelected.project_id}`)}>Open project</button>{currentSelected.external_url && <a href={currentSelected.external_url} target="_blank" rel="noreferrer">Open on {currentSelected.platform}</a>}</div>{currentSelected.status === "scheduled" && <><label className="reschedule-label">Change publish time<input type="datetime-local" value={rescheduleDraft.id === currentSelected.id ? rescheduleDraft.value : isoLocalInput(new Date(currentSelected.scheduled_at))} onChange={e => setRescheduleDraft({ id: currentSelected.id, value: e.target.value })}/></label>{rescheduleDraft.id === currentSelected.id && rescheduleDraft.value && <button className="modal-submit" onClick={() => reschedule(currentSelected, rescheduleDraft.value)}>Save new publish time</button>}<button className="cancel-schedule" onClick={() => cancel(currentSelected)}>Cancel scheduled publication</button></>}</div></div>}
    </div>
}

function EventChip({ event, onClick }) {
    return <button className={`month-event ${event.platform} ${event.status}`} onClick={onClick} title={`${event.title} · ${event.status}`}>{event.title || event.project_topic}</button>
}
