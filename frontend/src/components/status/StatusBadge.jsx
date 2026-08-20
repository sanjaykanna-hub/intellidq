import React from 'react'
import { getStatusColor } from '../../utils/formatters.js'

export function StatusBadge({ status }) {
  const s = String(status || 'unknown').toLowerCase()
  const dotColor = getStatusColor(s)
  
  return (
    <span className="inline-flex items-center gap-1.5 text-sm text-gray-300 capitalize">
      <span className={`w-2 h-2 rounded-full ${dotColor}`}></span>
      {s}
    </span>
  )
}
