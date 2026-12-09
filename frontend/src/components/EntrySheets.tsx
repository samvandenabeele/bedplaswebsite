import { useState, type FormEvent } from 'react'
import { fromNumber, toNumber } from '../lib'
import {
  del,
  post,
  put,
  type Day,
  type Drink,
  type DrinkKind,
  type Meta,
  type Night,
  type Void,
  type VoidOutcome,
} from '../api'
import { formatMl, nowTime } from '../format'
import { useDayMutation } from '../queries'
import { Button, Checkbox, Choice, ErrorMessage, Field, Input, NumberInput, YesNo } from './ui'

interface DayRef {
  enrollmentId: number
  date: string
}

function SheetActions({
  pending,
  onDelete,
  saveLabel,
}: {
  pending: boolean
  onDelete?: () => void
  saveLabel: string
}) {
  return (
    <div className="mt-2 flex gap-3">
      {onDelete && (
        <Button variant="danger" onClick={onDelete} disabled={pending}>
          Verwijderen
        </Button>
      )}
      <Button type="submit" className="flex-1" disabled={pending}>
        {saveLabel}
      </Button>
    </div>
  )
}

// --- pee ----------------------------------------------------------------------

export function VoidSheet({
  day,
  meta,
  beakerWeight,
  editing,
  suggestMorning,
  onClose,
}: {
  day: DayRef
  meta: Meta
  beakerWeight: number
  editing: Void | null
  suggestMorning: boolean
  onClose: () => void
}) {
  const [time, setTime] = useState(editing?.time.slice(0, 5) ?? nowTime())
  const [outcome, setOutcome] = useState<VoidOutcome>(editing?.outcome ?? 'toilet')
  const [measured, setMeasured] = useState(fromNumber(editing?.measured_g))
  const [morning, setMorning] = useState(editing?.is_morning ?? suggestMorning)
  const [faeces, setFaeces] = useState(editing?.faeces ?? false)
  const [note, setNote] = useState(editing?.note ?? '')

  const tare = editing?.tare_g ?? beakerWeight
  const grams = toNumber(measured)
  const volume = grams == null ? null : Math.max(grams - tare, 0)
  const accident = outcome !== 'toilet'

  const save = useDayMutation(day.enrollmentId, day.date, () => {
    const body = {
      time,
      outcome,
      measured_g: grams,
      is_morning: morning,
      faeces,
      note: note || null,
    }
    return editing
      ? put<Day>(`/voids/${editing.id}`, body)
      : post<Day>(`/enrollments/${day.enrollmentId}/days/${day.date}/voids`, body)
  })
  const remove = useDayMutation(day.enrollmentId, day.date, () => del<Day>(`/voids/${editing!.id}`))

  function submit(event: FormEvent) {
    event.preventDefault()
    save.mutate(undefined, { onSuccess: onClose })
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-5">
      <Field label="Tijdstip">
        {(id) => (
          <Input
            id={id}
            type="time"
            required
            value={time}
            onChange={(e) => setTime(e.target.value)}
          />
        )}
      </Field>

      <div className="flex flex-col gap-2">
        <span className="text-sm font-semibold">Waar ging de plas?</span>
        <Choice
          label="Waar ging de plas?"
          value={outcome}
          options={meta.void_outcomes}
          onChange={(v) => setOutcome(v ?? 'toilet')}
        />
      </div>

      <Field
        label="Gewicht op de weegschaal (g)"
        hint={
          tare > 0
            ? volume != null
              ? `${grams} g min ${tare} g beker = ${formatMl(volume)}`
              : `Weeg de beker met de plas. De lege beker (${tare} g) trekken we af.`
            : 'De weegschaal staat op nul gezet, dus 1 g is 1 ml.'
        }
      >
        {(id) => (
          <NumberInput
            id={id}
            required={!accident}
            placeholder={accident ? 'Leeg laten als er niets te wegen is' : undefined}
            value={measured}
            onChange={(e) => setMeasured(e.target.value)}
            className="text-2xl font-semibold"
            autoFocus={!editing}
          />
        )}
      </Field>

      <div>
        <Checkbox checked={morning} onChange={setMorning}>
          Ochtendplas (eerste plas na de nacht)
        </Checkbox>
        <Checkbox checked={faeces} onChange={setFaeces}>
          Ook stoelgang
        </Checkbox>
      </div>

      <Field label="Opmerking">
        {(id) => (
          <Input id={id} value={note} maxLength={255} onChange={(e) => setNote(e.target.value)} />
        )}
      </Field>

      <ErrorMessage error={save.error ?? remove.error} />
      <SheetActions
        pending={save.isPending || remove.isPending}
        saveLabel={editing ? 'Plas opslaan' : 'Plas noteren'}
        onDelete={editing ? () => remove.mutate(undefined, { onSuccess: onClose }) : undefined}
      />
    </form>
  )
}

// --- drink --------------------------------------------------------------------

const QUICK_VOLUMES = [100, 150, 200, 250, 330]

