import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { post, type User } from '../api'
import { Button, ErrorMessage, Field, Input, PageTitle } from '../components/ui'
import { keys } from '../queries'

export function AccountPage() {
  return (
    <div className="max-w-sm">
      <PageTitle>Wachtwoord wijzigen</PageTitle>
      <ChangePasswordForm />
    </div>
  )
}

export function ChangePasswordForm() {
  const client = useQueryClient()
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [repeat, setRepeat] = useState('')
  const mismatch = repeat !== '' && next !== repeat

  const change = useMutation({
    mutationFn: () =>
      post<User>('/auth/password', { current_password: current, new_password: next }),
    onSuccess: (user) => {
      client.setQueryData(keys.me, user)
      setCurrent('')
      setNext('')
      setRepeat('')
    },
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    if (!mismatch) change.mutate()
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-4">
      <Field label="Huidig wachtwoord">
        {(id) => (
          <Input
            id={id}
            type="password"
            autoComplete="current-password"
            required
            value={current}
            onChange={(e) => setCurrent(e.target.value)}
          />
        )}
      </Field>
      <Field label="Nieuw wachtwoord" hint="Minstens 8 tekens.">
        {(id) => (
          <Input
            id={id}
            type="password"
            autoComplete="new-password"
            required
            minLength={8}
            value={next}
            onChange={(e) => setNext(e.target.value)}
          />
        )}
      </Field>
      <Field
        label="Herhaal nieuw wachtwoord"
        error={mismatch ? 'De wachtwoorden zijn niet gelijk.' : undefined}
      >
        {(id) => (
          <Input
            id={id}
            type="password"
            autoComplete="new-password"
            required
            value={repeat}
            onChange={(e) => setRepeat(e.target.value)}
          />
        )}
      </Field>
      <ErrorMessage error={change.error} />
      {change.isSuccess && <p className="text-lagoon">Je wachtwoord is gewijzigd.</p>}
      <Button type="submit" disabled={change.isPending || mismatch}>
        Wachtwoord opslaan
      </Button>
    </form>
  )
}
