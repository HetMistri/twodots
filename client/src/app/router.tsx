import { lazy, Suspense } from 'react'
import { createBrowserRouter, RouterProvider } from 'react-router-dom'
import { RequireAuth } from './guards'

const Landing = lazy(() => import('../pages/public/Landing'))
const Login = lazy(() => import('../pages/public/Login'))
const RegisterChooser = lazy(() => import('../pages/public/RegisterChooser'))
const EmployeeRegister = lazy(() => import('../pages/public/EmployeeRegister'))
const EmployerRegister = lazy(() => import('../pages/public/EmployerRegister'))
const OtpVerify = lazy(() => import('../pages/public/OtpVerify'))
const ForgotPassword = lazy(() => import('../pages/public/ForgotPassword'))
const ResetPassword = lazy(() => import('../pages/public/ResetPassword'))
const Terms = lazy(() => import('../pages/public/Terms'))
const Privacy = lazy(() => import('../pages/public/Privacy'))
const NotFound = lazy(() => import('../pages/shared/NotFound'))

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

const TicketsMine = lazy(() => import('../pages/tickets/Mine'))

import type { ReactElement } from 'react'
const wrap = (el: ReactElement) => <Suspense fallback={<div>Loading…</div>}>{el}</Suspense>

const router = createBrowserRouter([
  { path: '/', element: wrap(<Landing />) },
  { path: '/login', element: wrap(<Login />) },
  { path: '/register', element: wrap(<RegisterChooser />) },
  { path: '/register/employee', element: wrap(<EmployeeRegister />) },
  { path: '/register/employer', element: wrap(<EmployerRegister />) },
  { path: '/otp-verify', element: wrap(<OtpVerify />) },
  { path: '/forgot-password', element: wrap(<ForgotPassword />) },
  { path: '/reset-password', element: wrap(<ResetPassword />) },
  { path: '/terms', element: wrap(<Terms />) },
  { path: '/privacy', element: wrap(<Privacy />) },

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
      { path: 'downloads', element: wrap(<ErDownloads />) },
      { path: 'company', element: wrap(<ErCompany />) },
      { path: 'support', element: wrap(<ErSupport />) },
      { path: 'settings', element: wrap(<ErSettings />) },
    ],
  },
  {
    path: '/admin',
    element: <RequireAuth role="subadmin" />,
    children: [
      { index: true, element: wrap(<AdDashboard />) },
      { path: 'dashboard', element: wrap(<AdDashboard />) },
      { path: 'users', element: wrap(<AdUsers />) },
      { path: 'users/:id/ban', element: wrap(<AdUsers />) },
      { path: 'users/:id/reactivate', element: wrap(<AdUsers />) },
      { path: 'users/:id/export-csv', element: wrap(<AdUsers />) },
      { path: 'users/:id/deletion-request', element: wrap(<AdUsers />) },
      { path: 'subadmins', element: wrap(<AdSubadmins />) },
      { path: 'subadmins/invite', element: wrap(<AdSubadmins />) },
      { path: 'subadmins/invite/verify', element: wrap(<AdSubadmins />) },
      { path: 'groups', element: wrap(<AdSubadmins />) },
      { path: 'categories', element: wrap(<AdCategories />) },
      { path: 'skills', element: wrap(<AdCategories />) },
      { path: 'prices', element: wrap(<AdPrices />) },
      { path: 'orders', element: wrap(<AdOrders />) },
      { path: 'payments', element: wrap(<AdOrders />) },
      { path: 'purchases', element: wrap(<AdOrders />) },
      { path: 'downloads', element: wrap(<AdOrders />) },
      { path: 'refunds', element: wrap(<AdOrders />) },
      { path: 'employers', element: wrap(<AdOrders />) },
      { path: 'employees', element: wrap(<AdOrders />) },
      { path: 'tickets', element: wrap(<AdTickets />) },
      { path: 'tickets/:id', element: wrap(<AdTickets />) },
      { path: 'audit', element: wrap(<AdAudit />) },
      { path: 'settings', element: wrap(<AdSettings />) },
    ],
  },
  { path: '/tickets', element: wrap(<TicketsMine />) },
  { path: '/tickets/mine', element: wrap(<TicketsMine />) },
  { path: '/tickets/:id', element: wrap(<TicketsMine />) },
  { path: '/session-expired', element: wrap(<NotFound />) },
  { path: '/forbidden', element: wrap(<NotFound />) },
  { path: '*', element: wrap(<NotFound />) },
])

export function AppRouter() {
  return <RouterProvider router={router} />
}