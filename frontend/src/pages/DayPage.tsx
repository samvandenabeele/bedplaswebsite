import { useState, type ReactNode } from 'react'
import { cx } from '../lib'
import { Link, Navigate, useParams } from 'react-router'
import { put, type Day, type DayStats, type Drink, type Night, type Void } from '../api'
import { DrinkSheet, NightSheet, VoidSheet } from '../components/EntrySheets'
import { Ledger } from '../components/Ledger'
import { Button, ErrorMessage, Loading, Sheet, Textarea } from '../components/ui'
import { defaultDay, formatMl, formatShortWeekday, formatWeekday, todayIso } from '../format'
import { useDay, useDayMutation, useMeta } from '../queries'
import { useChild } from '../hooks'

type OpenSheet =
  | { type: 'void'; item: Void | null }
  | { type: 'drink'; item: Drink | null }
  | { type: 'night' }
  | null

const sheetTitles = {
  void: ['Plas noteren', 'Plas aanpassen'],
  drink: ['Drank noteren', 'Drank aanpassen'],
}

export function DayPage() {
  const { camp, enrollment } = useChild()
  const date = useParams().date!
  const meta = useMeta()
  const day = useDay(enrollment.id, date)
  const [sheet, setSheet] = useState<OpenSheet>(null)

  if (!camp.days.includes(date)) return <Navigate to={`../dag/${defaultDay(camp.days)}`} replace />

  const ref = { enrollmentId: enrollment.id, date }
  const close = () => setSheet(null)

  return (
    <>
      <DayStrip days={camp.days} current={date} />
      <h2 className="mt-5 mb-4 text-xl font-bold first-letter:uppercase">{formatWeekday(date)}</h2>

      {day.isPending || meta.isPending ? (
        <Loading />
      ) : day.isError ? (
        <ErrorMessage error={day.error} />
      ) : (
        <>
          <div className="mx-auto max-w-xl">
            <LedgerHeader stats={day.data.stats} />
            <Ledger
              voids={day.data.voids}
              drinks={day.data.drinks}
              meta={meta.data!}
              onSelectVoid={(item) => setSheet({ type: 'void', item })}
              onSelectDrink={(item) => setSheet({ type: 'drink', item })}
            />
          </div>

          <NightSummary
            night={day.data.night}
            stats={day.data.stats}
            onEdit={() => setSheet({ type: 'night' })}
          />
          <DayTotals stats={day.data.stats} />
          <Remarks key={date} day={day.data} enrollmentId={enrollment.id} />

          <div className="border-line bg-paper/95 fixed inset-x-0 bottom-0 z-30 border-t pb-[env(safe-area-inset-bottom)] backdrop-blur">
            <div className="mx-auto flex max-w-3xl gap-3 px-4 py-3">
              <Button
                variant="lagoon"
                className="flex-1"
                onClick={() => setSheet({ type: 'drink', item: null })}
              >
                Drank noteren
              </Button>
              <Button
                variant="straw"
                className="flex-1"
                onClick={() => setSheet({ type: 'void', item: null })}
              >
                Plas noteren
              </Button>
            </div>
          </div>

          <Sheet
            open={sheet?.type === 'void' || sheet?.type === 'drink'}
            onClose={close}
            title={
              sheet && sheet.type !== 'night' ? sheetTitles[sheet.type][sheet.item ? 1 : 0] : ''
            }
          >
            {sheet?.type === 'void' && (
              <VoidSheet
                day={ref}
                meta={meta.data!}
                beakerWeight={camp.beaker_weight_g}
                editing={sheet.item}
                suggestMorning={day.data.voids.length === 0}
                onClose={close}
              />
            )}
            {sheet?.type === 'drink' && (
              <DrinkSheet day={ref} meta={meta.data!} editing={sheet.item} onClose={close} />
            )}
          </Sheet>
          <Sheet open={sheet?.type === 'night'} onClose={close} title="Afgelopen nacht">
            {sheet?.type === 'night' && (
              <NightSheet day={ref} night={day.data.night} onClose={close} />
            )}
          </Sheet>
        </>
      )}
    </>
  )
}

function DayStrip({ days, current }: { days: string[]; current: string }) {
  const today = todayIso()
  return (
    <nav aria-label="Kampdagen" className="-mx-4 overflow-x-auto px-4">
      <ol className="flex gap-1.5">
        {days.map((day, i) => {
          const active = day === current
          return (
            <li key={day}>
              <Link
                to={`../dag/${day}`}
                aria-current={active ? 'date' : undefined}
                className={cx(
                  'flex w-12 flex-col items-center rounded-lg border py-1.5',
                  active
                    ? 'border-ink bg-ink text-paper'
                    : 'border-line hover:border-ink/40 bg-white',
                  day > today && !active && 'text-muted',
                )}
              >
                <span className="text-lg leading-tight font-bold">{i + 1}</span>
                <span className="text-xs">{formatShortWeekday(day)}</span>
              </Link>
            </li>
          )
        })}
      </ol>
    </nav>
  )
}

