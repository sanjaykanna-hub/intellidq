import React from 'react'
import { AlertCircle, RefreshCw } from 'lucide-react'

export function ErrorAlert({ message, onRetry }) {
  return (
    <div className="bg-red-500/10 border border-red-500/20 rounded-lg p-4 flex items-start gap-3">
      <AlertCircle className="w-5 h-5 text-red-500 flex-shrink-0 mt-0.5" />
      <div className="flex-1">
        <h3 className="text-sm font-medium text-red-500 mb-1">Error</h3>
        <p className="text-sm text-red-400/90">{message || 'An unexpected error occurred.'}</p>
        
        {onRetry && (
          <button 
            onClick={onRetry}
            className="mt-3 flex items-center gap-1.5 text-xs font-medium text-red-400 hover:text-red-300 transition-colors bg-red-500/10 px-3 py-1.5 rounded-md"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Try again
          </button>
        )}
      </div>
    </div>
  )
}
