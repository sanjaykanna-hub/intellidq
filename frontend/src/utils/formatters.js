export function formatBytes(bytes, decimals = 2) {
  if (!+bytes) return '0 Bytes'
  const k = 1024
  const dm = decimals < 0 ? 0 : decimals
  const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB', 'PB', 'EB', 'ZB', 'YB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(dm))} ${sizes[i]}`
}

export function formatNumber(n) {
  if (n === null || n === undefined) return '-'
  return new Intl.NumberFormat().format(n)
}

export function formatPercent(n, decimals = 1) {
  if (n === null || n === undefined) return '-'
  return `${Number(n).toFixed(decimals)}%`
}

export function formatDate(dateStr) {
  if (!dateStr) return '-'
  return new Intl.DateTimeFormat('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric'
  }).format(new Date(dateStr))
}

export function formatDateTime(dateStr) {
  if (!dateStr) return '-'
  const d = new Date(dateStr)
  return new Intl.DateTimeFormat('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  }).format(d)
}

export function formatRelativeTime(dateStr) {
  if (!dateStr) return '-'
  const rtf = new Intl.RelativeTimeFormat('en', { numeric: 'auto' })
  const daysDifference = Math.round((new Date(dateStr) - new Date()) / (1000 * 60 * 60 * 24))
  return rtf.format(daysDifference, 'day')
}

export function getScoreColor(score) {
  if (score === null || score === undefined) return 'text-gray-400 bg-gray-500/10 border-gray-500/20'
  if (score >= 80) return 'text-status-healthy bg-status-healthy/10 border-status-healthy/20'
  if (score >= 60) return 'text-status-warning bg-status-warning/10 border-status-warning/20'
  return 'text-status-critical bg-status-critical/10 border-status-critical/20'
}

export function getSeverityColor(severity) {
  const s = String(severity).toLowerCase()
  if (s === 'critical') return 'text-red-500 bg-red-500/10 border-red-500/20'
  if (s === 'high') return 'text-orange-500 bg-orange-500/10 border-orange-500/20'
  if (s === 'medium') return 'text-yellow-500 bg-yellow-500/10 border-yellow-500/20'
  return 'text-blue-500 bg-blue-500/10 border-blue-500/20'
}

export function getStatusColor(status) {
  const s = String(status).toLowerCase()
  if (s === 'resolved' || s === 'completed') return 'bg-status-healthy'
  if (s === 'investigating' || s === 'running') return 'bg-status-warning'
  if (s === 'open' || s === 'failed') return 'bg-status-critical'
  return 'bg-gray-500' // closed / queued / unknown
}
