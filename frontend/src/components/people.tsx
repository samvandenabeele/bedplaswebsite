// Shared pieces for managing accounts: search, new-account form, one-time password.
import { useMutation, useQuery } from '@tanstack/react-query'
import { useDeferredValue, useState, type FormEvent, type ReactNode } from 'react'
import { post, type Role, type User } from '../api'
import { Button, Checkbox, ErrorMessage, Field, Input } from './ui'

/** A search box with results below it; results come from `search(query)`. */
export function SearchList<T extends { id: number }>({
  label,
  queryKey,
  search,
  render,
  onPick,
  exclude = [],
}: {
  label: string
  queryKey: string
  search: (q: string) => Promise<T[]>
  render: (item: T) => ReactNode
  onPick: (item: T) => void
  exclude?: number[]
}) {
  const [q, setQ] = useState('')
  const deferred = useDeferredValue(q.trim())
  const results = useQuery({
    queryKey: [queryKey, deferred],
    queryFn: () => search(deferred),
    enabled: deferred.length >= 2,
  })
  const items = (results.data ?? []).filter((item) => !exclude.includes(item.id))

  return (
    <div className="flex flex-col gap-2">
      <Field label={label}>
        {(id) => (
          <Input
            id={id}
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Typ minstens 2 letters"
          />
        )}
      </Field>
      {deferred.length >= 2 &&
        results.isSuccess &&
        (items.length === 0 ? (
          <p className="text-muted text-sm">Niemand gevonden.</p>
        ) : (
          <ul className="divide-line border-line divide-y rounded-lg border bg-white">
            {items.map((item) => (
              <li key={item.id}>
                <button
                  type="button"
                  onClick={() => onPick(item)}
                  className="hover:bg-paper block min-h-11 w-full px-3 py-2 text-left"
                >
                  {render(item)}
                </button>
              </li>
            ))}
          </ul>
        ))}
    </div>
  )
}

export function TemporaryPassword({
  name,
  password,
  onDone,
}: {
  name: string
  password: string
  onDone: () => void
}) {
  return (
    <div className="flex flex-col gap-4">
      <p>
        Geef dit tijdelijke wachtwoord aan <strong>{name}</strong>. Bij de eerste keer aanmelden
        kiest {name} een eigen wachtwoord. Je ziet dit wachtwoord maar één keer.
      </p>
      <p className="border-ink/30 rounded-lg border-2 border-dashed bg-white px-4 py-3 text-center text-2xl font-bold tracking-wide select-all">
        {password}
      </p>
      <Button onClick={onDone}>Klaar</Button>
    </div>
  )
}

export function NewUserForm({
  campId,
  role,
  allowAdmin,
  onCreated,
}: {
  campId?: number
  role?: Role
  allowAdmin?: boolean
  onCreated: (user: User, password: string) => void
}) {
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [isAdmin, setIsAdmin] = useState(false)

  const create = useMutation({
    mutationFn: () =>
      post<{ user: User; temporary_password: string }>('/users', {
        name,
        email,
        is_admin: isAdmin,
        ...(campId ? { camp_id: campId, role: role ?? 'monitor' } : {}),
      }),
    onSuccess: (data) => onCreated(data.user, data.temporary_password),
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    create.mutate()
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-4">
      <Field label="Naam">
        {(id) => <Input id={id} required value={name} onChange={(e) => setName(e.target.value)} />}
      </Field>
      <Field label="E-mailadres" hint="Hiermee meldt de persoon zich aan.">
        {(id) => (
          <Input
            id={id}
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        )}
      </Field>
      {allowAdmin && (
        <Checkbox checked={isAdmin} onChange={setIsAdmin}>
          Beheerder (toegang tot alle kampen)
        </Checkbox>
      )}
      <ErrorMessage error={create.error} />
      <Button type="submit" disabled={create.isPending}>
        Account aanmaken
      </Button>
    </form>
  )
}
