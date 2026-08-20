import React from 'react'
import { getSeverityColor } from '../../utils/formatters.js'

export function SeverityBadge({ severity }) {
  const colorClass = getSeverityColor(severity || 'low')
  
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full border text-[10px] uppercase tracking-wider font-bold ${colorClass}`}>
      {severity || 'LOW'}
    </span>
  )
}
