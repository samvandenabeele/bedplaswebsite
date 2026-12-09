import { createBrowserRouter, Navigate } from 'react-router'
import { Layout } from './components/Layout'
import { AccountPage } from './pages/AccountPage'
import { CampsPage } from './pages/CampsPage'
import { ChildLayout, ChildIndex } from './pages/ChildLayout'
import { ChildrenPage } from './pages/ChildrenPage'
import { DayPage } from './pages/DayPage'
import { DetailsPage } from './pages/DetailsPage'
import { DoctorPage } from './pages/DoctorPage'
import { IntakePage } from './pages/IntakePage'
import { ManageCampPage } from './pages/ManageCampPage'
import { UsersPage } from './pages/UsersPage'

export const router = createBrowserRouter([
  {
    element: <Layout />,
    children: [
      { index: true, element: <CampsPage /> },
      { path: 'account', element: <AccountPage /> },
      { path: 'gebruikers', element: <UsersPage /> },
      { path: 'kampen/:campId', element: <ChildrenPage /> },
      { path: 'kampen/:campId/beheer', element: <ManageCampPage /> },
      {
        path: 'kampen/:campId/kind/:enrollmentId',
        element: <ChildLayout />,
        children: [
          { index: true, element: <ChildIndex /> },
          { path: 'dag/:date', element: <DayPage /> },
          {
            // Charts are heavy: load them only when someone opens this tab.
            path: 'evolutie',
            lazy: async () => ({
              Component: (await import('./pages/EvolutionPage')).EvolutionPage,
            }),
          },
          { path: 'intake', element: <IntakePage /> },
          { path: 'dokter', element: <DoctorPage /> },
          { path: 'gegevens', element: <DetailsPage /> },
        ],
      },
      { path: '*', element: <Navigate to="/" replace /> },
    ],
  },
])
