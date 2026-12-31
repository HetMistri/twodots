import { lazy, Suspense } from 'react'
import type { ReactElement } from 'react'
import { createBrowserRouter, Link, RouterProvider, useRouteError } from 'react-router-dom'
import { RequireAuth } from './guards'
import { PublicLayout } from '../layouts/PublicLayout'
import { AuthLayout } from '../layouts/AuthLayout'
import { AppShellLayout } from '../layouts/AppShell'
import { LoadingState } from '../components/ui/StateViews'
import { Button } from '../components/ui/Button'

const Landing = lazy(() => import('../pages/public/Landing'))
const Login = lazy(() => import('../pages/public/Login'))
const RegisterChooser = lazy(() => import('../pages/public/RegisterChooser'))
const EmployeeRegister = lazy(() => import('../pages/public/EmployeeRegister'))
const EmployerRegister = lazy(() => import('../pages/public/EmployerRegister'))
const OtpVerify = lazy(() => import('../pages/public/OtpVerify'))
const ForgotPassword = lazy(() => import('../pages/public/ForgotPassword'))
const ResetPassword = lazy(() => import('../pages/public/ResetPassword'))
const SubadminInviteAccept = lazy(() => import('../pages/public/SubadminInviteAccept'))
const Terms = lazy(() => import('../pages/public/Terms'))
const Privacy = lazy(() => import('../pages/public/Privacy'))
const NotFound = lazy(() => import('../pages/shared/NotFound'))
const SessionExpired = lazy(() => import('../pages/shared/SessionExpired'))
const Forbidden = lazy(() => import('../pages/shared/Forbidden'))

const EmpDashboard = lazy(() => import('../pages/employee/Dashboard'))
const EmpProfile = lazy(() => import('../pages/employee/Profile'))
const EmpUploadCv = lazy(() => import('../pages/employee/UploadCv'))
const EmpReview = lazy(() => import('../pages/employee/ReviewConfirm'))
const EmpCvVersions = lazy(() => import('../pages/employee/CvVersions'))
const EmpPreferences = lazy(() => import('../pages/employee/Preferences'))
const EmpSupport = lazy(() => import('../pages/employee/Support'))
const EmpSettings = lazy(() => import('../pages/employee/Settings'))

const ErDashboard = lazy(() => import('../pages/employer/Dashboard'))
const ErSearch = lazy(() => import('../pages/employer/Search'))
const ErPreview = lazy(() => import('../pages/employer/CandidatePreview'))
const ErFull = lazy(() => import('../pages/employer/CandidateFull'))
const ErCart = lazy(() => import('../pages/employer/Cart'))
const ErCheckout = lazy(() => import('../pages/employer/Checkout'))
const ErPurchases = lazy(() => import('../pages/employer/Purchases'))
const ErOrders = lazy(() => import('../pages/employer/Orders'))
const ErOrderDetail = lazy(() => import('../pages/employer/OrderDetail'))
const ErDownloads = lazy(() => import('../pages/employer/Downloads'))
const ErCompany = lazy(() => import('../pages/employer/Company'))
const ErSupport = lazy(() => import('../pages/employer/Support'))
const ErSettings = lazy(() => import('../pages/employer/Settings'))

const AdDashboard = lazy(() => import('../pages/admin/Dashboard'))
const AdUsers = lazy(() => import('../pages/admin/Users'))
const AdSubadmins = lazy(() => import('../pages/admin/Subadmins'))
const AdCategories = lazy(() => import('../pages/admin/Categories'))
const AdPrices = lazy(() => import('../pages/admin/Prices'))
const AdOrders = lazy(() => import('../pages/admin/Orders'))
const AdTickets = lazy(() => import('../pages/admin/Tickets'))
const AdAudit = lazy(() => import('../pages/admin/Audit'))
const AdSettings = lazy(() => import('../pages/admin/Settings'))
const AdGroups = lazy(() => import('../pages/admin/Groups'))
const AdEmployers = lazy(() => import('../pages/admin/Employers'))
const AdEmployees = lazy(() => import('../pages/admin/Employees'))
const AdPurchases = lazy(() => import('../pages/admin/Purchases'))
const AdPayments = lazy(() => import('../pages/admin/Payments'))
const AdDownloads = lazy(() => import('../pages/admin/Downloads'))
const AdRefunds = lazy(() => import('../pages/admin/Refunds'))
const AdAccess = lazy(() => import('../pages/admin/Access'))

const TicketsMine = lazy(() => import('../pages/tickets/Mine'))
const TicketsThread = lazy(() => import('../pages/tickets/Thread'))

const wrap = (el: ReactElement) => <Suspense fallback={<LoadingState />}>{el}</Suspense>

export function RootError() {
  const error = useRouteError()
  const message =
    error instanceof Error ? error.message : 'Something went wrong while loading this page.'
  return (
    <div className="page">
      <div className="empty" role="alert">
        <div className="eic" aria-hidden="true">
          !
        </div>
        <h1>Something went wrong</h1>
        <p className="mut" style={{ marginTop: 8 }}>
          {message}
        </p>
        <p className="row" style={{ justifyContent: 'center', marginTop: 16 }}>
          <Button variant="secondary" onClick={() => window.location.reload()}>
            Reload page
          </Button>
          <Link to="/" className="btn pri">
            Go home
          </Link>
        </p>
      </div>
    </div>
  )
}

