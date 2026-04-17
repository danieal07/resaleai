import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import toast from 'react-hot-toast'
import { HiOutlineShieldCheck } from 'react-icons/hi2'

export default function AdminLogin() {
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
      if (user.role !== 'ADMIN') {
        toast.error('Access denied. Admin credentials required.')
        return
      }
      toast.success('Welcome, Admin')
      navigate('/admin')
    } catch (err) {
      toast.error(err.response?.data?.error || 'Login failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-[calc(100vh-80px)] flex items-center justify-center px-6">
      <div className="absolute top-40 left-1/2 w-96 h-96 bg-error/5 rounded-full blur-3xl -translate-x-1/2" />

      <div className="w-full max-w-md relative">
        <div className="bg-neural-surface-highest rounded-atelier-lg p-8 space-y-8">
          <div className="text-center space-y-3">
            <div className="w-12 h-12 rounded-xl bg-error-container flex items-center justify-center mx-auto">
              <HiOutlineShieldCheck className="text-error text-xl" />
            </div>
            <h1 className="font-display text-3xl font-bold">Admin Portal</h1>
            <p className="text-on-surface-variant">Secure administrative access</p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label className="block text-sm font-medium text-on-surface-variant mb-2">Admin Email</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="input-field"
                placeholder="admin@resale.ai"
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
                placeholder="Enter admin password"
                required
              />
            </div>
            <button type="submit" disabled={loading} className="btn-primary w-full disabled:opacity-50">
              {loading ? 'Authenticating...' : 'Access Admin Portal'}
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
