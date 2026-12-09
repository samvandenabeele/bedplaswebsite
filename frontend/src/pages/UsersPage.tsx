import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Navigate } from 'react-router'
import { get, post, put, type User } from '../api'
import { NewUserForm, TemporaryPassword } from '../components/people'
import { Button, ErrorMessage, Loading, PageTitle, Sheet } from '../components/ui'
import { keys, useCamps, useMe } from '../queries'

export function UsersPage() {
  const me = useMe().data!
  const client = useQueryClient()
  const users = useQuery({
    queryKey: keys.users,
    queryFn: () => get<User[]>('/users'),
    enabled: me.is_admin,
  })
  const camps = useCamps()
  const [creating, setCreating] = useState(false)
  const [password, setPassword] = useState<{ name: string; password: string } | null>(null)

  const update = useMutation({
    mutationFn: (u: User) =>
      put<User>(`/users/${u.id}`, {
        email: u.email,
        name: u.name,
        is_admin: u.is_admin,
        active: u.active,
      }),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.users }),
  })
  const reset = useMutation({
    mutationFn: (u: User) => post<{ temporary_password: string }>(`/users/${u.id}/reset-password`),
    onSuccess: (data, u) => setPassword({ name: u.name, password: data.temporary_password }),
  })

  if (!me.is_admin) return <Navigate to="/" replace />
  if (users.isPending) return <Loading />
  if (users.isError) return <ErrorMessage error={users.error} />

  const campName = Object.fromEntries((camps.data ?? []).map((c) => [c.id, c.name]))

  return (
    <>
      <PageTitle actions={<Button onClick={() => setCreating(true)}>Nieuw account</Button>}>
        Gebruikers
      </PageTitle>
      <p className="text-muted -mt-3 mb-6">
        Wie bij welk kamp hoort, stel je in bij het kamp zelf onder Kamp beheren.
      </p>
      <ErrorMessage error={update.error ?? reset.error} />
      <ul className="divide-line border-line divide-y border-y">
        {users.data.map((u) => (
          <li key={u.id} className={u.active ? 'py-3' : 'py-3 opacity-60'}>
            <div className="flex flex-wrap items-baseline justify-between gap-x-4">
              <span className="font-semibold">
                {u.name}
                {u.is_admin && (
                  <span className="text-muted ml-2 text-sm font-normal">beheerder</span>
                )}
                {!u.active && (
                  <span className="text-wet ml-2 text-sm font-normal">uitgeschakeld</span>
                )}
              </span>
              <span className="text-muted text-sm">{u.email}</span>
            </div>
            {u.memberships.length > 0 && (
              <p className="text-muted text-sm">
                {u.memberships
                  .map(
                    (m) =>
                      `${campName[m.camp_id] ?? 'Kamp'} (${m.role === 'leader' ? 'verantwoordelijke' : 'monitor'})`,
                  )
                  .join(', ')}
              </p>
            )}
            {u.id !== me.id && (
              <div className="mt-1 flex flex-wrap gap-x-4">
                <Button variant="quiet" className="min-h-9 px-0" onClick={() => reset.mutate(u)}>
                  Wachtwoord resetten
                </Button>
                <Button
                  variant="quiet"
                  className="min-h-9 px-0"
                  onClick={() => update.mutate({ ...u, is_admin: !u.is_admin })}
                >
                  {u.is_admin ? 'Geen beheerder meer' : 'Beheerder maken'}
                </Button>
                <Button
                  variant="quiet"
                  className="min-h-9 px-0"
                  onClick={() => update.mutate({ ...u, active: !u.active })}
                >
                  {u.active ? 'Uitschakelen' : 'Inschakelen'}
                </Button>
              </div>
            )}
          </li>
        ))}
      </ul>

      <Sheet open={creating} onClose={() => setCreating(false)} title="Nieuw account">
        {creating && (
          <NewUserForm
            allowAdmin
            onCreated={(user, pw) => {
              client.invalidateQueries({ queryKey: keys.users })
              setCreating(false)
              setPassword({ name: user.name, password: pw })
            }}
          />
        )}
      </Sheet>
      <Sheet
        open={password !== null}
        onClose={() => setPassword(null)}
        title="Tijdelijk wachtwoord"
      >
        {password && <TemporaryPassword {...password} onDone={() => setPassword(null)} />}
      </Sheet>
    </>
  )
}
