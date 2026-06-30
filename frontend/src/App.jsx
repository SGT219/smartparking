import React from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/auth'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import MainLayout from './pages/MainLayout'
import EntryPage from './pages/EntryPage'
import PaymentPage from './pages/PaymentPage'
import ExitPage from './pages/ExitPage'
import DashboardPage from './pages/DashboardPage'

function ProtectedRoute({ page, children }) {
  const { user, loading, canAccess } = useAuth()
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{zIndex:10,position:'relative'}}>
        <span className="spinner" style={{width:28,height:28}} />
      </div>
    )
  }
  if (!user) return <Navigate to="/login" replace />
  if (page && !canAccess(page)) return <Navigate to="/entry" replace />
  return children
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/" element={<ProtectedRoute><MainLayout /></ProtectedRoute>}>
            <Route index element={<Navigate to="/entry" replace />} />
            <Route path="entry" element={<ProtectedRoute page="entry"><EntryPage /></ProtectedRoute>} />
            <Route path="payment" element={<ProtectedRoute page="payment"><PaymentPage /></ProtectedRoute>} />
            <Route path="exit" element={<ProtectedRoute page="exit"><ExitPage /></ProtectedRoute>} />
            <Route path="dashboard" element={<ProtectedRoute page="dashboard"><DashboardPage /></ProtectedRoute>} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
