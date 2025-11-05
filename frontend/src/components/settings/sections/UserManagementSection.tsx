import { useState, useEffect } from 'react'
import { settingsApi } from '../../../services/settingsApi'
import type { User, CreateUserRequest, UpdateUserRequest } from '../../../types/settings.types'
import { colors } from '../../../lib/colors'
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../../ui/dialog'
import { useAuth } from '../../../hooks/useAuth'
import { User as UserIcon, Users, Lock, Shield, Database } from 'lucide-react'

type TabType = 'user-info' | 'accounts' | 'permissions' | 'database'

export default function UserManagementSection() {
  const { user: currentUser } = useAuth()
  const [activeTab, setActiveTab] = useState<TabType>('user-info')
  
  // User Info & Password Change
  const [showPasswordDialog, setShowPasswordDialog] = useState(false)
  const [passwordData, setPasswordData] = useState({ current: '', new: '', confirm: '' })
  const [passwordError, setPasswordError] = useState<string | null>(null)
  const [passwordSuccess, setPasswordSuccess] = useState<string | null>(null)

  // User Account Management
  const [loading, setLoading] = useState(true)
  const [users, setUsers] = useState<User[]>([])
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)
  const [showCreateDialog, setShowCreateDialog] = useState(false)
  const [showEditDialog, setShowEditDialog] = useState(false)
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)
  const [selectedUser, setSelectedUser] = useState<User | null>(null)
  const [formData, setFormData] = useState({
    username: '',
    id_number: '',
    password: '',
    role: 'OPERATOR' as 'OPERATOR' | 'MAINTENANCE' | 'ADMIN',
  })

  // Tab Access Control
  const [roleTabAccess, setRoleTabAccess] = useState<Record<string, { level: number; tabs: string[]; available_tabs: string[] }>>({})
  const [loadingPermissions, setLoadingPermissions] = useState(false)
  const [permissionsError, setPermissionsError] = useState<string | null>(null)
  const [permissionsSuccess, setPermissionsSuccess] = useState<string | null>(null)

  // Database Management
  const [backupLoading, setBackupLoading] = useState(false)
  const [backupError, setBackupError] = useState<string | null>(null)
  const [backupSuccess, setBackupSuccess] = useState<string | null>(null)

  useEffect(() => {
    if (activeTab === 'accounts') {
      loadUsers()
    } else if (activeTab === 'permissions') {
      loadRoleTabAccess()
    }
  }, [activeTab])

  // ==================== User Info & Password Change ====================

  const handleChangePassword = async () => {
    if (!passwordData.current || !passwordData.new) {
      setPasswordError('Current password and new password are required')
      return
    }

    if (passwordData.new !== passwordData.confirm) {
      setPasswordError('New password and confirmation do not match')
      return
    }

    if (passwordData.new.length < 4) {
      setPasswordError('New password must be at least 4 characters long')
      return
    }

    try {
      setPasswordError(null)
      await settingsApi.changePassword(passwordData.current, passwordData.new)
      setPasswordSuccess('Password changed successfully')
      setPasswordData({ current: '', new: '', confirm: '' })
      setShowPasswordDialog(false)
      setTimeout(() => setPasswordSuccess(null), 3000)
    } catch (err) {
      setPasswordError(err instanceof Error ? err.message : 'Failed to change password')
    }
  }

  // ==================== User Account Management ====================

  const loadUsers = async () => {
    try {
      setLoading(true)
      setError(null)
      const data = await settingsApi.getUsers()
      setUsers(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load users')
    } finally {
      setLoading(false)
    }
  }

  const handleCreateUser = async () => {
    try {
      setError(null)
      const request: CreateUserRequest = {
        username: formData.username,
        id_number: formData.id_number,
        password: formData.password,
        role: formData.role,
      }
      await settingsApi.createUser(request)
      setSuccess('User created successfully')
      setShowCreateDialog(false)
      resetForm()
      await loadUsers()
      setTimeout(() => setSuccess(null), 3000)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create user')
    }
  }

  const handleEditUser = async () => {
    if (!selectedUser) return

    try {
      setError(null)
      const updates: UpdateUserRequest = {}
      if (formData.id_number) updates.id_number = formData.id_number
      if (formData.role) updates.role = formData.role
      if (formData.password) updates.password = formData.password

      await settingsApi.updateUser(selectedUser.id, updates)
      setSuccess('User updated successfully')
      setShowEditDialog(false)
      setSelectedUser(null)
      resetForm()
      await loadUsers()
      setTimeout(() => setSuccess(null), 3000)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update user')
    }
  }

  const handleDeleteUser = async () => {
    if (!selectedUser) return

    try {
      setError(null)
      await settingsApi.deleteUser(selectedUser.id)
      setSuccess('User deleted successfully')
      setShowDeleteDialog(false)
      setSelectedUser(null)
      await loadUsers()
      setTimeout(() => setSuccess(null), 3000)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete user')
    }
  }

  const openEditDialog = (user: User) => {
    setSelectedUser(user)
    setFormData({
      username: user.username,
      id_number: user.id_number,
      password: '',
      role: user.role as 'OPERATOR' | 'MAINTENANCE' | 'ADMIN',
    })
    setShowEditDialog(true)
  }

  const openDeleteDialog = (user: User) => {
    setSelectedUser(user)
    setShowDeleteDialog(true)
  }

  const resetForm = () => {
    setFormData({
      username: '',
      id_number: '',
      password: '',
      role: 'OPERATOR',
    })
  }

  // ==================== Tab Access Control ====================

  const loadRoleTabAccess = async () => {
    try {
      setLoadingPermissions(true)
      setPermissionsError(null)
      const data = await settingsApi.getRoleTabAccess()
      setRoleTabAccess(data)
    } catch (err) {
      setPermissionsError(err instanceof Error ? err.message : 'Failed to load role permissions')
    } finally {
      setLoadingPermissions(false)
    }
  }

  const handleUpdateRoleTabAccess = async (role: string, tabs: string[]) => {
    try {
      setPermissionsError(null)
      await settingsApi.updateRoleTabAccess(role, tabs)
      setPermissionsSuccess(`Tab access updated for ${role} role`)
      await loadRoleTabAccess()
      setTimeout(() => setPermissionsSuccess(null), 3000)
    } catch (err) {
      setPermissionsError(err instanceof Error ? err.message : 'Failed to update role tab access')
    }
  }

  const toggleTabAccess = (role: string, tab: string) => {
    const currentRoleData = roleTabAccess[role]
    if (!currentRoleData) return

    const currentTabs = [...(currentRoleData.tabs || [])]
    const tabIndex = currentTabs.indexOf(tab)

    if (tabIndex > -1) {
      // Remove tab (but ensure login and main are always present for OPERATOR and MAINTENANCE)
      if (role === 'OPERATOR' && (tab === 'login' || tab === 'main')) {
        return // Cannot remove required tabs
      }
      if (role === 'MAINTENANCE' && (tab === 'login' || tab === 'main')) {
        return // Cannot remove required tabs
      }
      currentTabs.splice(tabIndex, 1)
    } else {
      // Add tab
      currentTabs.push(tab)
    }

    // Sort tabs for consistency
    const tabOrder: Record<string, number> = { login: 0, main: 1, settings: 2, calibration: 3, reference: 4 }
    currentTabs.sort((a, b) => (tabOrder[a] ?? 99) - (tabOrder[b] ?? 99))

    handleUpdateRoleTabAccess(role, currentTabs)
  }

  // ==================== Database Management ====================

  const handleBackupDatabase = async () => {
    try {
      setBackupLoading(true)
      setBackupError(null)
      const result = await settingsApi.backupDatabase()
      setBackupSuccess(result.message || 'Database backup created successfully')
      setTimeout(() => setBackupSuccess(null), 5000)
    } catch (err) {
      setBackupError(err instanceof Error ? err.message : 'Failed to create database backup')
    } finally {
      setBackupLoading(false)
    }
  }

  // ==================== Render ====================

  const tabs = [
    { id: 'user-info' as TabType, label: 'My Account', icon: UserIcon },
    { id: 'accounts' as TabType, label: 'User Accounts', icon: Users },
    { id: 'permissions' as TabType, label: 'Tab Access', icon: Shield },
    { id: 'database' as TabType, label: 'Database', icon: Database },
  ]

  const renderTabContent = () => {
    switch (activeTab) {
      case 'user-info':
        return (
          <div>
            <h3 style={{ fontSize: '20px', fontWeight: 'bold', color: colors.text, marginBottom: '20px' }}>
              User Information
            </h3>

            {passwordSuccess && (
              <div
                style={{
                  backgroundColor: '#DFF0D8',
                  color: colors.success,
                  padding: '12px',
                  borderRadius: '6px',
                  marginBottom: '20px',
                  border: `1px solid ${colors.success}`,
                }}
              >
                {passwordSuccess}
              </div>
            )}

            <div
              style={{
                backgroundColor: colors.white,
                borderRadius: '8px',
                padding: '20px',
                border: `1px solid ${colors.border}`,
                marginBottom: '20px',
              }}
            >
              <div style={{ marginBottom: '15px' }}>
                <label style={{ display: 'block', marginBottom: '5px', color: colors.textSecondary, fontSize: '14px' }}>
                  Username
                </label>
                <div style={{ color: colors.text, fontSize: '16px', fontWeight: '500' }}>
                  {currentUser?.username || 'N/A'}
                </div>
              </div>
              <div style={{ marginBottom: '15px' }}>
                <label style={{ display: 'block', marginBottom: '5px', color: colors.textSecondary, fontSize: '14px' }}>
                  ID Number
                </label>
                <div style={{ color: colors.text, fontSize: '16px', fontWeight: '500' }}>
                  {currentUser?.id_number || 'N/A'}
                </div>
              </div>
              <div style={{ marginBottom: '15px' }}>
                <label style={{ display: 'block', marginBottom: '5px', color: colors.textSecondary, fontSize: '14px' }}>
                  Role
                </label>
                <div style={{ color: colors.text, fontSize: '16px', fontWeight: '500' }}>
                  {currentUser?.role || 'N/A'}
                </div>
              </div>
              <div style={{ marginTop: '20px', paddingTop: '20px', borderTop: `1px solid ${colors.border}` }}>
                <button
                  onClick={() => {
                    setPasswordData({ current: '', new: '', confirm: '' })
                    setPasswordError(null)
                    setShowPasswordDialog(true)
                  }}
                  style={{
                    padding: '10px 20px',
                    backgroundColor: colors.primary,
                    color: 'white',
                    border: 'none',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    fontSize: '14px',
                    fontWeight: 'bold',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px',
                  }}
                >
                  <Lock size={16} />
                  Change Password
                </button>
              </div>
            </div>
          </div>
        )

      case 'accounts':
        return (
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
              <h3 style={{ fontSize: '20px', fontWeight: 'bold', color: colors.text, margin: 0 }}>
                User Account Management
              </h3>
              <button
                onClick={() => {
                  resetForm()
                  setShowCreateDialog(true)
                }}
                style={{
                  padding: '10px 20px',
                  backgroundColor: colors.primary,
                  color: 'white',
                  border: 'none',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontSize: '14px',
                  fontWeight: 'bold',
                }}
              >
                + New User
              </button>
            </div>

            {error && (
              <div
                style={{
                  backgroundColor: '#F2DEDE',
                  color: colors.error,
                  padding: '12px',
                  borderRadius: '6px',
                  marginBottom: '20px',
                  border: `1px solid ${colors.error}`,
                }}
              >
                {error}
              </div>
            )}

            {success && (
              <div
                style={{
                  backgroundColor: '#DFF0D8',
                  color: colors.success,
                  padding: '12px',
                  borderRadius: '6px',
                  marginBottom: '20px',
                  border: `1px solid ${colors.success}`,
                }}
              >
                {success}
              </div>
            )}

            {loading ? (
              <div style={{ textAlign: 'center', padding: '40px' }}>
                <p style={{ color: colors.textSecondary }}>Loading users...</p>
              </div>
            ) : (
              <div
                style={{
                  backgroundColor: colors.white,
                  borderRadius: '8px',
                  padding: '20px',
                  border: `1px solid ${colors.border}`,
                }}
              >
                {users.length === 0 ? (
                  <p style={{ color: colors.textSecondary, textAlign: 'center', padding: '40px' }}>
                    No users found. Create your first user to get started.
                  </p>
                ) : (
                  <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                    <thead>
                      <tr style={{ borderBottom: `2px solid ${colors.border}` }}>
                        <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold' }}>
                          Username
                        </th>
                        <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold' }}>
                          ID Number
                        </th>
                        <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold' }}>
                          Role
                        </th>
                        <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold' }}>
                          Status
                        </th>
                        <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold' }}>
                          Last Login
                        </th>
                        <th style={{ padding: '12px', textAlign: 'right', color: colors.text, fontWeight: 'bold' }}>
                          Actions
                        </th>
                      </tr>
                    </thead>
                    <tbody>
                      {users.map((user) => (
                        <tr key={user.id} style={{ borderBottom: `1px solid ${colors.border}` }}>
                          <td style={{ padding: '12px', color: colors.text }}>{user.username}</td>
                          <td style={{ padding: '12px', color: colors.text }}>{user.id_number}</td>
                          <td style={{ padding: '12px', color: colors.text }}>{user.role}</td>
                          <td style={{ padding: '12px' }}>
                            <span
                              style={{
                                padding: '4px 8px',
                                borderRadius: '4px',
                                fontSize: '12px',
                                fontWeight: 'bold',
                                backgroundColor: user.is_active ? '#DFF0D8' : '#F2DEDE',
                                color: user.is_active ? colors.success : colors.error,
                              }}
                            >
                              {user.is_active ? 'Active' : 'Inactive'}
                            </span>
                          </td>
                          <td style={{ padding: '12px', color: colors.textSecondary, fontSize: '14px' }}>
                            {user.last_login ? new Date(user.last_login).toLocaleString() : 'Never'}
                          </td>
                          <td style={{ padding: '12px', textAlign: 'right' }}>
                            <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end' }}>
                              <button
                                onClick={() => openEditDialog(user)}
                                style={{
                                  padding: '6px 12px',
                                  backgroundColor: colors.primary,
                                  color: 'white',
                                  border: 'none',
                                  borderRadius: '4px',
                                  cursor: 'pointer',
                                  fontSize: '12px',
                                }}
                              >
                                Edit
                              </button>
                              <button
                                onClick={() => openDeleteDialog(user)}
                                disabled={user.id === currentUser?.id}
                                style={{
                                  padding: '6px 12px',
                                  backgroundColor: user.id === currentUser?.id ? colors.grey : colors.error,
                                  color: 'white',
                                  border: 'none',
                                  borderRadius: '4px',
                                  cursor: user.id === currentUser?.id ? 'not-allowed' : 'pointer',
                                  fontSize: '12px',
                                  opacity: user.id === currentUser?.id ? 0.6 : 1,
                                }}
                              >
                                Delete
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            )}
          </div>
        )

      case 'permissions':
        return (
          <div>
            <h3 style={{ fontSize: '20px', fontWeight: 'bold', color: colors.text, marginBottom: '20px' }}>
              Tab Access Control
            </h3>
            <p style={{ color: colors.textSecondary, marginBottom: '20px', fontSize: '14px' }}>
              Configure which tabs/sections different roles can access. Default tab access:
              <br />
              <strong>OPERATOR:</strong> login, main
              <br />
              <strong>MAINTENANCE:</strong> login, main, settings, calibration, reference
              <br />
              <strong>ADMIN:</strong> login, main, settings, calibration, reference
            </p>

            {permissionsError && (
              <div
                style={{
                  backgroundColor: '#F2DEDE',
                  color: colors.error,
                  padding: '12px',
                  borderRadius: '6px',
                  marginBottom: '20px',
                  border: `1px solid ${colors.error}`,
                }}
              >
                {permissionsError}
              </div>
            )}

            {permissionsSuccess && (
              <div
                style={{
                  backgroundColor: '#DFF0D8',
                  color: colors.success,
                  padding: '12px',
                  borderRadius: '6px',
                  marginBottom: '20px',
                  border: `1px solid ${colors.success}`,
                }}
              >
                {permissionsSuccess}
              </div>
            )}

            {loadingPermissions ? (
              <div style={{ textAlign: 'center', padding: '40px' }}>
                <p style={{ color: colors.textSecondary }}>Loading permissions...</p>
              </div>
            ) : Object.keys(roleTabAccess).length === 0 ? (
              <div style={{ textAlign: 'center', padding: '40px' }}>
                <p style={{ color: colors.textSecondary }}>No role permissions found. Please ensure roles are properly initialized.</p>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                {Object.entries(roleTabAccess)
                  .sort(([a], [b]) => {
                    // Sort roles: ADMIN, MAINTENANCE, OPERATOR, NONE
                    const order: Record<string, number> = { ADMIN: 0, MAINTENANCE: 1, OPERATOR: 2, NONE: 3 }
                    return (order[a] ?? 99) - (order[b] ?? 99)
                  })
                  .map(([role, roleData]) => {
                    const availableTabs = roleData.available_tabs || ['login', 'main', 'settings', 'calibration', 'reference']
                    const currentTabs = roleData.tabs || []
                    return (
                      <div
                        key={role}
                        style={{
                          backgroundColor: colors.white,
                          borderRadius: '8px',
                          padding: '20px',
                          border: `1px solid ${colors.border}`,
                        }}
                      >
                        <div style={{ marginBottom: '15px' }}>
                          <h4 style={{ fontSize: '18px', fontWeight: 'bold', color: colors.text, margin: 0 }}>
                            {role} (Level {roleData.level})
                          </h4>
                          <p style={{ fontSize: '12px', color: colors.textSecondary, marginTop: '5px' }}>
                            Current access: {currentTabs.length > 0 ? currentTabs.join(', ') : 'None'}
                          </p>
                        </div>
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '10px' }}>
                          {availableTabs.map((tab) => {
                            const hasAccess = currentTabs.includes(tab)
                            const isRequired = (role === 'OPERATOR' || role === 'MAINTENANCE') && (tab === 'login' || tab === 'main')
                            return (
                              <label
                                key={tab}
                                style={{
                                  display: 'flex',
                                  alignItems: 'center',
                                  gap: '8px',
                                  padding: '10px 15px',
                                  backgroundColor: hasAccess ? colors.primary : colors.grey,
                                  color: hasAccess ? 'white' : colors.text,
                                  borderRadius: '6px',
                                  cursor: isRequired ? 'not-allowed' : 'pointer',
                                  opacity: isRequired ? 0.7 : 1,
                                  fontSize: '14px',
                                  fontWeight: '500',
                                  transition: 'all 0.2s ease',
                                }}
                                onMouseEnter={(e) => {
                                  if (!isRequired) {
                                    e.currentTarget.style.backgroundColor = hasAccess ? colors.primaryDark : colors.border
                                  }
                                }}
                                onMouseLeave={(e) => {
                                  if (!isRequired) {
                                    e.currentTarget.style.backgroundColor = hasAccess ? colors.primary : colors.grey
                                  }
                                }}
                              >
                                <input
                                  type="checkbox"
                                  checked={hasAccess}
                                  onChange={() => !isRequired && toggleTabAccess(role, tab)}
                                  disabled={isRequired}
                                  style={{ cursor: isRequired ? 'not-allowed' : 'pointer' }}
                                />
                                {tab.charAt(0).toUpperCase() + tab.slice(1)}
                                {isRequired && <span style={{ fontSize: '11px', opacity: 0.8, marginLeft: '4px' }}>(Required)</span>}
                              </label>
                            )
                          })}
                        </div>
                      </div>
                    )
                  })}
              </div>
            )}
          </div>
        )

      case 'database':
        return (
          <div>
            <h3 style={{ fontSize: '20px', fontWeight: 'bold', color: colors.text, marginBottom: '20px' }}>
              Database Management
            </h3>

            {backupError && (
              <div
                style={{
                  backgroundColor: '#F2DEDE',
                  color: colors.error,
                  padding: '12px',
                  borderRadius: '6px',
                  marginBottom: '20px',
                  border: `1px solid ${colors.error}`,
                }}
              >
                {backupError}
              </div>
            )}

            {backupSuccess && (
              <div
                style={{
                  backgroundColor: '#DFF0D8',
                  color: colors.success,
                  padding: '12px',
                  borderRadius: '6px',
                  marginBottom: '20px',
                  border: `1px solid ${colors.success}`,
                }}
              >
                {backupSuccess}
              </div>
            )}

            <div
              style={{
                backgroundColor: colors.white,
                borderRadius: '8px',
                padding: '20px',
                border: `1px solid ${colors.border}`,
              }}
            >
              <div style={{ marginBottom: '20px' }}>
                <h4 style={{ fontSize: '16px', fontWeight: 'bold', color: colors.text, marginBottom: '10px' }}>
                  Database Backup
                </h4>
                <p style={{ color: colors.textSecondary, fontSize: '14px', marginBottom: '15px' }}>
                  Create a backup of the user database. Backups are saved in the data/backups directory with a timestamp.
                </p>
                <button
                  onClick={handleBackupDatabase}
                  disabled={backupLoading}
                  style={{
                    padding: '10px 20px',
                    backgroundColor: backupLoading ? colors.grey : colors.primary,
                    color: 'white',
                    border: 'none',
                    borderRadius: '6px',
                    cursor: backupLoading ? 'not-allowed' : 'pointer',
                    fontSize: '14px',
                    fontWeight: 'bold',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px',
                    opacity: backupLoading ? 0.6 : 1,
                  }}
                >
                  <Database size={16} />
                  {backupLoading ? 'Creating Backup...' : 'Create Database Backup'}
                </button>
              </div>
            </div>
          </div>
        )

      default:
        return null
    }
  }

  return (
    <div>
      {/* Tabs */}
      <div style={{ display: 'flex', gap: '10px', marginBottom: '20px', borderBottom: `2px solid ${colors.border}` }}>
        {tabs.map((tab) => {
          const Icon = tab.icon
          const isActive = activeTab === tab.id
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                padding: '12px 20px',
                backgroundColor: 'transparent',
                color: isActive ? colors.primary : colors.textSecondary,
                border: 'none',
                borderBottom: isActive ? `3px solid ${colors.primary}` : '3px solid transparent',
                cursor: 'pointer',
                fontSize: '14px',
                fontWeight: isActive ? 'bold' : 'normal',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                transition: 'all 0.2s ease',
              }}
            >
              <Icon size={18} />
              {tab.label}
            </button>
          )
        })}
      </div>

      {/* Tab Content */}
      {renderTabContent()}

      {/* Password Change Dialog */}
      <Dialog open={showPasswordDialog} onOpenChange={setShowPasswordDialog}>
        <DialogContent style={{ maxWidth: '500px' }}>
          <DialogHeader>
            <DialogTitle>Change Password</DialogTitle>
          </DialogHeader>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
            {passwordError && (
              <div
                style={{
                  backgroundColor: '#F2DEDE',
                  color: colors.error,
                  padding: '12px',
                  borderRadius: '6px',
                  border: `1px solid ${colors.error}`,
                }}
              >
                {passwordError}
              </div>
            )}
            <div>
              <label style={{ display: 'block', marginBottom: '5px', color: colors.text, fontWeight: 'bold' }}>
                Current Password *
              </label>
              <input
                type="password"
                value={passwordData.current}
                onChange={(e) => setPasswordData({ ...passwordData, current: e.target.value })}
                style={{
                  width: '100%',
                  padding: '8px 12px',
                  border: `1px solid ${colors.border}`,
                  borderRadius: '6px',
                  fontSize: '14px',
                }}
                required
              />
            </div>
            <div>
              <label style={{ display: 'block', marginBottom: '5px', color: colors.text, fontWeight: 'bold' }}>
                New Password *
              </label>
              <input
                type="password"
                value={passwordData.new}
                onChange={(e) => setPasswordData({ ...passwordData, new: e.target.value })}
                style={{
                  width: '100%',
                  padding: '8px 12px',
                  border: `1px solid ${colors.border}`,
                  borderRadius: '6px',
                  fontSize: '14px',
                }}
                required
              />
            </div>
            <div>
              <label style={{ display: 'block', marginBottom: '5px', color: colors.text, fontWeight: 'bold' }}>
                Confirm New Password *
              </label>
              <input
                type="password"
                value={passwordData.confirm}
                onChange={(e) => setPasswordData({ ...passwordData, confirm: e.target.value })}
                style={{
                  width: '100%',
                  padding: '8px 12px',
                  border: `1px solid ${colors.border}`,
                  borderRadius: '6px',
                  fontSize: '14px',
                }}
                required
              />
            </div>
            <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end', marginTop: '10px' }}>
              <button
                onClick={() => {
                  setShowPasswordDialog(false)
                  setPasswordData({ current: '', new: '', confirm: '' })
                  setPasswordError(null)
                }}
                style={{
                  padding: '10px 20px',
                  backgroundColor: colors.grey,
                  color: colors.text,
                  border: 'none',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontSize: '14px',
                }}
              >
                Cancel
              </button>
              <button
                onClick={handleChangePassword}
                disabled={!passwordData.current || !passwordData.new || !passwordData.confirm}
                style={{
                  padding: '10px 20px',
                  backgroundColor: colors.primary,
                  color: 'white',
                  border: 'none',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontSize: '14px',
                  opacity: !passwordData.current || !passwordData.new || !passwordData.confirm ? 0.6 : 1,
                }}
              >
                Change Password
              </button>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      {/* Create User Dialog */}
      <Dialog open={showCreateDialog} onOpenChange={setShowCreateDialog}>
        <DialogContent style={{ maxWidth: '500px' }}>
          <DialogHeader>
            <DialogTitle>Create New User</DialogTitle>
          </DialogHeader>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
            <div>
              <label style={{ display: 'block', marginBottom: '5px', color: colors.text, fontWeight: 'bold' }}>
                Username *
              </label>
              <input
                type="text"
                value={formData.username}
                onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                style={{
                  width: '100%',
                  padding: '8px 12px',
                  border: `1px solid ${colors.border}`,
                  borderRadius: '6px',
                  fontSize: '14px',
                }}
                required
              />
            </div>
            <div>
              <label style={{ display: 'block', marginBottom: '5px', color: colors.text, fontWeight: 'bold' }}>
                ID Number *
              </label>
              <input
                type="text"
                value={formData.id_number}
                onChange={(e) => setFormData({ ...formData, id_number: e.target.value })}
                style={{
                  width: '100%',
                  padding: '8px 12px',
                  border: `1px solid ${colors.border}`,
                  borderRadius: '6px',
                  fontSize: '14px',
                }}
                required
              />
            </div>
            <div>
              <label style={{ display: 'block', marginBottom: '5px', color: colors.text, fontWeight: 'bold' }}>
                Password *
              </label>
              <input
                type="password"
                value={formData.password}
                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                style={{
                  width: '100%',
                  padding: '8px 12px',
                  border: `1px solid ${colors.border}`,
                  borderRadius: '6px',
                  fontSize: '14px',
                }}
                required
              />
            </div>
            <div>
              <label style={{ display: 'block', marginBottom: '5px', color: colors.text, fontWeight: 'bold' }}>
                Role *
              </label>
              <select
                value={formData.role}
                onChange={(e) => setFormData({ ...formData, role: e.target.value as any })}
                style={{
                  width: '100%',
                  padding: '8px 12px',
                  border: `1px solid ${colors.border}`,
                  borderRadius: '6px',
                  fontSize: '14px',
                }}
              >
                <option value="OPERATOR">Operator</option>
                <option value="MAINTENANCE">Maintenance</option>
                <option value="ADMIN">Admin</option>
              </select>
            </div>
            <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end', marginTop: '10px' }}>
              <button
                onClick={() => setShowCreateDialog(false)}
                style={{
                  padding: '10px 20px',
                  backgroundColor: colors.grey,
                  color: colors.text,
                  border: 'none',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontSize: '14px',
                }}
              >
                Cancel
              </button>
              <button
                onClick={handleCreateUser}
                disabled={!formData.username || !formData.password || !formData.id_number}
                style={{
                  padding: '10px 20px',
                  backgroundColor: colors.primary,
                  color: 'white',
                  border: 'none',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontSize: '14px',
                  opacity: !formData.username || !formData.password || !formData.id_number ? 0.6 : 1,
                }}
              >
                Create User
              </button>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      {/* Edit User Dialog */}
      <Dialog open={showEditDialog} onOpenChange={setShowEditDialog}>
        <DialogContent style={{ maxWidth: '500px' }}>
          <DialogHeader>
            <DialogTitle>Edit User: {selectedUser?.username}</DialogTitle>
          </DialogHeader>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
            <div>
              <label style={{ display: 'block', marginBottom: '5px', color: colors.text, fontWeight: 'bold' }}>
                ID Number
              </label>
              <input
                type="text"
                value={formData.id_number}
                onChange={(e) => setFormData({ ...formData, id_number: e.target.value })}
                style={{
                  width: '100%',
                  padding: '8px 12px',
                  border: `1px solid ${colors.border}`,
                  borderRadius: '6px',
                  fontSize: '14px',
                }}
              />
            </div>
            <div>
              <label style={{ display: 'block', marginBottom: '5px', color: colors.text, fontWeight: 'bold' }}>
                New Password (leave blank to keep current)
              </label>
              <input
                type="password"
                value={formData.password}
                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                style={{
                  width: '100%',
                  padding: '8px 12px',
                  border: `1px solid ${colors.border}`,
                  borderRadius: '6px',
                  fontSize: '14px',
                }}
                placeholder="Leave blank to keep current password"
              />
            </div>
            <div>
              <label style={{ display: 'block', marginBottom: '5px', color: colors.text, fontWeight: 'bold' }}>
                Role
              </label>
              <select
                value={formData.role}
                onChange={(e) => setFormData({ ...formData, role: e.target.value as any })}
                style={{
                  width: '100%',
                  padding: '8px 12px',
                  border: `1px solid ${colors.border}`,
                  borderRadius: '6px',
                  fontSize: '14px',
                }}
              >
                <option value="OPERATOR">Operator</option>
                <option value="MAINTENANCE">Maintenance</option>
                <option value="ADMIN">Admin</option>
              </select>
            </div>
            <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end', marginTop: '10px' }}>
              <button
                onClick={() => setShowEditDialog(false)}
                style={{
                  padding: '10px 20px',
                  backgroundColor: colors.grey,
                  color: colors.text,
                  border: 'none',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontSize: '14px',
                }}
              >
                Cancel
              </button>
              <button
                onClick={handleEditUser}
                style={{
                  padding: '10px 20px',
                  backgroundColor: colors.primary,
                  color: 'white',
                  border: 'none',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontSize: '14px',
                }}
              >
                Save Changes
              </button>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      {/* Delete User Dialog */}
      <Dialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
        <DialogContent style={{ maxWidth: '400px' }}>
          <DialogHeader>
            <DialogTitle>Delete User</DialogTitle>
          </DialogHeader>
          <div>
            <p style={{ color: colors.text, marginBottom: '20px' }}>
              Are you sure you want to delete user <strong>{selectedUser?.username}</strong>? This action cannot be undone.
            </p>
            <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end' }}>
              <button
                onClick={() => setShowDeleteDialog(false)}
                style={{
                  padding: '10px 20px',
                  backgroundColor: colors.grey,
                  color: colors.text,
                  border: 'none',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontSize: '14px',
                }}
              >
                Cancel
              </button>
              <button
                onClick={handleDeleteUser}
                style={{
                  padding: '10px 20px',
                  backgroundColor: colors.error,
                  color: 'white',
                  border: 'none',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontSize: '14px',
                }}
              >
                Delete
              </button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  )
}
