import { Link } from 'react-router'
import type { Enrollment } from '../api'
import { ErrorMessage, Loading, PageTitle } from '../components/ui'
import { formatDate, formatNumber, todayIso } from '../format'
import { useIds } from '../hooks'
import { useCamp, useEnrollments, useMe } from '../queries'

const FLUID_GOAL_ML = 1500

export function ChildrenPage() {
  const { campId } = useIds()
  const me = useMe().data!
  const camp = useCamp(campId)
  const enrollments = useEnrollments(campId)

  if (camp.isPending || enrollments.isPending) return <Loading />
  if (camp.isError) return <ErrorMessage error={camp.error} />
  if (enrollments.isError) return <ErrorMessage error={enrollments.error} />

  const canManage = me.is_admin || camp.data.my_role === 'leader'
  const dayIndex = camp.data.days.indexOf(todayIso())

  return (
    <>
      <PageTitle
        subtitle={
          dayIndex >= 0
            ? `Dag ${dayIndex + 1} van ${camp.data.days.length}`
            : `${formatDate(camp.data.start_date)} tot ${formatDate(camp.data.end_date)}`
        }
        actions={
          canManage && (
            <Link
              to="beheer"
              className="border-line hover:border-ink/40 inline-flex min-h-11 items-center rounded-lg border bg-white px-4 font-semibold"
            >
              Kamp beheren
            </Link>
          )
        }
      >
        {camp.data.name}
      </PageTitle>

      {enrollments.data.length === 0 ? (
        <p className="text-muted">
          Er zijn nog geen kinderen ingeschreven.
          {canManage && (
            <>
              {' '}
              <Link to="beheer" className="text-ink font-semibold underline">
                Voeg kinderen toe
              </Link>
              .
            </>
          )}
        </p>
      ) : (
        <ul className="divide-line border-line divide-y border-y">
          {enrollments.data.map((e) => (
            <ChildRow key={e.id} enrollment={e} />
          ))}
        </ul>
      )}
    </>
  )
}

function ChildRow({ enrollment }: { enrollment: Enrollment }) {
  const { participant: p, today } = enrollment
  const fluidShare = today ? Math.min(today.total_intake_ml / FLUID_GOAL_ML, 1) : 0

  return (
    <li>
      <Link to={`kind/${enrollment.id}`} className="block py-4 hover:bg-white/60">
        <span className="flex items-baseline justify-between gap-3">
          <span className="text-lg font-semibold">
            {p.first_name} {p.last_name}
          </span>
          {enrollment.age_at_camp != null && (
            <span className="text-muted">{enrollment.age_at_camp} jaar</span>
          )}
        </span>
        {today && (
          <>
            <span className="text-muted mt-1 flex flex-wrap gap-x-4 text-sm">
              <span>
                {today.void_count} {today.void_count === 1 ? 'plas' : 'plassen'}
              </span>
              {today.day_wet_count > 0 && (
                <span className="text-wet font-semibold">{today.day_wet_count} keer nat</span>
              )}
              <span>{formatNumber(today.total_intake_ml)} ml gedronken</span>
              {today.last_void_time && <span>laatste plas {today.last_void_time}</span>}
            </span>
            <span className="bg-lagoon-soft mt-2 block h-1 rounded-full" aria-hidden="true">
              <span
                className="bg-lagoon block h-full rounded-full"
                style={{ width: `${fluidShare * 100}%` }}
              />
            </span>
          </>
        )}
      </Link>
    </li>
  )
}
