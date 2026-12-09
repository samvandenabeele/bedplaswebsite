import { useMutation, useQueryClient } from '@tanstack/react-query'
import { searchUsers } from '../queries'
import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router'
import { del, get, post, put, type Camp, type Member, type Participant, type Role } from '../api'
import { CampForm } from '../components/CampForm'
import { NewUserForm, SearchList, TemporaryPassword } from '../components/people'
import {
  Button,
  Choice,
  ErrorMessage,
  Field,
  Input,
  Loading,
  PageTitle,
  SectionTitle,
  Select,
  Sheet,
} from '../components/ui'
import { formatDate } from '../format'
import { useIds } from '../hooks'
import { keys, useCamp, useEnrollments, useMe, useMembers, useMeta } from '../queries'

export function ManageCampPage() {
  const { campId } = useIds()
  const me = useMe().data!
  const camp = useCamp(campId)

  if (camp.isPending) return <Loading />
  if (camp.isError) return <ErrorMessage error={camp.error} />
  if (!me.is_admin && camp.data.my_role !== 'leader') {
    return <p className="text-muted">Enkel de vakantieverantwoordelijke kan dit kamp beheren.</p>
  }

  return (
    <>
      <Link
        to={`/kampen/${campId}`}
        className="text-muted hover:text-ink -ml-1 inline-flex min-h-11 items-center gap-1"
      >
        <svg viewBox="0 0 20 20" className="size-4" aria-hidden="true">
          <path d="M12 5l-5 5 5 5" fill="none" stroke="currentColor" strokeWidth="2" />
        </svg>
        {camp.data.name}
      </Link>
      <PageTitle>Kamp beheren</PageTitle>
      <div className="flex flex-col gap-14">
        <Children camp={camp.data} />
        <Team camp={camp.data} isAdmin={me.is_admin} />
        <Settings camp={camp.data} isAdmin={me.is_admin} />
      </div>
    </>
  )
}

// --- children -------------------------------------------------------------------

function Children({ camp }: { camp: Camp }) {
  const client = useQueryClient()
  const enrollments = useEnrollments(camp.id)
  const [adding, setAdding] = useState(false)

  const remove = useMutation({
    mutationFn: (id: number) => del(`/enrollments/${id}`),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.enrollments(camp.id) }),
  })

  return (
    <section>
      <SectionTitle actions={<Button onClick={() => setAdding(true)}>Kind toevoegen</Button>}>
        Kinderen
      </SectionTitle>
      {enrollments.isPending ? (
        <Loading />
      ) : enrollments.data?.length === 0 ? (
        <p className="text-muted">Nog geen kinderen ingeschreven.</p>
      ) : (
        <ul className="divide-line border-line divide-y border-y">
          {enrollments.data?.map((e) => (
            <li key={e.id} className="flex items-center justify-between gap-3 py-2">
              <span>
                {e.participant.first_name} {e.participant.last_name}
                {e.participant.birth_date && (
                  <span className="text-muted ml-2">{formatDate(e.participant.birth_date)}</span>
                )}
              </span>
              <Button
                variant="quiet"
                className="text-wet"
                onClick={() =>
                  confirm(
                    `${e.participant.first_name} uitschrijven? Alle metingen van dit kamp worden verwijderd.`,
                  ) && remove.mutate(e.id)
                }
              >
                Uitschrijven
              </Button>
            </li>
          ))}
        </ul>
      )}
      <ErrorMessage error={remove.error} />
      <Sheet open={adding} onClose={() => setAdding(false)} title="Kind toevoegen">
        {adding && <AddChild camp={camp} onDone={() => setAdding(false)} />}
      </Sheet>
    </section>
  )
}

