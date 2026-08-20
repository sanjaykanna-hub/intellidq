import React from 'react'
import { getScoreColor } from '../../utils/formatters.js'

export function ScoreBadge({ score }) {
  if (score === null || score === undefined) {
    return (
      <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-surface-elevated text-gray-400 border border-surface-border">
        N/A
      </span>
    )
  }

  const colorClass = getScoreColor(score)
  let label = 'Critical'
  if (score >= 80) label = 'Healthy'
  else if (score >= 60) label = 'Warning'

  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded border text-xs font-semibold ${colorClass}`}>
      {score}% <span className="ml-1.5 opacity-80 font-medium">{label}</span>
    </span>
  )
}
