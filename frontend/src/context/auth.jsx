import React, { createContext, useContext, useState, useEffect } from 'react'

const API = '/api'
const AuthContext = createContext(null)

export const ROLES = {
  owner: { label: '业主', key: 'owner' },
  visitor: { label: '临停访客', key: 'visitor' },
  admin: { label: '管理员', key: 'admin' },
}

export const ROLE_PERMISSIONS = {
  owner: ['entry', 'payment', 'exit', 'dashboard'],
  visitor: ['entry', 'payment', 'exit'],
  admin: ['entry', 'payment', 'exit', 'dashboard'],
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const saved = localStorage.getItem('parking_user')
    if (saved) {
      try { setUser(JSON.parse(saved)) } catch {}
    }
    setLoading(false)
  }, [])

  const login = async ({ role, username, password, challenge_id }) => {
    try {
      const res = await fetch(`${API}/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ role, username, password, challenge_id })
      })
      const data = await res.json()
      if (data.success) {
        const u = { role: data.role, name: data.name, plate: data.plate || null }
        setUser(u)
        localStorage.setItem('parking_user', JSON.stringify(u))
        return { success: true }
      }
      return { success: false, error: data.error }
    } catch {
      return { success: false, error: '服务器连接失败' }
    }
  }

  const logout = () => {
    setUser(null)
    localStorage.removeItem('parking_user')
  }

  const canAccess = (page) => {
    if (!user) return false
    return ROLE_PERMISSIONS[user.role]?.includes(page) ?? false
  }

  return (
    <AuthContext.Provider value={{ user, login, logout, loading, canAccess }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
