// Thin wrapper around fetch for the Flask API, plus the shapes it returns.

export type Role = 'monitor' | 'leader'
export type CampRole = Role | null

export interface Membership {
  camp_id: number
  role: Role
}

export interface User {
  id: number
  email: string
  name: string
  is_admin: boolean
  active: boolean
  must_change_password: boolean
  memberships: Membership[]
}

export interface UserBrief {
  id: number
  email: string
  name: string
}

export interface Camp {
  id: number
  name: string
  start_date: string
  end_date: string
  location: string | null
  beaker_weight_g: number
  days: string[]
  my_role: CampRole
}

export interface Member {
  user_id: number
  name: string
  email: string
  role: Role
}

export interface Participant {
  id: number
  first_name: string
  last_name: string
  birth_date: string | null
  sex: 'boy' | 'girl' | null
}

export interface Enrollment {
  id: number
  camp_id: number
  participant: Participant
  weight_kg: number | null
  height_cm: number | null
  notes: string | null
  age_at_camp: number | null
  today?: {
    void_count: number
    day_wet_count: number
    total_intake_ml: number
    last_void_time: string | null
  } | null
}

export type VoidOutcome =
  | 'toilet'
  | 'drops'
  | 'spot'
  | 'underwear_wet'
  | 'outerwear_wet'
  | 'socks_wet'
  | 'outerwear_socks_wet'

export type DrinkKind = 'water' | 'good' | 'sparkling' | 'milk' | 'coffee_tea' | 'other'

export interface Void {
  id: number
  time: string
  measured_g: number | null
  tare_g: number
  volume_ml: number | null
  outcome: VoidOutcome
  faeces: boolean
  is_morning: boolean
  note: string | null
}

export interface Drink {
  id: number
  time: string
  volume_ml: number
  kind: DrinkKind
  note: string | null
}

export interface Night {
  alarm_used: boolean | null
  alarm_count: number | null
  night_wet_count: number | null
  wet_diaper: boolean | null
  dry_diaper_g: number | null
  wet_diaper_g: number | null
  remarks: string | null
}

export interface DayStats {
  void_count: number
  total_voided_ml: number
  max_voided_ml: number | null
  avg_voided_ml: number | null
  day_wet_count: number
  wet_pants: boolean
  morning_void_ml: number | null
  net_diaper_g: number | null
  nocturnal_urine_ml: number | null
  total_intake_ml: number
  enough_fluid: boolean
  ebc_ml: number | null
  max_voided_pct_ebc: number | null
  nocturnal_urine_pct_ebc: number | null
}

export interface Day {
  date: string
  day_number: number
  night: Night
  voids: Void[]
  drinks: Drink[]
  stats: DayStats
}

export interface EvolutionDay extends DayStats {
  date: string
  day_number: number
  has_data: boolean
}

export interface DoctorVisit {
  id: number
  date: string
  summary: string
}

export interface Option<T extends string = string> {
  value: T
  label: string
}

export interface IntakeQuestion {
  key: string
  label: string
  type: 'yesno' | 'number' | 'text' | 'choice'
  options: string[]
}

export interface Meta {
  roles: Option<Role>[]
  sexes: Option<'boy' | 'girl'>[]
  void_outcomes: Option<VoidOutcome>[]
  drink_kinds: Option<DrinkKind>[]
  intake: { title: string; questions: IntakeQuestion[] }[]
}

export type IntakeAnswers = Record<string, boolean | number | string>

export class ApiError extends Error {
  status: number
  fields: Record<string, string>

  constructor(status: number, message: string, fields: Record<string, string> = {}) {
    super(message)
    this.status = status
    this.fields = fields
  }
}

type Method = 'GET' | 'POST' | 'PUT' | 'DELETE'

export async function api<T>(path: string, method: Method = 'GET', body?: unknown): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    credentials: 'same-origin',
    headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (response.status === 204) return undefined as T
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new ApiError(
      response.status,
      data.error ?? 'Er ging iets mis. Probeer het opnieuw.',
      data.fields ?? {},
    )
  }
  return data as T
}

export const get = <T>(path: string) => api<T>(path)
export const post = <T>(path: string, body?: unknown) => api<T>(path, 'POST', body ?? {})
export const put = <T>(path: string, body: unknown) => api<T>(path, 'PUT', body)
export const del = <T = void>(path: string) => api<T>(path, 'DELETE')
