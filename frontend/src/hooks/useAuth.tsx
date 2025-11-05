import { useState, useEffect, createContext, useContext } from 'react'
import type { User, LoginRequest, LoginResponse } from '../types/auth.types'
import apiClient from '../services/api'

interface AuthContextType {
  isAuthenticated: boolean
  user: User | null
  isLoading: boolean
  login: (credentials: LoginRequest) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [isAuthenticated, setIsAuthenticated] = useState(false)
  const [user, setUser] = useState<User | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    // Check for stored user
    const storedUser = localStorage.getItem('auth_user')

    if (storedUser) {
      setUser(JSON.parse(storedUser))
      setIsAuthenticated(true)
    }

    setIsLoading(false)
  }, [])

  const login = async (credentials: LoginRequest) => {
    try {
      console.log('Attempting login with:', { username: credentials.username, password: '***' })
      
      const response = await apiClient.post<LoginResponse>('/api/auth/login', credentials)
      
      console.log('Login response received:', { username: response.username, role: response.role })
      
      if (!response) {
        console.error('Invalid response from server:', response)
        throw new Error('Invalid response from server')
      }
      
      // Fetch user info
      const userInfo = await apiClient.get<User>('/api/auth/me')
      
      if (!userInfo) {
        throw new Error('Failed to fetch user information')
      }
      
      setUser(userInfo)
      localStorage.setItem('auth_user', JSON.stringify(userInfo))
      
      setIsAuthenticated(true)
      console.log('Login successful for user:', userInfo.username)
    } catch (error: any) {
      console.error('Login error:', error)
      // Extract error message from response
      const errorMessage = error?.message || error?.error || 'Login failed. Please check your credentials.'
      throw new Error(errorMessage)
    }
  }

  const logout = () => {
    setUser(null)
    setIsAuthenticated(false)
    localStorage.removeItem('auth_user')
  }

  return (
    <AuthContext.Provider
      value={{
        isAuthenticated,
        user,
        isLoading,
        login,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}

