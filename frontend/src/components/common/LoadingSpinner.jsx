import React from 'react'

export function LoadingSpinner({ size = 'md', label = 'Loading...' }) {
  const sizeClasses = {
    sm: 'w-4 h-4 border-2',
    md: 'w-8 h-8 border-3',
    lg: 'w-12 h-12 border-4'
  }
  
  const spinnerClass = sizeClasses[size] || sizeClasses.md

  return (
    <div className="flex flex-col items-center justify-center space-y-3">
      <div className={`${spinnerClass} border-accent border-t-transparent rounded-full animate-spin`} />
      {label && <p className="text-sm font-medium text-gray-400">{label}</p>}
    </div>
  )
}