export function DrinkSheet({
  day,
  meta,
  editing,
  onClose,
}: {
  day: DayRef
  meta: Meta
  editing: Drink | null
  onClose: () => void
}) {
  const [time, setTime] = useState(editing?.time.slice(0, 5) ?? nowTime())
  const [volume, setVolume] = useState(fromNumber(editing?.volume_ml))
  const [kind, setKind] = useState<DrinkKind>(editing?.kind ?? 'water')
  const [note, setNote] = useState(editing?.note ?? '')

  const save = useDayMutation(day.enrollmentId, day.date, () => {
    const body = { time, volume_ml: toNumber(volume), kind, note: note || null }
    return editing
      ? put<Day>(`/drinks/${editing.id}`, body)
      : post<Day>(`/enrollments/${day.enrollmentId}/days/${day.date}/drinks`, body)
  })
  const remove = useDayMutation(day.enrollmentId, day.date, () =>
    del<Day>(`/drinks/${editing!.id}`),
  )

  function submit(event: FormEvent) {
    event.preventDefault()
    save.mutate(undefined, { onSuccess: onClose })
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-5">
      <Field label="Tijdstip">
        {(id) => (
          <Input
            id={id}
            type="time"
            required
            value={time}
            onChange={(e) => setTime(e.target.value)}
          />
        )}
      </Field>
      <Field label="Hoeveel (ml)">
        {(id) => (
          <>
            <NumberInput
              id={id}
              required
              min={1}
              value={volume}
              onChange={(e) => setVolume(e.target.value)}
              className="text-2xl font-semibold"
            />
            <Choice
              label="Vaste hoeveelheden"
              value={volume}
              options={QUICK_VOLUMES.map((v) => ({ value: String(v), label: `${v} ml` }))}
              onChange={(v) => setVolume(v ?? '')}
            />
          </>
        )}
      </Field>
      <div className="flex flex-col gap-2">
        <span className="text-sm font-semibold">Wat dronk het kind?</span>
        <Choice
          label="Wat dronk het kind?"
          value={kind}
          options={meta.drink_kinds}
          onChange={(v) => setKind(v ?? 'water')}
        />
      </div>
      <Field label="Opmerking">
        {(id) => (
          <Input id={id} value={note} maxLength={255} onChange={(e) => setNote(e.target.value)} />
        )}
      </Field>
      <ErrorMessage error={save.error ?? remove.error} />
      <SheetActions
        pending={save.isPending || remove.isPending}
        saveLabel={editing ? 'Drank opslaan' : 'Drank noteren'}
        onDelete={editing ? () => remove.mutate(undefined, { onSuccess: onClose }) : undefined}
      />
    </form>
  )
}

// --- night ----------------------------------------------------------------------

export function NightSheet({
  day,
  night,
  onClose,
}: {
  day: DayRef
  night: Night
  onClose: () => void
}) {
  const [alarmUsed, setAlarmUsed] = useState(night.alarm_used)
  const [alarmCount, setAlarmCount] = useState(fromNumber(night.alarm_count))
  const [wetCount, setWetCount] = useState(fromNumber(night.night_wet_count))
  const [wetDiaper, setWetDiaper] = useState(night.wet_diaper)
  const [dry, setDry] = useState(fromNumber(night.dry_diaper_g))
  const [wet, setWet] = useState(fromNumber(night.wet_diaper_g))

  const net =
    toNumber(wet) != null && toNumber(dry) != null ? toNumber(wet)! - toNumber(dry)! : null

  const save = useDayMutation(day.enrollmentId, day.date, () =>
    put<Day>(`/enrollments/${day.enrollmentId}/days/${day.date}/night`, {
      ...night,
      alarm_used: alarmUsed,
      alarm_count: toNumber(alarmCount),
      night_wet_count: toNumber(wetCount),
      wet_diaper: wetDiaper,
      dry_diaper_g: toNumber(dry),
      wet_diaper_g: toNumber(wet),
    }),
  )

  function submit(event: FormEvent) {
    event.preventDefault()
    save.mutate(undefined, { onSuccess: onClose })
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-5">
      <div className="flex flex-col gap-2">
        <span className="text-sm font-semibold">Plaswekker gebruikt?</span>
        <YesNo label="Plaswekker gebruikt?" value={alarmUsed} onChange={setAlarmUsed} />
      </div>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Plaswekker afgegaan">
          {(id) => (
            <NumberInput
              id={id}
              max={20}
              value={alarmCount}
              onChange={(e) => setAlarmCount(e.target.value)}
            />
          )}
        </Field>
        <Field label="Keer nat 's nachts">
          {(id) => (
            <NumberInput
              id={id}
              max={20}
              value={wetCount}
              onChange={(e) => setWetCount(e.target.value)}
            />
          )}
        </Field>
      </div>
      <div className="flex flex-col gap-2">
        <span className="text-sm font-semibold">Natte luier?</span>
        <YesNo label="Natte luier?" value={wetDiaper} onChange={setWetDiaper} />
      </div>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Droge luier (g)">
          {(id) => <NumberInput id={id} value={dry} onChange={(e) => setDry(e.target.value)} />}
        </Field>
        <Field label="Natte luier (g)">
          {(id) => <NumberInput id={id} value={wet} onChange={(e) => setWet(e.target.value)} />}
        </Field>
      </div>
      {net != null && <p className="text-muted -mt-2 text-sm">Netto luiergewicht: {net} g</p>}
      <ErrorMessage error={save.error} />
      <SheetActions pending={save.isPending} saveLabel="Nacht opslaan" />
    </form>
  )
}