function LedgerHeader({ stats }: { stats: DayStats }) {
  return (
    <div className="grid grid-cols-[1fr_3.5rem_1fr] items-end pb-2">
      <p className="text-right">
        <span className="text-muted block text-sm">Gedronken</span>
        <span className="text-lagoon text-2xl font-bold">{formatMl(stats.total_intake_ml)}</span>
      </p>
      <span />
      <p>
        <span className="text-muted block text-sm">Geplast</span>
        <span className="text-straw-ink text-2xl font-bold">{formatMl(stats.total_voided_ml)}</span>
      </p>
    </div>
  )
}

function Stat({ label, children, note }: { label: string; children: ReactNode; note?: ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-4 py-2">
      <dt className="text-muted">{label}</dt>
      <dd className="text-right font-semibold">
        {children}
        {note && <span className="text-muted ml-2 font-normal">{note}</span>}
      </dd>
    </div>
  )
}

const pctOfEbc = (pct: number | null) => (pct == null ? undefined : `${pct}% van EBC`)
const yesNo = (value: boolean | null) => (value == null ? '–' : value ? 'Ja' : 'Nee')

function NightSummary({
  night,
  stats,
  onEdit,
}: {
  night: Night
  stats: DayStats
  onEdit: () => void
}) {
  return (
    <section className="mt-10">
      <div className="mb-1 flex items-center justify-between">
        <h2 className="text-lg font-bold">Afgelopen nacht</h2>
        <Button variant="secondary" onClick={onEdit}>
          Nacht invullen
        </Button>
      </div>
      <dl className="divide-line divide-y">
        <Stat label="Plaswekker">
          {yesNo(night.alarm_used)}
          {night.alarm_used && night.alarm_count != null && `, ${night.alarm_count} keer afgegaan`}
        </Stat>
        <Stat label="Keer nat">{night.night_wet_count ?? '–'}</Stat>
        <Stat label="Netto luiergewicht">
          {stats.net_diaper_g == null ? '–' : `${stats.net_diaper_g} g`}
        </Stat>
        <Stat label="Ochtendplas">{formatMl(stats.morning_void_ml)}</Stat>
        <Stat label="Nachtelijke diurese" note={pctOfEbc(stats.nocturnal_urine_pct_ebc)}>
          {formatMl(stats.nocturnal_urine_ml)}
        </Stat>
      </dl>
    </section>
  )
}

function DayTotals({ stats }: { stats: DayStats }) {
  return (
    <section className="mt-10">
      <h2 className="mb-1 text-lg font-bold">Overdag</h2>
      <dl className="divide-line divide-y">
        <Stat label="Grootste plas (MVV)" note={pctOfEbc(stats.max_voided_pct_ebc)}>
          {formatMl(stats.max_voided_ml)}
        </Stat>
        <Stat label="Gemiddelde plas (GVV)">{formatMl(stats.avg_voided_ml)}</Stat>
        <Stat label="Naar het toilet">{stats.void_count} keer</Stat>
        <Stat label="Urineverlies overdag">
          <span className={stats.day_wet_count > 0 ? 'text-wet' : undefined}>
            {stats.day_wet_count} keer
          </span>
        </Stat>
        <Stat label="Genoeg gedronken (meer dan 1,5 l)">{stats.enough_fluid ? 'Ja' : 'Nee'}</Stat>
        <Stat label="Verwachte blaascapaciteit (EBC)">{formatMl(stats.ebc_ml)}</Stat>
      </dl>
    </section>
  )
}

function Remarks({ day, enrollmentId }: { day: Day; enrollmentId: number }) {
  const [text, setText] = useState(day.night.remarks ?? '')
  const save = useDayMutation(enrollmentId, day.date, () =>
    put<Day>(`/enrollments/${enrollmentId}/days/${day.date}/night`, {
      ...day.night,
      remarks: text || null,
    }),
  )
  const dirty = text !== (day.night.remarks ?? '')

  return (
    <section className="mt-10">
      <h2 className="mb-2 text-lg font-bold">Opmerkingen</h2>
      <Textarea aria-label="Opmerkingen" value={text} onChange={(e) => setText(e.target.value)} />
      <ErrorMessage error={save.error} />
      <div className="mt-2 flex items-center gap-3">
        <Button
          variant="secondary"
          disabled={!dirty || save.isPending}
          onClick={() => save.mutate(undefined)}
        >
          Opmerkingen opslaan
        </Button>
        {save.isSuccess && !dirty && <span className="text-muted text-sm">Opgeslagen</span>}
      </div>
    </section>
  )
}
