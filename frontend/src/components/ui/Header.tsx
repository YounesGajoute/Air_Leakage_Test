import { Link, useLocation } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { Home, Settings, Book, Clock, UserCircle, Wrench, LogOut } from 'lucide-react'
import { colors } from '../../lib/colors'
import { useAuth } from '../../hooks/useAuth'
import apiClient from '../../services/api'

interface RoleInfo {
  name: string
  level: number
  permissions: string[]
  tabs: string[]
}

interface RolesResponse {
  status: string
  roles: RoleInfo[]
}

// Default tabs based on roles.py defaults (fallback if API fails)
const defaultRoleTabs: Record<string, string[]> = {
  'OPERATOR': ['login', 'main'],
  'MAINTENANCE': ['login', 'main', 'calibration', 'settings'],
  'ADMIN': ['login', 'main', 'calibration', 'settings', 'reference'],
  'NONE': ['login'],
}

export default function Header() {
  const location = useLocation()
  const { user, logout } = useAuth()
  const [accessibleTabs, setAccessibleTabs] = useState<string[]>(['login']) // Default to login only

  // Fetch role permissions to determine accessible tabs
  useEffect(() => {
    const fetchRolePermissions = async () => {
      try {
        if (!user?.role) {
          // No user logged in - only show login
          setAccessibleTabs(['login'])
          return
        }

        // Try to fetch roles from API
        try {
          const response = await apiClient.get<RolesResponse>('/api/auth/roles')
          
          if (response && response.roles) {
            // Find the current user's role
            const userRole = response.roles.find(r => r.name === user.role)
            
            if (userRole && userRole.tabs) {
              setAccessibleTabs(userRole.tabs)
            } else {
              // Fallback to default tabs
              setAccessibleTabs(defaultRoleTabs[user.role] || ['login'])
            }
          } else {
            // Fallback to default tabs
            setAccessibleTabs(defaultRoleTabs[user.role] || ['login'])
          }
        } catch (error) {
          console.warn('Failed to fetch role permissions from API, using defaults:', error)
          // Fallback to default tabs if API fails
          setAccessibleTabs(defaultRoleTabs[user.role] || ['login'])
        }
      } catch (error) {
        console.error('Error fetching role permissions:', error)
        // Fallback to default tabs
        setAccessibleTabs(user?.role ? (defaultRoleTabs[user.role] || ['login']) : ['login'])
      }
    }

    fetchRolePermissions()
  }, [user?.role])

  // Define all navigation items
  const allNavItems = [
    { path: '/', label: 'Main', icon: Home, tabName: 'main' },
    { path: '/references', label: 'Reference', icon: Book, tabName: 'reference' },
    { path: '/settings', label: 'Settings', icon: Settings, tabName: 'settings' },
    { path: '/calibration', label: 'Calibration', icon: Wrench, tabName: 'calibration' },
    { path: '/login', label: 'Login', icon: UserCircle, tabName: 'login' },
    { path: '/history', label: 'History', icon: Clock, tabName: 'main' }, // History uses 'main' tab permission
  ]

  // Filter navigation items based on accessible tabs
  const filteredNavItems = allNavItems.filter(item => {
    // Always show only Main and Login if no user (not logged in)
    if (!user) {
      return item.path === '/' || item.path === '/login'
    }
    
    // Check if user has access to this tab
    return accessibleTabs.includes(item.tabName)
  })

  return (
    <header
      style={{
        height: '120px',
        backgroundColor: colors.primary,
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        padding: '0 40px',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
        <img 
          src="/logo.png" 
          alt="Logo" 
          style={{ 
            height: '80px', 
            width: 'auto',
            objectFit: 'contain'
          }} 
        />
      </div>
      
      <div style={{ display: 'flex', gap: '16px' }}>
        {filteredNavItems.map((item) => {
          const Icon = item.icon
          const isActive = location.pathname === item.path
          return (
            <Link
              key={item.path}
              to={item.path}
              title={item.label}
              style={{
                width: '80px',
                height: '80px',
                backgroundColor: isActive ? colors.primaryDark : colors.primaryDarker,
                color: 'white',
                border: '2px solid white',
                borderRadius: '12px',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                textDecoration: 'none',
                transition: 'all 0.2s ease',
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.transform = 'scale(1.05)'
                e.currentTarget.style.backgroundColor = colors.primaryDark
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.transform = 'scale(1)'
                e.currentTarget.style.backgroundColor = isActive ? colors.primaryDark : colors.primaryDarker
              }}
            >
              <Icon size={40} strokeWidth={2.5} />
            </Link>
          )
        })}
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '15px' }}>
        {user ? (
          <>
            <span style={{ 
              color: 'white', 
              fontSize: '18px',
              fontFamily: 'Arial, sans-serif',
              fontWeight: '500',
            }}>
              {user.username} ({user.role})
            </span>
            <button
              onClick={logout}
              title="Logout"
              style={{
                width: '80px',
                height: '80px',
                backgroundColor: colors.primaryDarker,
                color: 'white',
                border: '2px solid white',
                borderRadius: '12px',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                transition: 'all 0.2s ease',
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.transform = 'scale(1.05)'
                e.currentTarget.style.backgroundColor = colors.primaryDark
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.transform = 'scale(1)'
                e.currentTarget.style.backgroundColor = colors.primaryDarker
              }}
            >
              <LogOut size={40} strokeWidth={2.5} />
            </button>
          </>
        ) : (
          <span style={{ 
            color: 'white', 
            fontSize: '14px',
            fontFamily: 'Arial, sans-serif',
            fontStyle: 'italic',
          }}>
            Not logged in
          </span>
        )}
      </div>
    </header>
  )
}
