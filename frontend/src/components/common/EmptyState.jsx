import React from 'react'
import { Database } from 'lucide-react'

export function EmptyState({ title, description, action }) {
  return (
    <div className="flex flex-col items-center justify-center text-center p-8 max-w-sm mx-auto">
      <div className="w-16 h-16 bg-surface-elevated rounded-full flex items-center justify-center mb-4 text-gray-600">
        <Database className="w-8 h-8" />
      </div>
      <h3 className="text-lg font-medium text-white mb-2">{title}</h3>
      <p className="text-sm text-gray-400 mb-6">{description}</p>
      {action}
    </div>
  )
}
