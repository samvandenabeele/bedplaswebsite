import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { post, type User } from '../api'
import { Wordmark } from '../components/Layout'
import { Button, Checkbox, ErrorMessage, Field, Input } from '../components/ui'
import { keys } from '../queries'

export function LoginPage() {
  const client = useQueryClient()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [remember, setRemember] = useState(true)

  const login = useMutation({
    mutationFn: () => post<User>('/auth/login', { email, password, remember }),
    onSuccess: (user) => client.setQueryData(keys.me, user),
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    login.mutate()
  }

  return (
    <main className="mx-auto flex min-h-dvh max-w-sm flex-col px-5 py-14">
      <Wordmark />
      <h1 className="mt-14 text-[2rem] leading-tight font-bold">Aanmelden</h1>
      <p className="text-muted mt-2 mb-8">
        Nog geen account? Vraag het aan de vakantieverantwoordelijke van je kamp.
      </p>
      <form onSubmit={submit} className="flex flex-col gap-4">
        <Field label="E-mailadres">
          {(id) => (
            <Input
              id={id}
              type="email"
              autoComplete="username"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          )}
        </Field>
        <Field label="Wachtwoord">
          {(id) => (
            <Input
              id={id}
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          )}
        </Field>
        <Checkbox checked={remember} onChange={setRemember}>
          Aangemeld blijven op dit toestel
        </Checkbox>
        <ErrorMessage error={login.error} />
        <Button type="submit" disabled={login.isPending}>
          {login.isPending ? 'Aanmelden…' : 'Aanmelden'}
        </Button>
      </form>
    </main>
  )
}
