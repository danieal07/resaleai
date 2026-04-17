import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import toast from 'react-hot-toast'
import { HiOutlineSparkles } from 'react-icons/hi2'

export default function Login() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const { login } = useAuth()
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    try {
      const user = await login(email, password)
      toast.success(`Welcome back, ${user.fullName}!`)
      if (user.role === 'ADMIN') navigate('/admin')
      else if (user.role === 'SELLER') navigate('/seller/dashboard')
      else navigate('/marketplace')
    } catch (err) {
      toast.error(err.response?.data?.message || err.response?.data?.error || 'Login failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-[calc(100vh-80px)] flex items-center justify-center px-6">
      {/* Background accents */}
      <div className="absolute top-40 left-20 w-80 h-80 bg-primary-container/5 rounded-full blur-3xl" />
      <div className="absolute bottom-20 right-20 w-60 h-60 bg-tertiary/5 rounded-full blur-3xl" />

      <div className="w-full max-w-md relative">
        <div className="bg-neural-surface-highest rounded-atelier-lg p-8 space-y-8">
          {/* Header */}
          <div className="text-center space-y-3">
            <div className="w-12 h-12 rounded-xl bg-primary-container flex items-center justify-center mx-auto
                            shadow-[0_0_20px_rgba(0,82,255,0.3)]">
              <HiOutlineSparkles className="text-primary-on-container text-xl" />
            </div>
            <h1 className="font-display text-3xl font-bold">Welcome Back</h1>
            <p className="text-on-surface-variant">Sign in to the Predictive Atelier</p>
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label className="block text-sm font-medium text-on-surface-variant mb-2">Email</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="input-field"
                placeholder="you@example.com"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-on-surface-variant mb-2">Password</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="input-field"
                placeholder="Enter your password"
                required
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="btn-primary w-full disabled:opacity-50"
            >
              {loading ? 'Signing in...' : 'Sign In'}
            </button>
          </form>

          <div className="text-center text-sm text-on-surface-variant">
            Don't have an account?{' '}
            <Link to="/register" className="text-primary hover:text-primary-fixed-dim transition-colors">
              Create one
            </Link>
          </div>
        </div>
      </div>
    </div>
  )
}
