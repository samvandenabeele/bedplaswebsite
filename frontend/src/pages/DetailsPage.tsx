import { useMutation, useQueryClient } from '@tanstack/react-query'
import { fromNumber, toNumber } from '../lib'
import { useState, type FormEvent } from 'react'
import { put, type Enrollment, type Participant } from '../api'
import {
  Button,
  Choice,
  ErrorMessage,
  Field,
  Input,
  NumberInput,
  SectionTitle,
  Textarea,
} from '../components/ui'
import { keys, useMe, useMeta } from '../queries'
import { useChild } from '../hooks'

export function DetailsPage() {
  const { camp, enrollment } = useChild()
  const me = useMe().data!
  const canManage = me.is_admin || camp.my_role === 'leader'

  return (
    <div className="flex max-w-lg flex-col gap-12">
      {canManage && <ParticipantForm enrollment={enrollment} />}
      <EnrollmentForm enrollment={enrollment} />
      {canManage && (
        <section>
          <SectionTitle>Exporteren</SectionTitle>
          <p className="text-muted mb-3">
            Een Excelbestand met alle gegevens van dit kind op dit kamp, voor de artsen.
          </p>
          <a
            href={`/api/enrollments/${enrollment.id}/export.xlsx`}
            className="border-line hover:border-ink/40 inline-flex min-h-11 items-center rounded-lg border bg-white px-4 font-semibold"
          >
            Excel downloaden
          </a>
        </section>
      )}
    </div>
  )
}

function ParticipantForm({ enrollment }: { enrollment: Enrollment }) {
  const client = useQueryClient()
  const sexes = useMeta().data?.sexes ?? []
  const p = enrollment.participant
  const [first, setFirst] = useState(p.first_name)
  const [last, setLast] = useState(p.last_name)
  const [birth, setBirth] = useState(p.birth_date ?? '')
  const [sex, setSex] = useState(p.sex)

  const save = useMutation({
    mutationFn: () =>
      put<Participant>(`/participants/${p.id}`, {
        first_name: first,
        last_name: last,
        birth_date: birth || null,
        sex,
      }),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: keys.enrollment(enrollment.id) })
      client.invalidateQueries({ queryKey: keys.enrollments(enrollment.camp_id) })
    },
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    save.mutate()
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-4">
      <SectionTitle>Kind</SectionTitle>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Voornaam">
          {(id) => (
            <Input id={id} required value={first} onChange={(e) => setFirst(e.target.value)} />
          )}
        </Field>
        <Field label="Naam">
          {(id) => (
            <Input id={id} required value={last} onChange={(e) => setLast(e.target.value)} />
          )}
        </Field>
      </div>
      <Field label="Geboortedatum">
        {(id) => (
          <Input
            id={id}
            type="date"
            value={birth}
            onChange={(e) => setBirth(e.target.value)}
            className="max-w-48"
          />
        )}
      </Field>
      <div className="flex flex-col gap-2">
        <span className="text-sm font-semibold">Geslacht</span>
        <Choice label="Geslacht" value={sex} options={sexes} onChange={setSex} clearable />
      </div>
      <ErrorMessage error={save.error} />
      <div className="flex items-center gap-3">
        <Button type="submit" disabled={save.isPending}>
          Kind opslaan
        </Button>
        {save.isSuccess && <span className="text-muted">Opgeslagen</span>}
      </div>
    </form>
  )
}

function EnrollmentForm({ enrollment }: { enrollment: Enrollment }) {
  const client = useQueryClient()
  const [weight, setWeight] = useState(fromNumber(enrollment.weight_kg))
  const [height, setHeight] = useState(fromNumber(enrollment.height_cm))
  const [notes, setNotes] = useState(enrollment.notes ?? '')

  const save = useMutation({
    mutationFn: () =>
      put<Enrollment>(`/enrollments/${enrollment.id}`, {
        weight_kg: toNumber(weight),
        height_cm: toNumber(height),
        notes: notes || null,
      }),
    onSuccess: (data) => client.setQueryData(keys.enrollment(enrollment.id), data),
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    save.mutate()
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-4">
      <SectionTitle>Op dit kamp</SectionTitle>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Gewicht (kg)">
          {(id) => (
            <NumberInput
              id={id}
              step="0.1"
              inputMode="decimal"
              value={weight}
              onChange={(e) => setWeight(e.target.value)}
            />
          )}
        </Field>
        <Field label="Lengte (cm)">
          {(id) => (
            <NumberInput
              id={id}
              step="0.1"
              inputMode="decimal"
              value={height}
              onChange={(e) => setHeight(e.target.value)}
            />
          )}
        </Field>
      </div>
      <Field label="Opmerkingen">
        {(id) => (
          <Textarea id={id} rows={4} value={notes} onChange={(e) => setNotes(e.target.value)} />
        )}
      </Field>
      <ErrorMessage error={save.error} />
      <div className="flex items-center gap-3">
        <Button type="submit" disabled={save.isPending}>
          Gegevens opslaan
        </Button>
        {save.isSuccess && <span className="text-muted">Opgeslagen</span>}
      </div>
    </form>
  )
}
