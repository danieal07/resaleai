import { createContext, useState, useEffect } from 'react'
import api from '../api/client'

export const AuthContext = createContext(null)

/** Safely parse the stored user, clearing corrupt/stale values like "undefined" */
function tryParseUser() {
  try {
    const saved = localStorage.getItem('user')
    if (!saved || saved === 'undefined' || saved === 'null') {
      localStorage.removeItem('user')
      return null
    }
    return JSON.parse(saved)
  } catch {
    localStorage.removeItem('user')
    localStorage.removeItem('token')
    return null
  }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(tryParseUser)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem('token')
    if (token && !user) {
      api.get('/auth/me')
        .then((res) => {
          // Backend returns flat: { token, name, fullName, email, role, userId, id }
          const userData = normalizeUser(res.data)
          setUser(userData)
          localStorage.setItem('user', JSON.stringify(userData))
        })
        .catch(() => {
          localStorage.removeItem('token')
          localStorage.removeItem('user')
        })
        .finally(() => setLoading(false))
    } else {
      setLoading(false)
    }
  }, [])

  /**
   * Normalize the backend auth response (flat object) into a consistent
   * user shape: { id, email, fullName, name, role, token }
   *
   * Backend AuthResponse fields:
   *   token, email, name, fullName (alias for name), role, userId, id (alias for userId)
   */
  function normalizeUser(data) {
    return {
      id:       data.id       ?? data.userId,
      email:    data.email,
      name:     data.name     ?? data.fullName,
      fullName: data.fullName ?? data.name,
      role:     data.role,
    }
  }

  const login = async (email, password) => {
    const res = await api.post('/auth/login', { email, password })
    // res.data is flat: { token, email, name, fullName, role, userId, id }
    const { token } = res.data
    const userData = normalizeUser(res.data)
    localStorage.setItem('token', token)
    localStorage.setItem('user', JSON.stringify(userData))
    setUser(userData)
    return userData
  }

  const register = async (email, password, fullName, role) => {
    const res = await api.post('/auth/register', {
      email,
      password,
      fullName,   // backend @JsonAlias accepts this as 'name'
      role,
    })
    // res.data is flat: { token, email, name, fullName, role, userId, id }
    const { token } = res.data
    const userData = normalizeUser(res.data)
    localStorage.setItem('token', token)
    localStorage.setItem('user', JSON.stringify(userData))
    setUser(userData)
    return userData
  }

  const logout = () => {
    localStorage.removeItem('token')
    localStorage.removeItem('user')
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, login, register, logout, loading }}>
      {children}
    </AuthContext.Provider>
  )
}