function AddChild({ camp, onDone }: { camp: Camp; onDone: () => void }) {
  const client = useQueryClient()
  const sexes = useMeta().data?.sexes ?? []
  const enrolled = (useEnrollments(camp.id).data ?? []).map((e) => e.participant.id)
  const [first, setFirst] = useState('')
  const [last, setLast] = useState('')
  const [birth, setBirth] = useState('')
  const [sex, setSex] = useState<'boy' | 'girl' | null>(null)

  const enroll = useMutation({
    mutationFn: (body: object) => post(`/camps/${camp.id}/enrollments`, body),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: keys.enrollments(camp.id) })
      onDone()
    },
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    enroll.mutate({
      participant: { first_name: first, last_name: last, birth_date: birth || null, sex },
    })
  }

  return (
    <div className="flex flex-col gap-6">
      <SearchList<Participant>
        label="Kwam al eerder op kamp? Zoek op naam"
        queryKey="participants"
        search={(q) => get(`/participants?q=${encodeURIComponent(q)}`)}
        exclude={enrolled}
        render={(p) => (
          <>
            {p.first_name} {p.last_name}
            {p.birth_date && <span className="text-muted ml-2">{formatDate(p.birth_date)}</span>}
          </>
        )}
        onPick={(p) => enroll.mutate({ participant_id: p.id })}
      />
      <form onSubmit={submit} className="border-line flex flex-col gap-4 border-t pt-6">
        <h3 className="font-bold">Of voeg een nieuw kind toe</h3>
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
            <Input id={id} type="date" value={birth} onChange={(e) => setBirth(e.target.value)} />
          )}
        </Field>
        <div className="flex flex-col gap-2">
          <span className="text-sm font-semibold">Geslacht</span>
          <Choice label="Geslacht" value={sex} options={sexes} onChange={setSex} clearable />
        </div>
        <ErrorMessage error={enroll.error} />
        <Button type="submit" disabled={enroll.isPending}>
          Kind inschrijven
        </Button>
      </form>
    </div>
  )
}

// --- team -----------------------------------------------------------------------

const roleLabel: Record<Role, string> = { leader: 'Vakantieverantwoordelijke', monitor: 'Monitor' }