const router = createBrowserRouter([
  {
    element: <PublicLayout fluid />,
    errorElement: <RootError />,
    children: [{ index: true, element: wrap(<Landing />) }],
  },
  {
    element: <PublicLayout />,
    errorElement: <RootError />,
    children: [
      { path: '/terms', element: wrap(<Terms />) },
      { path: '/privacy', element: wrap(<Privacy />) },
    ],
  },
  {
    element: <AuthLayout />,
    errorElement: <RootError />,
    children: [
      { path: '/login', element: wrap(<Login />) },
      { path: '/register', element: wrap(<RegisterChooser />) },
      { path: '/register/employee', element: wrap(<EmployeeRegister />) },
      { path: '/register/employer', element: wrap(<EmployerRegister />) },
      { path: '/otp-verify', element: wrap(<OtpVerify />) },
      { path: '/forgot-password', element: wrap(<ForgotPassword />) },
      { path: '/reset-password', element: wrap(<ResetPassword />) },
      { path: '/subadmin-invite', element: wrap(<SubadminInviteAccept />) },
    ],
  },
  {
    element: <RequireAuth />,
    errorElement: <RootError />,
    children: [
      {
        element: <AppShellLayout />,
        children: [
          {
            path: '/employee',
            element: <RequireAuth role="employee" />,
            children: [
              { index: true, element: wrap(<EmpDashboard />) },
              { path: 'profile', element: wrap(<EmpProfile />) },
              { path: 'upload-cv', element: wrap(<EmpUploadCv />) },
              { path: 'review-confirm', element: wrap(<EmpReview />) },
              { path: 'cv-versions', element: wrap(<EmpCvVersions />) },
              { path: 'preferences', element: wrap(<EmpPreferences />) },
              { path: 'support', element: wrap(<EmpSupport />) },
              { path: 'settings', element: wrap(<EmpSettings />) },
            ],
          },
          {
            path: '/employer',
            element: <RequireAuth role="employer" />,
            children: [
              { index: true, element: wrap(<ErDashboard />) },
              { path: 'search', element: wrap(<ErSearch />) },
              { path: 'candidates/:id/preview', element: wrap(<ErPreview />) },
              { path: 'candidates/:id', element: wrap(<ErFull />) },
              { path: 'cart', element: wrap(<ErCart />) },
              { path: 'checkout', element: wrap(<ErCheckout />) },
              { path: 'purchases', element: wrap(<ErPurchases />) },
              { path: 'orders', element: wrap(<ErOrders />) },
              { path: 'orders/:id', element: wrap(<ErOrderDetail />) },
              { path: 'downloads', element: wrap(<ErDownloads />) },
              { path: 'company', element: wrap(<ErCompany />) },
              { path: 'support', element: wrap(<ErSupport />) },
              { path: 'settings', element: wrap(<ErSettings />) },
            ],
          },
          {
            path: '/admin',
            element: <RequireAuth role={['subadmin', 'superadmin']} />,
            children: [
              { index: true, element: wrap(<AdDashboard />) },
              { path: 'dashboard', element: wrap(<AdDashboard />) },
              { path: 'users', element: wrap(<AdUsers />) },
              { path: 'users/:id', element: wrap(<AdUsers />) },
              { path: 'subadmins', element: wrap(<AdSubadmins />) },
              { path: 'groups', element: wrap(<AdGroups />) },
              { path: 'categories', element: wrap(<AdCategories />) },
              { path: 'skills', element: wrap(<AdCategories />) },
              { path: 'prices', element: wrap(<AdPrices />) },
              { path: 'orders', element: wrap(<AdOrders />) },
              { path: 'payments', element: wrap(<AdPayments />) },
              { path: 'purchases', element: wrap(<AdPurchases />) },
              { path: 'downloads', element: wrap(<AdDownloads />) },
              { path: 'refunds', element: wrap(<AdRefunds />) },
              { path: 'employers', element: wrap(<AdEmployers />) },
              { path: 'employees', element: wrap(<AdEmployees />) },
              { path: 'tickets', element: wrap(<AdTickets />) },
              { path: 'tickets/:id', element: wrap(<AdTickets />) },
              { path: 'audit', element: wrap(<AdAudit />) },
              { path: 'settings', element: wrap(<AdSettings />) },
              { path: 'access', element: wrap(<AdAccess />) },
            ],
          },
          {
            path: '/tickets',
            element: <RequireAuth />,
            children: [
              { index: true, element: wrap(<TicketsMine />) },
              { path: 'mine', element: wrap(<TicketsMine />) },
              { path: ':id', element: wrap(<TicketsThread />) },
            ],
          },
        ],
      },
    ],
  },
  { path: '/session-expired', element: wrap(<SessionExpired />), errorElement: <RootError /> },
  { path: '/forbidden', element: wrap(<Forbidden />), errorElement: <RootError /> },
  { path: '*', element: wrap(<NotFound />), errorElement: <RootError /> },
])

export function AppRouter() {
  return <RouterProvider router={router} />
}
