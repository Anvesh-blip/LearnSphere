
import { useState } from 'react'
import './App.css'
import { API_URL } from './api'

import StudentDashboard from './components/StudentDashboard'
import InstructorDashboard from './components/InstructorDashboard'

function App() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [user, setUser] = useState(null)

  // Logout
  const handleLogout = () => {
    sessionStorage.removeItem('access_token')
    setUser(null)
    setEmail('')
    setPassword('')
    setError('')
  }

  // Login
  const handleLogin = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)

    try {
      const response = await fetch(
        `${API_URL}/auth/login`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            email: email,
            password: password,
          }),
        }
      )

      const data = await response.json()

      if (response.ok) {
        sessionStorage.setItem('access_token', data.access_token)

        const profileResponse = await fetch(
          `${API_URL}/users/me`,
          {
            headers: {
              Authorization: `Bearer ${data.access_token}`,
            },
          }
        )

        if (profileResponse.ok) {
          const profile = await profileResponse.json()

          setUser(profile)
        } else {
          sessionStorage.removeItem('access_token')
          setError('Profile could not be loaded.')
        }
      } else {
        setError(data.detail || 'Login failed. Please try again.')
      }
    } catch (error) {
      console.error('Login error:', error)
      sessionStorage.removeItem('access_token')
      setError('Unable to connect to the server. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  // Role-based dashboard routing
  if (user) {
    if (user.role === 'instructor') {
      return (
        <InstructorDashboard
          user={user}
          onLogout={handleLogout}
        />
      )
    }

    if (user.role === 'student') {
      return (
        <StudentDashboard
          user={user}
          onLogout={handleLogout}
        />
      )
    }

    return (
      <div className="login-container">
        <div className="login-card">
          <h2>Account Role Not Supported</h2>
          <p>Please contact the administrator.</p>
          <button onClick={handleLogout}>
            Sign Out
          </button>
        </div>
      </div>
    )
  }

  // Login page
  return (
    <div className="login-container">
      <div className="login-card">

        <h1>LearnSphere</h1>

        <p className="subtitle">
          Your learning journey starts here.
        </p>

        <h2>Welcome Back</h2>

        <p>Sign in to continue learning</p>

        {error && (
          <p style={{ color: 'red' }}>
            {error}
          </p>
        )}

        <form onSubmit={handleLogin}>

          <label>Email Address</label>

          <input
            type="email"
            placeholder="Enter your email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />

          <label>Password</label>

          <input
            type="password"
            placeholder="Enter your password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />

          <button type="submit" disabled={loading}>
            {loading ? 'Signing In...' : 'Sign In'}
          </button>

        </form>
      </div>
    </div>
  )
}

export default App

