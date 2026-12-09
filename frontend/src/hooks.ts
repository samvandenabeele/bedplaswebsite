import { useOutletContext, useParams } from 'react-router'
import type { Camp, Enrollment } from './api'

/** Numeric route params, e.g. const { campId } = useIds() */
export function useIds() {
  const params = useParams()
  return {
    campId: Number(params.campId),
    enrollmentId: Number(params.enrollmentId),
  }
}

/** The camp and child of the current child page (provided by ChildLayout). */
export const useChild = () => useOutletContext<{ camp: Camp; enrollment: Enrollment }>()
