import React, { useState, useEffect } from 'react'
import { Filter, Search } from 'lucide-react'
import { incidentService } from '../services/incidentService.js'
import { LoadingSpinner } from '../components/common/LoadingSpinner.jsx'
import { ErrorAlert } from '../components/common/ErrorAlert.jsx'
import { EmptyState } from '../components/common/EmptyState.jsx'
import { SeverityBadge } from '../components/status/SeverityBadge.jsx'
import { StatusBadge } from '../components/status/StatusBadge.jsx'
import { formatDate } from '../utils/formatters.js'

export default function Incidents() {
  const [incidents, setIncidents] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  
  useEffect(() => {
    fetchIncidents()
  }, [])

  const fetchIncidents = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await incidentService.getIncidents()
      const data = Array.isArray(res) ? res : (res?.data || [])
      setIncidents(data)
    } catch (err) {
      setError(err.message || 'Failed to load incidents')
    } finally {
      setLoading(false)
    }
  }


  return (
    <div className="space-y-6 h-full flex flex-col">
      <div className="flex justify-between items-center">
        <h1 className="text-2xl font-semibold text-white">Incidents</h1>
      </div>

      <div className="flex gap-4 bg-surface p-4 rounded-lg border border-surface-border">
        <div className="relative flex-1 max-w-md">
          <Search className="w-5 h-5 absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-500" />
          <input
            type="text"
            placeholder="Search incidents..."
            className="w-full bg-surface-elevated border border-surface-border rounded-md pl-10 pr-4 py-2 text-sm focus:outline-none focus:border-accent text-white"
          />
        </div>
        <button className="flex items-center gap-2 bg-surface-elevated border border-surface-border hover:bg-border text-gray-300 px-4 py-2 rounded-md font-medium text-sm transition-colors">
          <Filter className="w-4 h-4" />
          Filter
        </button>
      </div>

      <div className="flex-1 bg-surface rounded-lg border border-surface-border overflow-hidden flex flex-col">
        {loading ? (
          <div className="flex-1 flex items-center justify-center"><LoadingSpinner /></div>
        ) : error ? (
          <div className="p-4"><ErrorAlert message={error} onRetry={fetchIncidents} /></div>
        ) : incidents.length === 0 ? (
          <div className="flex-1 flex items-center justify-center">
            <EmptyState title="No incidents" description="Your data is healthy. There are no incidents to display." />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="data-table w-full">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Title</th>
                  <th>Dataset</th>
                  <th>Severity</th>
                  <th>Status</th>
                  <th>Created</th>
                </tr>
              </thead>
              <tbody>
                {incidents.map(inc => (
                  <tr key={inc.id} className="cursor-pointer hover:bg-surface-elevated">
                    <td className="text-gray-400 font-mono text-xs">#{inc.id.substring(0,8)}</td>
                    <td className="font-medium text-white">{inc.title}</td>
                    <td className="text-gray-300">{inc.dataset_name || '-'}</td>
                    <td><SeverityBadge severity={inc.severity} /></td>
                    <td><StatusBadge status={inc.status} /></td>
                    <td className="text-gray-400">{formatDate(inc.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
