import { Dialog, DialogPanel, DialogTitle } from '@headlessui/react'
import type {
  ButtonHTMLAttributes,
  InputHTMLAttributes,
  ReactNode,
  SelectHTMLAttributes,
} from 'react'
import { useId } from 'react'
import { ApiError } from '../api'
import { cx } from '../lib'

type ButtonVariant = 'primary' | 'secondary' | 'quiet' | 'danger' | 'straw' | 'lagoon'

const buttonStyles: Record<ButtonVariant, string> = {
  primary: 'bg-ink text-paper hover:bg-ink/90',
  secondary: 'border border-line bg-white text-ink hover:border-ink/40',
  quiet: 'text-ink underline-offset-4 hover:underline',
  danger: 'border border-wet/30 bg-white text-wet hover:bg-wet-soft',
  straw: 'bg-straw text-ink hover:brightness-105',
  lagoon: 'bg-lagoon text-white hover:brightness-110',
}

export function Button({
  variant = 'primary',
  className,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: ButtonVariant }) {
  return (
    <button
      type="button"
      className={cx(
        'inline-flex min-h-11 items-center justify-center gap-2 rounded-lg px-4 font-semibold disabled:opacity-50',
        variant !== 'quiet' && 'transition-colors',
        buttonStyles[variant],
        className,
      )}
      {...props}
    />
  )
}

export function Field({
  label,
  hint,
  error,
  children,
  className,
}: {
  label: string
  hint?: ReactNode
  error?: string
  children: (id: string) => ReactNode
  className?: string
}) {
  const id = useId()
  return (
    <div className={cx('flex flex-col gap-1', className)}>
      <label htmlFor={id} className="text-sm font-semibold">
        {label}
      </label>
      {children(id)}
      {hint && !error && <p className="text-muted text-sm">{hint}</p>}
      {error && <p className="text-wet text-sm">{error}</p>}
    </div>
  )
}

const control =
  'min-h-11 w-full rounded-lg border border-line bg-white px-3 text-base text-ink placeholder:text-muted/70 focus:border-ink focus:outline-none'

export function Input({ className, ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={cx(control, className)} {...props} />
}

export function NumberInput(props: Omit<InputHTMLAttributes<HTMLInputElement>, 'type'>) {
  return <Input type="number" inputMode="numeric" min={0} {...props} />
}

export function Select({ className, ...props }: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select className={cx(control, 'pr-8', className)} {...props} />
}

export function Textarea(props: React.TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea rows={3} className={cx(control, 'py-2')} {...props} />
}

/** A row of mutually exclusive choices; tapping the active one clears it when allowed. */
export function Choice<T extends string | boolean>({
  value,
  options,
  onChange,
  clearable = false,
  label,
}: {
  value: T | null
  options: { value: T; label: string }[]
  onChange: (value: T | null) => void
  clearable?: boolean
  label: string
}) {
  return (
    <div role="radiogroup" aria-label={label} className="flex flex-wrap gap-2">
      {options.map((option) => {
        const active = option.value === value
        return (
          <button
            key={String(option.value)}
            type="button"
            role="radio"
            aria-checked={active}
            onClick={() => onChange(active && clearable ? null : option.value)}
            className={cx(
              'min-h-11 rounded-lg border px-3.5 text-sm font-semibold',
              active ? 'border-ink bg-ink text-paper' : 'border-line hover:border-ink/40 bg-white',
            )}
          >
            {option.label}
          </button>
        )
      })}
    </div>
  )
}

const yesNo = [
  { value: true, label: 'Ja' },
  { value: false, label: 'Nee' },
]

export function YesNo({
  value,
  onChange,
  label,
}: {
  value: boolean | null
  onChange: (value: boolean | null) => void
  label: string
}) {
  return <Choice value={value} options={yesNo} onChange={onChange} clearable label={label} />
}

export function Checkbox({
  checked,
  onChange,
  children,
}: {
  checked: boolean
  onChange: (checked: boolean) => void
  children: ReactNode
}) {
  return (
    <label className="flex min-h-11 cursor-pointer items-center gap-3">
      <input
        type="checkbox"
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
        className="accent-ink size-5"
      />
      <span>{children}</span>
    </label>
  )
}

/** Bottom sheet on phones, centred panel on larger screens. */
export function Sheet({
  open,
  onClose,
  title,
  children,
}: {
  open: boolean
  onClose: () => void
  title: string
  children: ReactNode
}) {
  return (
    <Dialog open={open} onClose={onClose} className="relative z-50">
      <div className="bg-ink/30 fixed inset-0" aria-hidden="true" />
      <div className="fixed inset-0 flex items-end justify-center sm:items-center sm:p-6">
        <DialogPanel
          transition
          className="bg-paper max-h-[92dvh] w-full overflow-y-auto rounded-t-2xl px-5 pt-5 pb-[max(1.25rem,env(safe-area-inset-bottom))] shadow-[0_-8px_40px_rgb(23_50_77/0.18)] transition duration-200 ease-out data-closed:translate-y-8 data-closed:opacity-0 sm:max-w-lg sm:rounded-2xl"
        >
          <div className="mb-4 flex items-start justify-between gap-4">
            <DialogTitle className="text-xl font-bold">{title}</DialogTitle>
            <button
              type="button"
              onClick={onClose}
              className="text-muted hover:text-ink -m-2 rounded-lg p-2"
              aria-label="Sluiten"
            >
              <svg viewBox="0 0 20 20" className="size-5" aria-hidden="true">
                <path
                  d="M5 5l10 10M15 5L5 15"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                />
              </svg>
            </button>
          </div>
          {children}
        </DialogPanel>
      </div>
    </Dialog>
  )
}

export function ErrorMessage({ error }: { error: unknown }) {
  if (!error) return null
  const message =
    error instanceof ApiError ? error.message : 'Er ging iets mis. Probeer het opnieuw.'
  return (
    <p role="alert" className="bg-wet-soft text-wet rounded-lg px-3 py-2 text-sm">
      {message}
    </p>
  )
}

export function Loading() {
  return <p className="text-muted py-10 text-center">Laden…</p>
}

export function PageTitle({
  children,
  subtitle,
  actions,
}: {
  children: ReactNode
  subtitle?: ReactNode
  actions?: ReactNode
}) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-[1.75rem] leading-tight font-bold">{children}</h1>
        {subtitle && <p className="text-muted mt-1">{subtitle}</p>}
      </div>
      {actions && <div className="flex gap-2">{actions}</div>}
    </div>
  )
}

export function SectionTitle({ children, actions }: { children: ReactNode; actions?: ReactNode }) {
  return (
    <div className="mb-3 flex items-center justify-between gap-3">
      <h2 className="text-lg font-bold">{children}</h2>
      {actions}
    </div>
  )
}
