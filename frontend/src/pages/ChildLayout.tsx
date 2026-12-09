import { Link, NavLink, Navigate, Outlet, useLocation } from 'react-router'
import { cx } from '../lib'
import { ErrorMessage, Loading } from '../components/ui'
import { defaultDay } from '../format'
import { useChild, useIds } from '../hooks'
import { useCamp, useEnrollment } from '../queries'

const tabs = [
  { to: 'dag', label: 'Dag' },
  { to: 'evolutie', label: 'Evolutie' },
  { to: 'intake', label: 'Intake' },
  { to: 'dokter', label: 'Doktersbezoeken' },
  { to: 'gegevens', label: 'Gegevens' },
]

export function ChildLayout() {
  const { campId, enrollmentId } = useIds()
  const camp = useCamp(campId)
  const enrollment = useEnrollment(enrollmentId)
  const { pathname } = useLocation()

  if (camp.isPending || enrollment.isPending) return <Loading />
  if (camp.isError) return <ErrorMessage error={camp.error} />
  if (enrollment.isError) return <ErrorMessage error={enrollment.error} />

  const { participant: p, age_at_camp } = enrollment.data
  const firstDay = defaultDay(camp.data.days)

  return (
    <>
      <Link
        to={`/kampen/${campId}`}
        className="text-muted hover:text-ink -ml-1 inline-flex min-h-11 items-center gap-1"
      >
        <svg viewBox="0 0 20 20" className="size-4" aria-hidden="true">
          <path d="M12 5l-5 5 5 5" fill="none" stroke="currentColor" strokeWidth="2" />
        </svg>
        Alle kinderen
      </Link>
      <h1 className="mt-1 text-[1.75rem] leading-tight font-bold">
        {p.first_name} {p.last_name}
        {age_at_camp != null && (
          <span className="text-muted ml-3 text-lg font-normal">{age_at_camp} jaar</span>
        )}
      </h1>

      <nav className="border-line -mx-4 mt-4 mb-6 overflow-x-auto border-b px-4">
        <ul className="flex gap-6">
          {tabs.map((tab) => (
            <li key={tab.to}>
              <NavLink
                to={tab.to === 'dag' ? `dag/${firstDay}` : tab.to}
                className={({ isActive }) =>
                  cx(
                    '-mb-px block border-b-2 py-3 whitespace-nowrap',
                    isActive || (tab.to === 'dag' && pathname.includes('/dag/'))
                      ? 'border-ink font-semibold'
                      : 'text-muted hover:text-ink border-transparent',
                  )
                }
              >
                {tab.label}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>

      <Outlet context={{ camp: camp.data, enrollment: enrollment.data }} />
    </>
  )
}

export function ChildIndex() {
  const { camp } = useChild()
  return <Navigate to={`dag/${defaultDay(camp.days)}`} replace />
}
