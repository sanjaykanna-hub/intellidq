import React from 'react'
import { User, Settings as SettingsIcon, Shield, Info } from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'

export default function Settings() {
  const { user } = useAuth()

  return (
    <div className="max-w-4xl space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-white">Settings</h1>
        <p className="text-sm text-gray-400 mt-1">Manage your workspace preferences</p>
      </div>

      <div className="space-y-6">
        {/* Profile Section */}
        <section className="bg-surface border border-surface-border rounded-lg overflow-hidden">
          <div className="px-6 py-4 border-b border-surface-border bg-surface-elevated flex items-center gap-3">
            <User className="w-5 h-5 text-accent" />
            <h2 className="text-lg font-medium text-white">Profile Information</h2>
          </div>
          <div className="p-6 space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <label className="block text-sm font-medium text-gray-400 mb-1">Full Name</label>
                <div className="bg-surface-elevated px-4 py-2 rounded border border-surface-border text-white">
                  {user?.name || 'Demo User'}
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-400 mb-1">Email Address</label>
                <div className="bg-surface-elevated px-4 py-2 rounded border border-surface-border text-white">
                  {user?.email || 'user@example.com'}
                </div>
              </div>
            </div>
            <p className="text-xs text-gray-500 mt-2">Profile editing is disabled in the current beta version.</p>
          </div>
        </section>

        {/* Analysis Defaults */}
        <section className="bg-surface border border-surface-border rounded-lg overflow-hidden">
          <div className="px-6 py-4 border-b border-surface-border bg-surface-elevated flex items-center gap-3">
            <SettingsIcon className="w-5 h-5 text-accent" />
            <h2 className="text-lg font-medium text-white">Analysis Defaults</h2>
          </div>
          <div className="p-6">
            <h3 className="text-sm font-medium text-gray-300 mb-4">Quality Score Weights</h3>
            <div className="space-y-3">
              {[
                { name: 'Completeness', weight: '30%' },
                { name: 'Validity', weight: '25%' },
                { name: 'Uniqueness', weight: '20%' },
                { name: 'Consistency', weight: '15%' },
                { name: 'Freshness', weight: '10%' }
              ].map(w => (
                <div key={w.name} className="flex items-center justify-between py-2 border-b border-surface-border last:border-0">
                  <span className="text-sm text-gray-300">{w.name}</span>
                  <span className="text-sm font-mono text-accent">{w.weight}</span>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* About Section */}
        <section className="bg-surface border border-surface-border rounded-lg overflow-hidden">
          <div className="px-6 py-4 border-b border-surface-border bg-surface-elevated flex items-center gap-3">
            <Info className="w-5 h-5 text-accent" />
            <h2 className="text-lg font-medium text-white">About IntelliDQ</h2>
          </div>
          <div className="p-6">
            <div className="flex flex-col gap-2 text-sm text-gray-400">
              <div className="flex justify-between py-2 border-b border-surface-border">
                <span>Version</span>
                <span className="text-white font-mono">0.1.0-beta</span>
              </div>
              <div className="flex justify-between py-2 border-b border-surface-border">
                <span>Environment</span>
                <span className="text-white">Production</span>
              </div>
              <div className="flex justify-between py-2">
                <span>License</span>
                <span className="text-white">Enterprise Trial</span>
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>
  )
}
