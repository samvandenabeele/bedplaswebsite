import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { get, put, type IntakeAnswers, type IntakeQuestion } from '../api'
import {
  Button,
  ErrorMessage,
  Field,
  Input,
  Loading,
  NumberInput,
  Select,
  YesNo,
} from '../components/ui'
import { keys, useMeta } from '../queries'
import { useChild } from '../hooks'

export function IntakePage() {
  const { enrollment } = useChild()
  const meta = useMeta()
  const intake = useQuery({
    queryKey: keys.intake(enrollment.id),
    queryFn: () => get<{ answers: IntakeAnswers }>(`/enrollments/${enrollment.id}/intake`),
  })

  if (meta.isPending || intake.isPending) return <Loading />
  if (intake.isError) return <ErrorMessage error={intake.error} />
  return (
    <IntakeForm
      enrollmentId={enrollment.id}
      sections={meta.data!.intake}
      initial={intake.data.answers}
    />
  )
}

function IntakeForm({
  enrollmentId,
  sections,
  initial,
}: {
  enrollmentId: number
  sections: { title: string; questions: IntakeQuestion[] }[]
  initial: IntakeAnswers
}) {
  const client = useQueryClient()
  const [answers, setAnswers] = useState<IntakeAnswers>(initial)
  const [dirty, setDirty] = useState(false)

  const save = useMutation({
    mutationFn: () =>
      put<{ answers: IntakeAnswers }>(`/enrollments/${enrollmentId}/intake`, { answers }),
    onSuccess: (data) => {
      client.setQueryData(keys.intake(enrollmentId), data)
      setDirty(false)
    },
  })

  function set(key: string, value: boolean | number | string | null) {
    setAnswers((current) => {
      const next = { ...current }
      if (value === null || value === '') delete next[key]
      else next[key] = value
      return next
    })
    setDirty(true)
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    save.mutate()
  }

  return (
    <form onSubmit={submit}>
      <p className="text-muted mb-8">Vul in wat je weet. Lege vragen kan je later nog aanvullen.</p>
      {sections.map((section) => (
        <fieldset key={section.title} className="mb-10">
          <legend className="mb-4 text-lg font-bold">{section.title}</legend>
          <div className="flex flex-col gap-5">
            {section.questions.map((q) => (
              <Question
                key={q.key}
                question={q}
                value={answers[q.key]}
                onChange={(v) => set(q.key, v)}
              />
            ))}
          </div>
        </fieldset>
      ))}
      <div className="border-line bg-paper/95 sticky bottom-0 -mx-4 flex items-center gap-3 border-t px-4 py-3 backdrop-blur">
        <Button type="submit" disabled={!dirty || save.isPending}>
          Intake opslaan
        </Button>
        {save.isSuccess && !dirty && <span className="text-muted">Opgeslagen</span>}
        <ErrorMessage error={save.error} />
      </div>
    </form>
  )
}

function Question({
  question: q,
  value,
  onChange,
}: {
  question: IntakeQuestion
  value: boolean | number | string | undefined
  onChange: (value: boolean | number | string | null) => void
}) {
  if (q.type === 'yesno') {
    return (
      <div className="flex flex-col gap-2">
        <span>{q.label}</span>
        <YesNo
          label={q.label}
          value={typeof value === 'boolean' ? value : null}
          onChange={onChange}
        />
      </div>
    )
  }
  return (
    <Field label={q.label}>
      {(id) =>
        q.type === 'number' ? (
          <NumberInput
            id={id}
            step="any"
            className="max-w-40"
            value={value === undefined ? '' : String(value)}
            onChange={(e) => onChange(e.target.value === '' ? null : Number(e.target.value))}
          />
        ) : q.type === 'choice' ? (
          <Select
            id={id}
            value={String(value ?? '')}
            onChange={(e) => onChange(e.target.value || null)}
          >
            <option value="">Niet ingevuld</option>
            {q.options.map((o) => (
              <option key={o}>{o}</option>
            ))}
          </Select>
        ) : (
          <Input id={id} value={String(value ?? '')} onChange={(e) => onChange(e.target.value)} />
        )
      }
    </Field>
  )
}
