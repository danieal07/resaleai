import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { HiOutlineSparkles } from 'react-icons/hi2'

export default function Navbar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/')
  }

  return (
    <nav className="glass sticky top-0 z-50 border-b border-outline-variant/15">
      <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
        {/* Logo */}
        <Link to="/" className="flex items-center gap-2 group">
          <div className="w-8 h-8 rounded-lg bg-primary-container flex items-center justify-center
                          shadow-[0_0_15px_rgba(0,82,255,0.3)] group-hover:shadow-[0_0_25px_rgba(0,82,255,0.5)]
                          transition-shadow">
            <HiOutlineSparkles className="text-primary-on-container text-lg" />
          </div>
          <span className="font-display font-bold text-xl text-on-surface tracking-tight">
            Resale<span className="text-primary">AI</span>
          </span>
        </Link>

        {/* Nav Links */}
        <div className="flex items-center gap-6">
          <Link to="/marketplace" className="text-on-surface-variant hover:text-on-surface transition-colors font-medium">
            Marketplace
          </Link>

          {!user && (
            <>
              <Link to="/login" className="text-on-surface-variant hover:text-on-surface transition-colors font-medium">
                Login
              </Link>
              <Link to="/register" className="btn-primary text-sm py-2 px-4">
                Get Started
              </Link>
            </>
          )}

          {user?.role === 'SELLER' && (
            <>
              <Link to="/seller/dashboard" className="text-on-surface-variant hover:text-on-surface transition-colors font-medium">
                Dashboard
              </Link>
              <Link to="/seller/upload" className="btn-primary text-sm py-2 px-4">
                Upload Product
              </Link>
            </>
          )}

          {user?.role === 'BUYER' && (
            <span className="text-on-surface-variant text-sm">
              Welcome, {user.fullName}
            </span>
          )}

          {user?.role === 'ADMIN' && (
            <Link to="/admin" className="text-on-surface-variant hover:text-on-surface transition-colors font-medium">
              Admin Portal
            </Link>
          )}

          {user && (
            <button onClick={handleLogout}
                    className="text-on-surface-variant hover:text-error transition-colors text-sm font-medium">
              Logout
            </button>
          )}
        </div>
      </div>
    </nav>
  )
}
