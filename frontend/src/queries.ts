// Server state, via TanStack Query. One hook per resource keeps keys consistent.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  get,
  type Camp,
  type Day,
  type DoctorVisit,
  type Enrollment,
  type EvolutionDay,
  type Member,
  type Meta,
  type User,
} from './api'

export const keys = {
  me: ['me'] as const,
  meta: ['meta'] as const,
  camps: ['camps'] as const,
  camp: (id: number) => ['camps', id] as const,
  members: (campId: number) => ['camps', campId, 'members'] as const,
  enrollments: (campId: number) => ['camps', campId, 'enrollments'] as const,
  enrollment: (id: number) => ['enrollments', id] as const,
  day: (id: number, date: string) => ['enrollments', id, 'days', date] as const,
  evolution: (id: number) => ['enrollments', id, 'evolution'] as const,
  intake: (id: number) => ['enrollments', id, 'intake'] as const,
  visits: (id: number) => ['enrollments', id, 'visits'] as const,
  users: ['users'] as const,
}

export const useMe = () =>
  useQuery({ queryKey: keys.me, queryFn: () => get<User>('/auth/me'), retry: false })

export const useMeta = () =>
  useQuery({ queryKey: keys.meta, queryFn: () => get<Meta>('/meta'), staleTime: Infinity })

export const useCamps = () =>
  useQuery({ queryKey: keys.camps, queryFn: () => get<Camp[]>('/camps') })

export const useCamp = (id: number) =>
  useQuery({ queryKey: keys.camp(id), queryFn: () => get<Camp>(`/camps/${id}`) })

export const useMembers = (campId: number) =>
  useQuery({
    queryKey: keys.members(campId),
    queryFn: () => get<Member[]>(`/camps/${campId}/members`),
  })

export const useEnrollments = (campId: number) =>
  useQuery({
    queryKey: keys.enrollments(campId),
    queryFn: () => get<Enrollment[]>(`/camps/${campId}/enrollments`),
    refetchInterval: 60_000, // other monitors log too
  })

export const useEnrollment = (id: number) =>
  useQuery({ queryKey: keys.enrollment(id), queryFn: () => get<Enrollment>(`/enrollments/${id}`) })

export const useDay = (id: number, date: string) =>
  useQuery({
    queryKey: keys.day(id, date),
    queryFn: () => get<Day>(`/enrollments/${id}/days/${date}`),
  })

export const useEvolution = (id: number) =>
  useQuery({
    queryKey: keys.evolution(id),
    queryFn: () => get<EvolutionDay[]>(`/enrollments/${id}/evolution`),
  })

export const useVisits = (id: number) =>
  useQuery({
    queryKey: keys.visits(id),
    queryFn: () => get<DoctorVisit[]>(`/enrollments/${id}/doctor-visits`),
  })

/** Mutations on a day all return the recalculated day, which replaces the cache. */
export function useDayMutation<V>(
  enrollmentId: number,
  date: string,
  fn: (vars: V) => Promise<Day>,
) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: fn,
    onSuccess: (day) => {
      client.setQueryData(keys.day(enrollmentId, date), day)
      client.invalidateQueries({ queryKey: keys.evolution(enrollmentId) })
      client.invalidateQueries({ queryKey: ['camps'] })
    },
  })
}

export const searchUsers = (q: string) => get<User[]>(`/users?q=${encodeURIComponent(q)}`)
