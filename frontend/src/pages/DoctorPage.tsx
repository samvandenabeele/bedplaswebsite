import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { del, post, put, type DoctorVisit } from '../api'
import { Button, ErrorMessage, Field, Input, Loading, Textarea } from '../components/ui'
import { formatDate, todayIso } from '../format'
import { keys, useVisits } from '../queries'
import { useChild } from '../hooks'

export function DoctorPage() {
  const { enrollment } = useChild()
  const visits = useVisits(enrollment.id)
  const [editing, setEditing] = useState<number | 'new' | null>(null)

  if (visits.isPending) return <Loading />
  if (visits.isError) return <ErrorMessage error={visits.error} />

  return (
    <>
      {visits.data.length === 0 && editing !== 'new' && (
        <p className="text-muted mb-6">
          Nog geen doktersbezoeken. Noteer na elk bezoek kort wat er besproken werd.
        </p>
      )}
      <ul className="divide-line border-line mb-6 divide-y border-b">
        {visits.data.map((visit) =>
          editing === visit.id ? (
            <li key={visit.id} className="py-4">
              <VisitForm
                enrollmentId={enrollment.id}
                visit={visit}
                onDone={() => setEditing(null)}
              />
            </li>
          ) : (
            <li key={visit.id} className="py-4">
              <div className="flex items-baseline justify-between gap-3">
                <h2 className="font-bold">{formatDate(visit.date)}</h2>
                <Button
                  variant="quiet"
                  className="min-h-0 px-0"
                  onClick={() => setEditing(visit.id)}
                >
                  Aanpassen
                </Button>
              </div>
              <p className="mt-1 whitespace-pre-line">{visit.summary}</p>
            </li>
          ),
        )}
      </ul>
      {editing === 'new' ? (
        <VisitForm enrollmentId={enrollment.id} onDone={() => setEditing(null)} />
      ) : (
        <Button onClick={() => setEditing('new')}>Doktersbezoek toevoegen</Button>
      )}
    </>
  )
}

function VisitForm({
  enrollmentId,
  visit,
  onDone,
}: {
  enrollmentId: number
  visit?: DoctorVisit
  onDone: () => void
}) {
  const client = useQueryClient()
  const [date, setDate] = useState(visit?.date ?? todayIso())
  const [summary, setSummary] = useState(visit?.summary ?? '')
  const refresh = () => {
    client.invalidateQueries({ queryKey: keys.visits(enrollmentId) })
    onDone()
  }

  const save = useMutation({
    mutationFn: () =>
      visit
        ? put(`/doctor-visits/${visit.id}`, { date, summary })
        : post(`/enrollments/${enrollmentId}/doctor-visits`, { date, summary }),
    onSuccess: refresh,
  })
  const remove = useMutation({
    mutationFn: () => del(`/doctor-visits/${visit!.id}`),
    onSuccess: refresh,
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    save.mutate()
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-4">
      <Field label="Datum">
        {(id) => (
          <Input
            id={id}
            type="date"
            required
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className="max-w-48"
          />
        )}
      </Field>
      <Field label="Samenvatting">
        {(id) => (
          <Textarea
            id={id}
            required
            rows={5}
            value={summary}
            onChange={(e) => setSummary(e.target.value)}
          />
        )}
      </Field>
      <ErrorMessage error={save.error ?? remove.error} />
      <div className="flex flex-wrap gap-3">
        <Button type="submit" disabled={save.isPending}>
          Bezoek opslaan
        </Button>
        <Button variant="secondary" onClick={onDone}>
          Annuleren
        </Button>
        {visit && (
          <Button
            variant="danger"
            className="ml-auto"
            onClick={() => confirm('Dit doktersbezoek verwijderen?') && remove.mutate()}
          >
            Verwijderen
          </Button>
        )}
      </div>
    </form>
  )
}
