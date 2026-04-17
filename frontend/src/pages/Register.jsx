import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import toast from 'react-hot-toast'
import { HiOutlineSparkles } from 'react-icons/hi2'

export default function Register() {
  const [form, setForm] = useState({ email: '', password: '', fullName: '', role: 'SELLER' })
  const [loading, setLoading] = useState(false)
  const { register } = useAuth()
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    try {
      const user = await register(form.email, form.password, form.fullName, form.role)
      toast.success(`Welcome, ${user.fullName}!`)
      if (user.role === 'SELLER') navigate('/seller/dashboard')
      else navigate('/marketplace')
    } catch (err) {
      toast.error(err.response?.data?.message || err.response?.data?.error || 'Registration failed')
    } finally {
      setLoading(false)
    }
  }

  const update = (field) => (e) => setForm({ ...form, [field]: e.target.value })

  return (
    <div className="min-h-[calc(100vh-80px)] flex items-center justify-center px-6">
      <div className="absolute top-40 right-20 w-80 h-80 bg-primary-container/5 rounded-full blur-3xl" />

      <div className="w-full max-w-md relative">
        <div className="bg-neural-surface-highest rounded-atelier-lg p-8 space-y-8">
          <div className="text-center space-y-3">
            <div className="w-12 h-12 rounded-xl bg-primary-container flex items-center justify-center mx-auto
                            shadow-[0_0_20px_rgba(0,82,255,0.3)]">
              <HiOutlineSparkles className="text-primary-on-container text-xl" />
            </div>
            <h1 className="font-display text-3xl font-bold">Create Account</h1>
            <p className="text-on-surface-variant">Join the AI-powered marketplace</p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label className="block text-sm font-medium text-on-surface-variant mb-2">Full Name</label>
              <input
                type="text"
                value={form.fullName}
                onChange={update('fullName')}
                className="input-field"
                placeholder="John Doe"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-on-surface-variant mb-2">Email</label>
              <input
                type="email"
                value={form.email}
                onChange={update('email')}
                className="input-field"
                placeholder="you@example.com"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-on-surface-variant mb-2">Password</label>
              <input
                type="password"
                value={form.password}
                onChange={update('password')}
                className="input-field"
                placeholder="Min 6 characters"
                minLength={6}
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-on-surface-variant mb-2">I want to</label>
              <div className="grid grid-cols-2 gap-3">
                {['SELLER', 'BUYER'].map((role) => (
                  <button
                    key={role}
                    type="button"
                    onClick={() => setForm({ ...form, role })}
                    className={`py-3 rounded-atelier font-medium transition-all ${
                      form.role === role
                        ? 'bg-primary-container text-primary-on-container shadow-[0_0_15px_rgba(0,82,255,0.3)]'
                        : 'bg-neural-surface-container text-on-surface-variant hover:bg-neural-surface-high'
                    }`}
                  >
                    {role === 'SELLER' ? 'Sell Products' : 'Buy Products'}
                  </button>
                ))}
              </div>
            </div>

            <button type="submit" disabled={loading} className="btn-primary w-full disabled:opacity-50">
              {loading ? 'Creating Account...' : 'Create Account'}
            </button>
          </form>

          <div className="text-center text-sm text-on-surface-variant">
            Already have an account?{' '}
            <Link to="/login" className="text-primary hover:text-primary-fixed-dim transition-colors">
              Sign in
            </Link>
          </div>
        </div>
      </div>
    </div>
  )
}