function Team({ camp, isAdmin }: { camp: Camp; isAdmin: boolean }) {
  const client = useQueryClient()
  const members = useMembers(camp.id)
  const [adding, setAdding] = useState(false)
  const [password, setPassword] = useState<{ name: string; password: string } | null>(null)
  const refresh = () => client.invalidateQueries({ queryKey: keys.members(camp.id) })

  const changeRole = useMutation({
    mutationFn: ({ userId, role }: { userId: number; role: Role }) =>
      put(`/camps/${camp.id}/members/${userId}`, { role }),
    onSuccess: refresh,
  })
  const remove = useMutation({
    mutationFn: (userId: number) => del(`/camps/${camp.id}/members/${userId}`),
    onSuccess: refresh,
  })
  const reset = useMutation({
    mutationFn: (m: Member) =>
      post<{ temporary_password: string }>(`/users/${m.user_id}/reset-password`),
    onSuccess: (data, m) => setPassword({ name: m.name, password: data.temporary_password }),
  })

  return (
    <section>
      <SectionTitle actions={<Button onClick={() => setAdding(true)}>Monitor toevoegen</Button>}>
        Team
      </SectionTitle>
      {members.isPending ? (
        <Loading />
      ) : (
        <ul className="divide-line border-line divide-y border-y">
          {members.data?.map((m) => (
            <li key={m.user_id} className="py-3">
              <div className="flex flex-wrap items-baseline justify-between gap-x-4">
                <span className="font-semibold">{m.name}</span>
                {isAdmin ? (
                  <Select
                    aria-label={`Rol van ${m.name}`}
                    value={m.role}
                    onChange={(e) =>
                      changeRole.mutate({ userId: m.user_id, role: e.target.value as Role })
                    }
                    className="w-auto"
                  >
                    <option value="monitor">Monitor</option>
                    <option value="leader">Vakantieverantwoordelijke</option>
                  </Select>
                ) : (
                  <span className="text-muted text-sm">{roleLabel[m.role]}</span>
                )}
              </div>
              <span className="text-muted text-sm">{m.email}</span>
              {(isAdmin || m.role === 'monitor') && (
                <div className="flex gap-5">
                  <Button variant="quiet" className="min-h-9 px-0" onClick={() => reset.mutate(m)}>
                    Wachtwoord resetten
                  </Button>
                  <Button
                    variant="quiet"
                    className="text-wet min-h-9 px-0"
                    onClick={() =>
                      confirm(`${m.name} uit dit kamp verwijderen?`) && remove.mutate(m.user_id)
                    }
                  >
                    Verwijderen
                  </Button>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
      <ErrorMessage error={changeRole.error ?? remove.error ?? reset.error} />

      <Sheet open={adding} onClose={() => setAdding(false)} title="Monitor toevoegen">
        {adding && (
          <AddMember
            camp={camp}
            isAdmin={isAdmin}
            exclude={(members.data ?? []).map((m) => m.user_id)}
            onAdded={refresh}
            onCreated={(name, pw) => {
              refresh()
              setAdding(false)
              setPassword({ name, password: pw })
            }}
            onDone={() => setAdding(false)}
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
    </section>
  )
}

function AddMember({
  camp,
  isAdmin,
  exclude,
  onAdded,
  onCreated,
  onDone,
}: {
  camp: Camp
  isAdmin: boolean
  exclude: number[]
  onAdded: () => void
  onCreated: (name: string, password: string) => void
  onDone: () => void
}) {
  const [role, setRole] = useState<Role>('monitor')
  const add = useMutation({
    mutationFn: (userId: number) => post(`/camps/${camp.id}/members`, { user_id: userId, role }),
    onSuccess: () => {
      onAdded()
      onDone()
    },
  })

  return (
    <div className="flex flex-col gap-6">
      {isAdmin && (
        <div className="flex flex-col gap-2">
          <span className="text-sm font-semibold">Rol in dit kamp</span>
          <Choice
            label="Rol in dit kamp"
            value={role}
            options={[
              { value: 'monitor' as const, label: 'Monitor' },
              { value: 'leader' as const, label: 'Vakantieverantwoordelijke' },
            ]}
            onChange={(v) => setRole(v ?? 'monitor')}
          />
        </div>
      )}
      <SearchList
        label="Heeft al een account? Zoek op naam of e-mail"
        queryKey="users"
        search={searchUsers}
        exclude={exclude}
        render={(u) => (
          <>
            {u.name} <span className="text-muted ml-1 text-sm">{u.email}</span>
          </>
        )}
        onPick={(u) => add.mutate(u.id)}
      />
      <ErrorMessage error={add.error} />
      <div className="border-line border-t pt-6">
        <h3 className="mb-4 font-bold">Of maak een nieuw account</h3>
        <NewUserForm
          campId={camp.id}
          role={role}
          onCreated={(user, pw) => onCreated(user.name, pw)}
        />
      </div>
    </div>
  )
}

// --- settings & export ------------------------------------------------------------

function Settings({ camp, isAdmin }: { camp: Camp; isAdmin: boolean }) {
  const client = useQueryClient()
  const navigate = useNavigate()
  const [saved, setSaved] = useState(false)
  const remove = useMutation({
    mutationFn: () => del(`/camps/${camp.id}`),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: keys.camps })
      navigate('/')
    },
  })

  return (
    <>
      <section>
        <SectionTitle>Exporteren</SectionTitle>
        <p className="text-muted mb-3">
          Een zip met per kind een Excelbestand, klaar om aan de artsen te bezorgen.
        </p>
        <a
          href={`/api/camps/${camp.id}/export.zip`}
          className="bg-ink text-paper hover:bg-ink/90 inline-flex min-h-11 items-center rounded-lg px-4 font-semibold"
        >
          Alle kinderen exporteren
        </a>
      </section>

      <section className="max-w-lg">
        <SectionTitle>Instellingen</SectionTitle>
        <CampForm camp={camp} onSaved={() => setSaved(true)} />
        {saved && <p className="text-muted mt-2">Opgeslagen</p>}
      </section>

      {isAdmin && (
        <section>
          <SectionTitle>Kamp verwijderen</SectionTitle>
          <p className="text-muted mb-3">
            Verwijdert het kamp met alle inschrijvingen en metingen. Dit kan je niet ongedaan maken.
          </p>
          <Button
            variant="danger"
            onClick={() =>
              prompt(`Typ de naam van het kamp (${camp.name}) om te bevestigen.`) === camp.name &&
              remove.mutate()
            }
          >
            Kamp verwijderen
          </Button>
          <ErrorMessage error={remove.error} />
        </section>
      )}
    </>
  )
}
