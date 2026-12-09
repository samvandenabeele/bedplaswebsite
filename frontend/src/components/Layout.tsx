import { Menu, MenuButton, MenuItem, MenuItems } from '@headlessui/react'
import { useQueryClient } from '@tanstack/react-query'
import { Link, Outlet, useNavigate } from 'react-router'
import { ApiError, post } from '../api'
import { ChangePasswordForm } from '../pages/AccountPage'
import { LoginPage } from '../pages/LoginPage'
import { useMe } from '../queries'
import { Loading } from './ui'

export function Layout() {
  const me = useMe()

  if (me.isPending) return <Loading />
  if (me.error instanceof ApiError && me.error.status === 401) return <LoginPage />
  if (me.isError)
    return <p className="text-wet p-6">De server is niet bereikbaar. Probeer het straks opnieuw.</p>

  if (me.data.must_change_password) {
    return (
      <main className="mx-auto max-w-sm px-5 py-14">
        <Wordmark />
        <h1 className="mt-10 mb-2 text-2xl font-bold">Kies een eigen wachtwoord</h1>
        <p className="text-muted mb-6">
          Je meldde je aan met een tijdelijk wachtwoord. Kies er nu een dat alleen jij kent.
        </p>
        <ChangePasswordForm />
      </main>
    )
  }

  return (
    <>
      <header className="border-line border-b">
        <div className="mx-auto flex h-14 max-w-3xl items-center justify-between px-4">
          <Link to="/" className="rounded-lg">
            <Wordmark />
          </Link>
          <UserMenu name={me.data.name} isAdmin={me.data.is_admin} />
        </div>
      </header>
      <main className="mx-auto max-w-3xl px-4 pt-6 pb-24">
        <Outlet />
      </main>
    </>
  )
}

export function Wordmark() {
  return (
    <span className="flex items-center gap-2 text-lg font-bold">
      <svg viewBox="0 0 32 32" className="size-6" aria-hidden="true">
        <path
          d="M8 4h16l-2 24H10z"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.5"
          strokeLinejoin="round"
        />
        <path d="M9.6 16h12.8l-1 12H10.6z" className="fill-straw" />
      </svg>
      Plasdagboek
    </span>
  )
}

function UserMenu({ name, isAdmin }: { name: string; isAdmin: boolean }) {
  const client = useQueryClient()
  const navigate = useNavigate()

  async function logout() {
    await post('/auth/logout')
    client.clear()
    navigate('/')
  }

  const item = 'block w-full rounded-md px-3 py-2.5 text-left data-focus:bg-paper'
  return (
    <Menu>
      <MenuButton className="flex min-h-11 items-center gap-1 rounded-lg px-2 font-semibold">
        {name}
        <svg viewBox="0 0 20 20" className="size-4" aria-hidden="true">
          <path d="M5 8l5 5 5-5" fill="none" stroke="currentColor" strokeWidth="2" />
        </svg>
      </MenuButton>
      <MenuItems
        anchor="bottom end"
        className="border-line z-40 mt-1 w-56 rounded-xl border bg-white p-1 focus:outline-none"
      >
        <MenuItem>
          <Link to="/account" className={item}>
            Wachtwoord wijzigen
          </Link>
        </MenuItem>
        {isAdmin && (
          <MenuItem>
            <Link to="/gebruikers" className={item}>
              Gebruikers beheren
            </Link>
          </MenuItem>
        )}
        <MenuItem>
          <button type="button" onClick={logout} className={item}>
            Afmelden
          </button>
        </MenuItem>
      </MenuItems>
    </Menu>
  )
}
