import { twMerge } from 'tailwind-merge'

/** Join class names; later classes win over conflicting earlier ones (e.g. px-0 over px-4). */
export const cx = (...classes: (string | false | null | undefined)[]) =>
  twMerge(classes.filter(Boolean).join(' '))

/** Form fields hold strings; the API wants numbers or null. */
export const toNumber = (value: string): number | null =>
  value.trim() === '' ? null : Number(value)
export const fromNumber = (value: number | null | undefined): string =>
  value == null ? '' : String(value)
