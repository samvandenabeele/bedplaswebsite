import { useMutation, useQueryClient } from '@tanstack/react-query'
import { fromNumber, toNumber } from '../lib'
import { useState, type FormEvent } from 'react'
import { post, put, type Camp } from '../api'
import { Button, ErrorMessage, Field, Input, NumberInput } from './ui'

export function CampForm({ camp, onSaved }: { camp?: Camp; onSaved: (camp: Camp) => void }) {
  const client = useQueryClient()
  const [name, setName] = useState(camp?.name ?? '')
  const [start, setStart] = useState(camp?.start_date ?? '')
  const [end, setEnd] = useState(camp?.end_date ?? '')
  const [location, setLocation] = useState(camp?.location ?? '')
  const [beaker, setBeaker] = useState(fromNumber(camp?.beaker_weight_g ?? 0))

  const save = useMutation({
    mutationFn: () => {
      const body = {
        name,
        start_date: start,
        end_date: end,
        location: location || null,
        beaker_weight_g: toNumber(beaker) ?? 0,
      }
      return camp ? put<Camp>(`/camps/${camp.id}`, body) : post<Camp>('/camps', body)
    },
    onSuccess: (saved) => {
      client.invalidateQueries({ queryKey: ['camps'] })
      onSaved(saved)
    },
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    save.mutate()
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-4">
      <Field label="Naam">
        {(id) => (
          <Input
            id={id}
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Zomerkamp 2027"
          />
        )}
      </Field>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Eerste dag">
          {(id) => (
            <Input
              id={id}
              type="date"
              required
              value={start}
              onChange={(e) => setStart(e.target.value)}
            />
          )}
        </Field>
        <Field label="Laatste dag">
          {(id) => (
            <Input
              id={id}
              type="date"
              required
              min={start}
              value={end}
              onChange={(e) => setEnd(e.target.value)}
            />
          )}
        </Field>
      </div>
      <Field label="Locatie">
        {(id) => <Input id={id} value={location} onChange={(e) => setLocation(e.target.value)} />}
      </Field>
      <Field
        label="Gewicht lege maatbeker (g)"
        hint="Wordt afgetrokken van elke weging. Een wijziging geldt enkel voor nieuwe plassen."
      >
        {(id) => <NumberInput id={id} value={beaker} onChange={(e) => setBeaker(e.target.value)} />}
      </Field>
      <ErrorMessage error={save.error} />
      <Button type="submit" disabled={save.isPending}>
        {camp ? 'Kamp opslaan' : 'Kamp aanmaken'}
      </Button>
    </form>
  )
}
