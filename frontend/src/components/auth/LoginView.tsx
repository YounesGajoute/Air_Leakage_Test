import { useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { Eye, EyeOff } from 'lucide-react'
import { useAuth } from '../../hooks/useAuth'
import VirtualKeyboard from './VirtualKeyboard'
import Header from '../ui/Header'

export default function LoginView() {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [showKeyboard, setShowKeyboard] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  const [activeField, setActiveField] = useState<'username' | 'password' | null>(null)
  const usernameRef = useRef<HTMLInputElement>(null)
  const passwordRef = useRef<HTMLInputElement>(null)
  const { login } = useAuth()
  const navigate = useNavigate()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setIsLoading(true)

    try {
      // Trim whitespace from username and password
      const trimmedUsername = username.trim()
      const trimmedPassword = password.trim()
      
      // Field-specific validation
      if (!trimmedUsername) {
        setError('Please enter your username')
        setIsLoading(false)
        setActiveField('username')
        usernameRef.current?.focus()
        return
      }
      
      if (!trimmedPassword) {
        setError('Please enter your password')
        setIsLoading(false)
        setActiveField('password')
        passwordRef.current?.focus()
        return
      }
      
      await login({ username: trimmedUsername, password: trimmedPassword })
      // Clear fields on successful login
      setUsername('')
      setPassword('')
      navigate('/')
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Invalid username or password. Please try again.'
      setError(errorMessage)
      // Clear fields on error for security (like login_tab.py)
      setUsername('')
      setPassword('')
      // Reset focus to username field after error
      setActiveField('username')
      usernameRef.current?.focus()
    } finally {
      setIsLoading(false)
    }
  }

  const handleKeyPress = (key: string) => {
    if (activeField === 'username') {
      setUsername(prev => prev + key)
    } else if (activeField === 'password') {
      setPassword(prev => prev + key)
    }
  }

  const handleBackspace = () => {
    if (activeField === 'username') {
      setUsername(prev => prev.slice(0, -1))
    } else if (activeField === 'password') {
      setPassword(prev => prev.slice(0, -1))
    }
  }

  const handleClear = () => {
    if (activeField === 'username') {
      setUsername('')
    } else if (activeField === 'password') {
      setPassword('')
    }
  }

  const handleFieldFocus = (field: 'username' | 'password') => {
    setActiveField(field)
    setShowKeyboard(true)
    setError(null) // Clear error when field receives focus
  }

  const handleFieldBlur = (e: React.FocusEvent<HTMLInputElement>) => {
    // Don't close keyboard if focus is moving to another input field or toggle button
    const relatedTarget = e.relatedTarget as HTMLElement
    if (relatedTarget && (
      relatedTarget.id === 'username' || 
      relatedTarget.id === 'password' ||
      relatedTarget.id === 'password-toggle' ||
      relatedTarget.closest('.keyboard-container')
    )) {
      return
    }
    
    // Delay to allow keyboard button clicks to register
    setTimeout(() => {
      // Check if either input is still focused
      if (document.activeElement?.id !== 'username' && document.activeElement?.id !== 'password') {
        setShowKeyboard(false)
        setActiveField(null)
      }
    }, 300)
  }

  const handleKeyboardEnter = async () => {
    // Move to next field or submit
    if (activeField === 'username') {
      passwordRef.current?.focus()
      setActiveField('password')
    } else if (activeField === 'password') {
      // Submit the form
      setError(null)
      setIsLoading(true)
      try {
        // Trim whitespace from username and password
        const trimmedUsername = username.trim()
        const trimmedPassword = password.trim()
        
        // Field-specific validation
        if (!trimmedUsername) {
          setError('Please enter your username')
          setIsLoading(false)
          setActiveField('username')
          usernameRef.current?.focus()
          return
        }
        
        if (!trimmedPassword) {
          setError('Please enter your password')
          setIsLoading(false)
          setActiveField('password')
          passwordRef.current?.focus()
          return
        }
        
        await login({ username: trimmedUsername, password: trimmedPassword })
        // Clear fields on successful login
        setUsername('')
        setPassword('')
        navigate('/')
      } catch (err) {
        const errorMessage = err instanceof Error ? err.message : 'Invalid username or password. Please try again.'
        setError(errorMessage)
        // Clear fields on error for security
        setUsername('')
        setPassword('')
        setActiveField('username')
        usernameRef.current?.focus()
      } finally {
        setIsLoading(false)
      }
    }
  }

  const togglePasswordVisibility = () => {
    setShowPassword(!showPassword)
  }

  return (
    <div className="min-h-screen flex flex-col bg-background">
      <Header />
      <div className="flex-1 flex items-center justify-center p-4">
        <div className="card max-w-md w-full">
          <h1 className="text-h1 mb-6 text-center">Air Leakage Test System</h1>
          
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label htmlFor="username" className="block text-label mb-2">
                Username
              </label>
              <div className="relative">
                <input
                  ref={usernameRef}
                  id="username"
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  onFocus={() => handleFieldFocus('username')}
                  onBlur={handleFieldBlur}
                  className="input-field touch-target-lg w-full"
                  required
                  autoFocus
                  autoComplete="username"
                  inputMode="none"
                />
              </div>
            </div>

            <div>
              <label htmlFor="password" className="block text-label mb-2">
                Password
              </label>
              <div className="relative">
                <input
                  ref={passwordRef}
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  onFocus={() => handleFieldFocus('password')}
                  onBlur={handleFieldBlur}
                  className="input-field touch-target-lg w-full pr-12"
                  required
                  autoComplete="current-password"
                  inputMode="none"
                />
                <button
                  id="password-toggle"
                  type="button"
                  onClick={togglePasswordVisibility}
                  onMouseDown={(e) => e.preventDefault()} // Prevent input blur
                  className="absolute right-3 top-1/2 -translate-y-1/2 p-2 touch-target-md hover:bg-primary/10 rounded-lg transition-colors"
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? (
                    <EyeOff className="w-5 h-5 text-gray-600" />
                  ) : (
                    <Eye className="w-5 h-5 text-gray-600" />
                  )}
                </button>
              </div>
            </div>

            {error && (
              <div className="bg-error/10 border border-error text-error px-4 py-3 rounded-lg">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={isLoading}
              className="btn-primary w-full touch-target-lg relative"
            >
              {isLoading ? (
                <span className="flex items-center justify-center gap-2">
                  <svg
                    className="animate-spin h-5 w-5"
                    xmlns="http://www.w3.org/2000/svg"
                    fill="none"
                    viewBox="0 0 24 24"
                  >
                    <circle
                      className="opacity-25"
                      cx="12"
                      cy="12"
                      r="10"
                      stroke="currentColor"
                      strokeWidth="4"
                    ></circle>
                    <path
                      className="opacity-75"
                      fill="currentColor"
                      d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                    ></path>
                  </svg>
                  Logging in...
                </span>
              ) : (
                'Login'
              )}
            </button>
          </form>
        </div>
      </div>

      {showKeyboard && (
        <div className="keyboard-container">
          <VirtualKeyboard
            onKeyPress={handleKeyPress}
            onBackspace={handleBackspace}
            onClear={handleClear}
            onEnter={handleKeyboardEnter}
            onClose={() => {
              setShowKeyboard(false)
              setActiveField(null)
              // Remove focus from inputs without triggering blur immediately
              if (usernameRef.current) {
                usernameRef.current.blur()
              }
              if (passwordRef.current) {
                passwordRef.current.blur()
              }
            }}
          />
        </div>
      )}
    </div>
  )
}

