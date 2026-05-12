import { useCallback, useMemo, useState } from 'react'
import './App.css'

/** Grouped to match the assignment: policy, incident, parties, asset, other mandatory. */
const FIELD_GROUPS = [
  {
    title: 'Policy information',
    fields: [
      ['policyNumber', 'Policy number'],
      ['policyholderName', 'Policyholder name'],
      ['effectiveDates', 'Effective dates'],
    ],
  },
  {
    title: 'Incident information',
    fields: [
      ['date', 'Date'],
      ['time', 'Time'],
      ['location', 'Location'],
      ['description', 'Description'],
    ],
  },
  {
    title: 'Involved parties',
    fields: [
      ['claimant', 'Claimant'],
      ['thirdParties', 'Third parties'],
      ['contactDetails', 'Contact details'],
    ],
  },
  {
    title: 'Asset details',
    fields: [
      ['assetType', 'Asset type'],
      ['assetID', 'Asset ID'],
      ['estimatedDamage', 'Estimated damage'],
    ],
  },
  {
    title: 'Other mandatory fields',
    fields: [
      ['claimType', 'Claim type'],
      ['attachments', 'Attachments'],
      ['initialEstimate', 'Initial estimate'],
    ],
  },
]

function formatValue(key, value) {
  if (value === null || value === undefined || value === '') return '—'
  if (key === 'estimatedDamage' || key === 'initialEstimate') {
    if (typeof value === 'number') return new Intl.NumberFormat(undefined, { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }).format(value)
  }
  return String(value)
}

export default function App() {
  const [file, setFile] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  const canSubmit = useMemo(() => Boolean(file) && !busy, [file, busy])

  const onFileChange = useCallback((event) => {
    const next = event.target.files?.[0]
    setFile(next ?? null)
    setError('')
    setResult(null)
  }, [])

  const onSubmit = useCallback(
    async (event) => {
      event.preventDefault()
      if (!file) return

      setBusy(true)
      setError('')
      setResult(null)

      const body = new FormData()
      body.append('file', file)

      try {
        const response = await fetch('/api/process', {
          method: 'POST',
          body,
        })

        const payload = await response.json().catch(() => null)

        if (!response.ok) {
          const detail =
            typeof payload?.detail === 'string'
              ? payload.detail
              : Array.isArray(payload?.detail)
                ? payload.detail.map((d) => d.msg ?? JSON.stringify(d)).join('; ')
                : response.statusText
          throw new Error(detail || 'Request failed')
        }

        setResult(payload)
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Unexpected error')
      } finally {
        setBusy(false)
      }
    },
    [file],
  )

  return (
    <div className="shell">
      <header className="hero">
        <p className="eyebrow">Assessment demo</p>
        <h1>Autonomous FNOL claims agent</h1>
        <p className="lede">
          Drop in a First Notice of Loss (PDF or plain text). You will get structured key fields, a
          list of anything still required, and a recommended queue—fast-track, manual review,
          investigation, or specialist—based on your business rules.
        </p>
      </header>

      <section className="panel">
        <form className="upload-form" onSubmit={onSubmit}>
          <label className="file-field">
            <span className="file-label">FNOL document</span>
            <input
              type="file"
              accept=".pdf,.txt,application/pdf,text/plain"
              onChange={onFileChange}
              disabled={busy}
            />
          </label>

          <div className="actions">
            <button type="submit" className="primary" disabled={!canSubmit}>
              {busy ? 'Processing…' : 'Process claim'}
            </button>
          </div>
        </form>

        {error ? (
          <div className="banner error" role="alert">
            {error}
          </div>
        ) : null}

        {result ? (
          <div className="results">
            <div className="route-row">
              <div>
                <h2>Recommended route</h2>
                <p className="route-pill">{result.recommendedRoute}</p>
              </div>
              <div className="reasoning">
                <h3>Reasoning</h3>
                <p>{result.reasoning}</p>
              </div>
            </div>

            <div className="missing-block">
              <h3 className="block-title">Missing mandatory fields</h3>
              {!result.missingFields?.length ? (
                <p className="muted">None detected.</p>
              ) : (
                <div className="missing-groups">
                  {FIELD_GROUPS.map((group) => {
                    const missingInGroup = group.fields
                      .map(([key]) => key)
                      .filter((key) => result.missingFields.includes(key))
                    if (!missingInGroup.length) return null
                    return (
                      <div key={group.title} className="subgroup missing-subgroup">
                        <h4 className="subgroup-title">{group.title}</h4>
                        <ul className="chip-list">
                          {missingInGroup.map((field) => (
                            <li key={field} className="chip warn">
                              {field}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )
                  })}
                </div>
              )}
            </div>

            <div className="extracted-sections">
              <h3 className="block-title">Extracted fields</h3>
              {FIELD_GROUPS.map((group) => (
                <section key={group.title} className="subgroup field-subgroup">
                  <h4 className="subgroup-title">{group.title}</h4>
                  <dl className="field-grid">
                    {group.fields.map(([key, label]) => (
                      <div key={key} className="field-row">
                        <dt>{label}</dt>
                        <dd>{formatValue(key, result.extractedFields?.[key])}</dd>
                      </div>
                    ))}
                  </dl>
                </section>
              ))}
            </div>
          </div>
        ) : null}
      </section>
    </div>
  )
}
