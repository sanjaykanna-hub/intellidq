import React from 'react'
import { NavLink } from 'react-router-dom'
import { LayoutDashboard, Database, AlertTriangle, Settings, LogOut } from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'

export default function AppLayout({ children }) {
  const { user, logout } = useAuth()

  const navItems = [
    { path: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { path: '/datasets', label: 'Datasets', icon: Database },
    { path: '/incidents', label: 'Incidents', icon: AlertTriangle },
    { path: '/settings', label: 'Settings', icon: Settings },
  ]

  return (
    <div className="flex h-screen bg-[#0f1117] text-gray-100 overflow-hidden">
      {/* Sidebar */}
      <aside className="w-60 bg-surface flex flex-col border-r border-surface-border">
        <div className="p-6 border-b border-surface-border flex flex-col gap-1">
          <h1 className="text-xl font-bold text-accent tracking-wide flex items-center gap-2">
            <div className="w-6 h-6 bg-accent rounded shadow-[0_0_10px_rgba(59,130,246,0.5)]"></div>
            IntelliDQ
          </h1>
          <p className="text-xs text-gray-400 font-medium">Data Quality Platform</p>
        </div>
        
        <nav className="flex-1 py-6 flex flex-col gap-2 px-3">
          {navItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                `flex items-center gap-3 px-4 py-2.5 rounded-md text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-accent/10 text-accent'
                    : 'text-gray-400 hover:text-gray-100 hover:bg-surface-elevated'
                }`
              }
            >
              <item.icon className="w-5 h-5" />
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="p-4 border-t border-surface-border text-xs text-gray-500 flex justify-between items-center">
          <span>v0.1.0</span>
          <span className="bg-surface-elevated px-2 py-1 rounded">Beta</span>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 bg-surface border-b border-surface-border flex items-center justify-between px-8">
          <div className="font-semibold text-gray-300">Workspace</div>
          <div className="flex items-center gap-4">
            <span className="text-sm text-gray-400">{user?.email || 'User'}</span>
            <button
              onClick={logout}
              className="text-gray-400 hover:text-red-400 transition-colors p-2 rounded-md hover:bg-surface-elevated"
              title="Logout"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </header>

        <main className="flex-1 overflow-auto p-8 relative">
          <div className="max-w-7xl mx-auto h-full">
            {children}
          </div>
        </main>
      </div>
    </div>
  )
}
