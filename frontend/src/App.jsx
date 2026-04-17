import { Routes, Route, Navigate } from 'react-router-dom'
import Navbar from './components/Navbar'
import Landing from './pages/Landing'
import Login from './pages/Login'
import Register from './pages/Register'
import Marketplace from './pages/Marketplace'
import ProductDetail from './pages/ProductDetail'
import SellerDashboard from './pages/SellerDashboard'
import SellerUpload from './pages/SellerUpload'
import AdminLogin from './pages/AdminLogin'
import AdminPortal from './pages/AdminPortal'
import NotFound from './pages/NotFound'
import { useAuth } from './hooks/useAuth'

/**
 * ProtectedRoute — waits for auth to finish loading before deciding.
 * Without this check, the user appears "not logged in" during the
 * brief moment while /auth/me is being fetched, causing a redirect
 * to Login and an infinite loading screen.
 */
function ProtectedRoute({ children, role }) {
  const { user, loading } = useAuth()

  // Still fetching session — show nothing (or a spinner)
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-on-surface-variant">
        <div className="flex flex-col items-center gap-4">
          <div className="w-8 h-8 border-2 border-primary border-t-transparent rounded-full animate-spin" />
          <span className="text-sm">Loading...</span>
        </div>
      </div>
    )
  }

  // Not authenticated — redirect to login
  if (!user) return <Navigate to="/login" replace />

  // Wrong role — redirect to not found
  if (role && user.role !== role) return <NotFound />

  return children
}

export default function App() {
  return (
    <div className="min-h-screen bg-neural-bg">
      <Navbar />
      <main>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/marketplace" element={<Marketplace />} />
          <Route path="/product/:id" element={<ProductDetail />} />
          <Route path="/seller/dashboard" element={
            <ProtectedRoute role="SELLER"><SellerDashboard /></ProtectedRoute>
          } />
          <Route path="/seller/upload" element={
            <ProtectedRoute role="SELLER"><SellerUpload /></ProtectedRoute>
          } />
          <Route path="/admin/login" element={<AdminLogin />} />
          <Route path="/admin" element={
            <ProtectedRoute role="ADMIN"><AdminPortal /></ProtectedRoute>
          } />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>
    </div>
  )
}
