import React, { useState, useEffect } from 'react'
import { Upload, Search, MoreVertical, Database } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { datasetService } from '../services/datasetService.js'
import { LoadingSpinner } from '../components/common/LoadingSpinner.jsx'
import { ErrorAlert } from '../components/common/ErrorAlert.jsx'
import { EmptyState } from '../components/common/EmptyState.jsx'
import { StatusBadge } from '../components/status/StatusBadge.jsx'
import { formatDate, formatBytes } from '../utils/formatters.js'

export default function Datasets() {
  const [datasets, setDatasets] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [search, setSearch] = useState('')
  const [showUpload, setShowUpload] = useState(false)
  const [activeMenuId, setActiveMenuId] = useState(null)
  const navigate = useNavigate()

  const handleRename = async (e, ds) => {
    e.stopPropagation()
    setActiveMenuId(null)
    const newName = prompt('Enter new dataset name:', ds.name)
    if (newName && newName.trim() && newName.trim() !== ds.name) {
      try {
        await datasetService.renameDataset(ds.id, newName.trim())
        fetchDatasets()
      } catch (err) {
        alert(err.message || 'Failed to rename dataset')
      }
    }
  }

  const handleDelete = async (e, ds) => {
    e.stopPropagation()
    setActiveMenuId(null)
    if (confirm(`Are you sure you want to delete dataset "${ds.name}"?`)) {
      try {
        await datasetService.deleteDataset(ds.id)
        fetchDatasets()
      } catch (err) {
        alert(err.message || 'Failed to delete dataset')
      }
    }
  }


  useEffect(() => {
    fetchDatasets()
  }, [])

  const fetchDatasets = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await datasetService.getDatasets()
      const data = Array.isArray(res) ? res : (res.data || [])
      setDatasets(data)
    } catch (err) {
      setError(err.message || 'Failed to load datasets')
    } finally {
      setLoading(false)
    }
  }


  const filteredDatasets = datasets.filter(ds => 
    ds.name.toLowerCase().includes(search.toLowerCase()) || 
    (ds.description && ds.description.toLowerCase().includes(search.toLowerCase()))
  )

  return (
    <div className="space-y-6 h-full flex flex-col">
      <div className="flex justify-between items-center">
        <h1 className="text-2xl font-semibold text-white">Datasets</h1>
        <button 
          onClick={() => setShowUpload(true)}
          className="flex items-center gap-2 bg-accent hover:bg-accent-hover text-white px-4 py-2 rounded-md font-medium shadow-sm"
        >
          <Upload className="w-4 h-4" />
          Upload Dataset
        </button>
      </div>

      <div className="flex justify-between items-center bg-surface p-4 rounded-lg border border-surface-border">
        <div className="relative w-96">
          <Search className="w-5 h-5 absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-500" />
          <input
            type="text"
            placeholder="Search datasets..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            className="w-full bg-surface-elevated border border-surface-border rounded-md pl-10 pr-4 py-2 text-sm focus:outline-none focus:border-accent text-white"
          />
        </div>
      </div>

      <div className="flex-1 bg-surface rounded-lg border border-surface-border overflow-hidden flex flex-col">
        {loading ? (
          <div className="flex-1 flex items-center justify-center">
            <LoadingSpinner />
          </div>
        ) : error ? (
          <div className="p-4">
            <ErrorAlert message={error} onRetry={fetchDatasets} />
          </div>
        ) : datasets.length === 0 ? (
          <div className="flex-1 flex items-center justify-center">
            <EmptyState 
              title="No datasets found" 
              description="You haven't uploaded any datasets yet. Click the upload button to get started." 
              action={
                <button onClick={() => setShowUpload(true)} className="mt-4 bg-accent hover:bg-accent-hover text-white px-4 py-2 rounded-md font-medium">
                  Upload Dataset
                </button>
              }
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="data-table w-full">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Description</th>
                  <th>Versions</th>
                  <th>Status</th>
                  <th>Created</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredDatasets.map(ds => (
                  <tr key={ds.id} className="cursor-pointer group" onClick={() => navigate(`/datasets/${ds.id}`)}>
                    <td>
                      <div className="flex items-center gap-3">
                        <div className="p-2 bg-surface-elevated rounded">
                          <Database className="w-4 h-4 text-accent" />
                        </div>
                        <span className="font-medium text-white">{ds.name}</span>
                      </div>
                    </td>
                    <td className="text-gray-400 max-w-xs truncate">{ds.description || '-'}</td>
                    <td><span className="px-2 py-1 bg-surface-elevated rounded text-xs text-gray-300">{ds.version_count || 1}</span></td>
                    <td><StatusBadge status={ds.status || 'completed'} /></td>
                    <td className="text-gray-400">{formatDate(ds.created_at)}</td>
                    <td className="relative">
                      <button 
                        className="p-1.5 text-gray-500 hover:text-white rounded hover:bg-surface-elevated" 
                        onClick={(e) => { 
                          e.stopPropagation(); 
                          setActiveMenuId(activeMenuId === ds.id ? null : ds.id);
                        }}
                      >
                        <MoreVertical className="w-4 h-4" />
                      </button>
                      {activeMenuId === ds.id && (
                        <div className="absolute right-2 top-10 bg-surface-elevated border border-surface-border rounded shadow-lg z-10 w-24 py-1">
                          <button 
                            onClick={(e) => handleRename(e, ds)}
                            className="block w-full text-left px-3 py-1.5 text-xs text-gray-300 hover:text-white hover:bg-surface-border font-medium"
                          >
                            Rename
                          </button>
                          <button 
                            onClick={(e) => handleDelete(e, ds)}
                            className="block w-full text-left px-3 py-1.5 text-xs text-red-400 hover:text-red-300 hover:bg-surface-border font-medium"
                          >
                            Delete
                          </button>
                        </div>
                      )}
                    </td>

                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {showUpload && <UploadModal onClose={() => setShowUpload(false)} onSuccess={fetchDatasets} />}
    </div>
  )
}

function UploadModal({ onClose, onSuccess }) {
  const [file, setFile] = useState(null)
  const [name, setName] = useState('')
  const [desc, setDesc] = useState('')
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!file || !name) return
    setUploading(true)
    setError('')
    try {
      await datasetService.uploadDataset(file, name, desc)
      onSuccess()
      onClose()
    } catch (err) {
      setError(err.message || 'Upload failed')
      setUploading(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center">
      <div className="bg-surface border border-surface-border rounded-lg shadow-xl w-full max-w-md p-6">
        <h2 className="text-lg font-semibold text-white mb-4">Upload Dataset</h2>
        <form onSubmit={handleSubmit} className="space-y-4">
          {error && <div className="text-red-500 text-sm bg-red-500/10 p-2 rounded">{error}</div>}
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1">Dataset Name</label>
            <input required value={name} onChange={e => setName(e.target.value)} className="w-full bg-surface-elevated border border-surface-border rounded px-3 py-2 text-white focus:border-accent outline-none" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1">Description (optional)</label>
            <textarea value={desc} onChange={e => setDesc(e.target.value)} className="w-full bg-surface-elevated border border-surface-border rounded px-3 py-2 text-white focus:border-accent outline-none" rows="2" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1">File (CSV or XLSX)</label>
            <input type="file" accept=".csv,.xlsx" required onChange={e => setFile(e.target.files[0])} className="w-full bg-surface-elevated border border-surface-border rounded px-3 py-2 text-sm text-gray-300 file:mr-4 file:py-1 file:px-3 file:rounded file:border-0 file:text-xs file:font-semibold file:bg-accent file:text-white hover:file:bg-accent-hover cursor-pointer" />
          </div>
          <div className="flex justify-end gap-3 mt-6">
            <button type="button" onClick={onClose} disabled={uploading} className="px-4 py-2 rounded text-sm font-medium text-gray-400 hover:text-white">Cancel</button>
            <button type="submit" disabled={uploading || !file || !name} className="px-4 py-2 bg-accent hover:bg-accent-hover text-white rounded text-sm font-medium disabled:opacity-50">
              {uploading ? 'Uploading...' : 'Upload'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
