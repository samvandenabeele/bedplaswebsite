import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router'
import { CampForm } from '../components/CampForm'
import { Button, ErrorMessage, Loading, PageTitle, Sheet } from '../components/ui'
import { formatDate, todayIso } from '../format'
import { useCamps, useMe } from '../queries'
import type { Camp } from '../api'

const roleLabel = { leader: 'Vakantieverantwoordelijke', monitor: 'Monitor' }

export function CampsPage() {
  const me = useMe().data!
  const camps = useCamps()
  const navigate = useNavigate()
  const [creating, setCreating] = useState(false)

  if (camps.isPending) return <Loading />
  if (camps.isError) return <ErrorMessage error={camps.error} />

  // Most monitors work in one camp: take them straight there.
  if (camps.data.length === 1 && !me.is_admin)
    return <Navigate to={`/kampen/${camps.data[0].id}`} replace />

  const today = todayIso()
  const current = camps.data.filter((c) => c.end_date >= today)
  const past = camps.data.filter((c) => c.end_date < today)

  return (
    <>
      <PageTitle
        actions={me.is_admin && <Button onClick={() => setCreating(true)}>Nieuw kamp</Button>}
      >
        Kampen
      </PageTitle>

      {camps.data.length === 0 && (
        <p className="text-muted">
          {me.is_admin
            ? 'Er zijn nog geen kampen. Maak het eerste kamp aan.'
            : 'Je bent nog aan geen enkel kamp toegevoegd. Vraag je vakantieverantwoordelijke om je toe te voegen.'}
        </p>
      )}

      <CampList camps={current} />
      {past.length > 0 && (
        <>
          <h2 className="text-muted mt-10 mb-2 text-lg font-bold">Afgelopen kampen</h2>
          <CampList camps={past} />
        </>
      )}

      <Sheet open={creating} onClose={() => setCreating(false)} title="Nieuw kamp">
        <CampForm onSaved={(camp) => navigate(`/kampen/${camp.id}/beheer`)} />
      </Sheet>
    </>
  )
}

function CampList({ camps }: { camps: Camp[] }) {
  return (
    <ul className="divide-line border-line divide-y border-y">
      {camps.map((camp) => (
        <li key={camp.id}>
          <Link
            to={`/kampen/${camp.id}`}
            className="flex items-baseline justify-between gap-4 py-4 hover:bg-white/60"
          >
            <span>
              <span className="block text-lg font-semibold">{camp.name}</span>
              <span className="text-muted">
                {formatDate(camp.start_date)} tot {formatDate(camp.end_date)}
              </span>
            </span>
            {camp.my_role && (
              <span className="text-muted shrink-0 text-sm">{roleLabel[camp.my_role]}</span>
            )}
          </Link>
        </li>
      ))}
    </ul>
  )
}
