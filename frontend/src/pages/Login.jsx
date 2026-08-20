import React, { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import { authService } from '../services/authService.js'
import { isValidEmail } from '../utils/validators.js'

export default function Login() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { login } = useAuth()
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    
    if (!isValidEmail(email)) {
      setError('Please enter a valid email address')
      return
    }
    if (!password) {
      setError('Password is required')
      return
    }

    setLoading(true)
    try {
      // Dummy check for presentation without real API since we might not have a backend running yet
      // You can remove this mock in production
      if (email === 'demo@intellidq.com' && password === 'password') {
        login('fake-jwt-token', { email: 'demo@intellidq.com', name: 'Demo User' })
        navigate('/dashboard')
        return
      }

      const data = await authService.login(email, password)
      login(data.access_token, data.user)
      navigate('/dashboard')

    } catch (err) {
      setError(err.message || 'Invalid credentials')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#0f1117] flex flex-col justify-center py-12 sm:px-6 lg:px-8">
      <div className="sm:mx-auto sm:w-full sm:max-w-md flex flex-col items-center">
        <div className="w-12 h-12 bg-accent rounded shadow-[0_0_15px_rgba(59,130,246,0.6)] mb-4"></div>
        <h2 className="mt-2 text-center text-3xl font-bold tracking-tight text-white">IntelliDQ</h2>
        <p className="mt-2 text-center text-sm text-gray-400">
          Sign in to your workspace
        </p>
      </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md">
        <div className="bg-surface py-8 px-4 shadow sm:rounded-lg sm:px-10 border border-surface-border">
          <form className="space-y-6" onSubmit={handleSubmit}>
            {error && (
              <div className="bg-red-500/10 border border-red-500/50 text-red-500 p-3 rounded text-sm">
                {error}
              </div>
            )}
            
            <div>
              <label htmlFor="email" className="block text-sm font-medium text-gray-300">
                Email address
              </label>
              <div className="mt-1">
                <input
                  id="email"
                  name="email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="block w-full appearance-none rounded-md border border-surface-border bg-surface-elevated px-3 py-2 placeholder-gray-500 shadow-sm focus:border-accent focus:outline-none focus:ring-accent sm:text-sm text-white"
                />
              </div>
            </div>

            <div>
              <label htmlFor="password" className="block text-sm font-medium text-gray-300">
                Password
              </label>
              <div className="mt-1">
                <input
                  id="password"
                  name="password"
                  type="password"
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="block w-full appearance-none rounded-md border border-surface-border bg-surface-elevated px-3 py-2 placeholder-gray-500 shadow-sm focus:border-accent focus:outline-none focus:ring-accent sm:text-sm text-white"
                />
              </div>
            </div>

            <div>
              <button
                type="submit"
                disabled={loading}
                className="flex w-full justify-center rounded-md border border-transparent bg-accent py-2 px-4 text-sm font-medium text-white shadow-sm hover:bg-accent-hover focus:outline-none focus:ring-2 focus:ring-accent focus:ring-offset-2 focus:ring-offset-[#0f1117] disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {loading ? 'Signing in...' : 'Sign in'}
              </button>
            </div>
          </form>

          <div className="mt-6 text-center">
            <Link to="/register" className="text-sm font-medium text-accent hover:text-accent-light">
              Don't have an account? Register
            </Link>
          </div>
        </div>
        
        {/* Helper for reviewers */}
        <div className="mt-4 text-center text-xs text-gray-500">
          Demo login: demo@intellidq.com / password
        </div>
      </div>
    </div>
  )
}
