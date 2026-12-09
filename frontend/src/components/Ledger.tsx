import type { Drink, Meta, Void } from '../api'
import { cx } from '../lib'
import { formatMl, formatTime } from '../format'

// The day as one timeline: drinks grow left from the time axis, pees grow right.
// Bar length is proportional to volume, so intake and output compare at a glance.

type Entry = { kind: 'void'; item: Void } | { kind: 'drink'; item: Drink }

const MIN_SCALE_ML = 400

export function Ledger({
  voids,
  drinks,
  meta,
  onSelectVoid,
  onSelectDrink,
}: {
  voids: Void[]
  drinks: Drink[]
  meta: Meta
  onSelectVoid: (v: Void) => void
  onSelectDrink: (d: Drink) => void
}) {
  const entries: Entry[] = [
    ...voids.map((item) => ({ kind: 'void' as const, item })),
    ...drinks.map((item) => ({ kind: 'drink' as const, item })),
  ].sort((a, b) => a.item.time.localeCompare(b.item.time))

  const scale = Math.max(
    MIN_SCALE_ML,
    ...voids.map((v) => v.volume_ml ?? 0),
    ...drinks.map((d) => d.volume_ml),
  )
  const outcomeLabel = Object.fromEntries(meta.void_outcomes.map((o) => [o.value, o.label]))
  const drinkLabel = Object.fromEntries(meta.drink_kinds.map((o) => [o.value, o.label]))

  if (entries.length === 0) {
    return (
      <p className="border-line text-muted border-y py-10 text-center">
        Nog niets genoteerd vandaag. Noteer de eerste plas of drank met de knoppen onderaan.
      </p>
    )
  }

  return (
    <ol className="border-line border-y py-2">
      {entries.map((entry) =>
        entry.kind === 'drink' ? (
          <li key={`d${entry.item.id}`}>
            <button
              type="button"
              onClick={() => onSelectDrink(entry.item)}
              className="grid w-full grid-cols-[1fr_3.5rem_1fr] items-center py-1.5 text-left hover:bg-white/70"
              aria-label={`${formatTime(entry.item.time)}: ${entry.item.volume_ml} ml ${drinkLabel[entry.item.kind]} gedronken`}
            >
              <span className="flex items-center justify-between gap-2 pr-1">
                <span className="text-right text-sm leading-tight">
                  <span className="font-semibold">{formatMl(entry.item.volume_ml)}</span>
                  <span className="text-muted block text-xs">{drinkLabel[entry.item.kind]}</span>
                </span>
                <Bar share={entry.item.volume_ml / scale} className="bg-lagoon" align="end" />
              </span>
              <Time value={entry.item.time} />
              <span />
            </button>
          </li>
        ) : (
          <li key={`v${entry.item.id}`}>
            <VoidRow
              item={entry.item}
              scale={scale}
              outcome={outcomeLabel[entry.item.outcome]}
              onClick={() => onSelectVoid(entry.item)}
            />
          </li>
        ),
      )}
    </ol>
  )
}

function VoidRow({
  item,
  scale,
  outcome,
  onClick,
}: {
  item: Void
  scale: number
  outcome: string
  onClick: () => void
}) {
  const accident = item.outcome !== 'toilet'
  const tags = [item.is_morning && 'ochtendplas', item.faeces && 'stoelgang'].filter(Boolean)

  return (
    <button
      type="button"
      onClick={onClick}
      className="grid w-full grid-cols-[1fr_3.5rem_1fr] items-center py-1.5 text-left hover:bg-white/70"
      aria-label={`${formatTime(item.time)}: ${accident ? outcome : 'plas'} ${item.volume_ml != null ? `${item.volume_ml} ml` : ''}`}
    >
      <span />
      <Time value={item.time} />
      <span className="flex items-center gap-2 pl-1">
        {item.volume_ml != null ? (
          <Bar
            share={item.volume_ml / scale}
            className={accident ? 'bg-wet' : 'bg-straw'}
            align="start"
          />
        ) : (
          <span className="flex w-3/5 shrink-0" aria-hidden="true">
            <span className="bg-wet size-3 rounded-full" />
          </span>
        )}
        <span className="text-sm leading-tight">
          {item.volume_ml != null && (
            <span className="font-semibold">{formatMl(item.volume_ml)}</span>
          )}
          {accident && <span className="text-wet block text-xs font-semibold">{outcome}</span>}
          {tags.length > 0 && <span className="text-muted block text-xs">{tags.join(', ')}</span>}
        </span>
      </span>
    </button>
  )
}

function Bar({
  share,
  className,
  align,
}: {
  share: number
  className: string
  align: 'start' | 'end'
}) {
  // A fixed track beside the time axis; never thinner than a sliver so small volumes stay visible.
  return (
    <span
      className={cx('flex h-5 w-3/5 shrink-0', align === 'end' ? 'justify-end' : 'justify-start')}
    >
      <span
        className={cx('h-full rounded-sm', className)}
        style={{ width: `${Math.max(share, 0.04) * 100}%` }}
      />
    </span>
  )
}

function Time({ value }: { value: string }) {
  return (
    <span className="text-muted relative text-center text-sm font-semibold">
      <span className="bg-line absolute inset-y-[-0.6rem] left-1/2 -z-10 w-px" aria-hidden="true" />
      <span className="bg-paper px-1">{formatTime(value)}</span>
    </span>
  )
}
