import { useState, useEffect, useCallback } from 'react'
import { authAPI } from '../services/api'
import { AuthContext } from './useAuth'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [sessionError, setSessionError] = useState(null)

  const refreshUser = useCallback(async () => {
    try {
      const res = await authAPI.me()
      setUser(res.data)
      setSessionError(null)
      return res.data
    } catch {
      setUser(null)
      return null
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refreshUser()
  }, [refreshUser])

  useEffect(() => {
    const handleUnauthorized = () => {
      setUser(null)
      setSessionError('Your session expired or is unauthorized. Please sign in again.')
    }
    window.addEventListener('auth:unauthorized', handleUnauthorized)
    return () => window.removeEventListener('auth:unauthorized', handleUnauthorized)
  }, [])

  const login = async (email, password) => {
    setSessionError(null)
    const res = await authAPI.login({ email, password })
    setUser(res.data)
    return res.data
  }

  const logout = async () => {
    try {
      await authAPI.logout()
    } catch {
      // Clear local client state even if cookie already expired server-side
    } finally {
      setUser(null)
      setSessionError(null)
    }
  }

  return (
    <AuthContext.Provider value={{ user, loading, sessionError, login, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  )
}
