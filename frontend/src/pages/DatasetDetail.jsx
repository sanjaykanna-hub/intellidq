import React, { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { ArrowLeft, HardDrive, FileText, Calendar, ShieldAlert, AlertTriangle, CheckCircle, HelpCircle, Activity, Play, BarChart2, Upload } from 'lucide-react'

import { LoadingSpinner } from '../components/common/LoadingSpinner.jsx'
import { ErrorAlert } from '../components/common/ErrorAlert.jsx'
import { ScoreBadge } from '../components/status/ScoreBadge.jsx'
import { SeverityBadge } from '../components/status/SeverityBadge.jsx'
import { StatusBadge } from '../components/status/StatusBadge.jsx'
import { formatBytes, formatDateTime, formatPercent, getScoreColor } from '../utils/formatters.js'
import { datasetService } from '../services/datasetService.js'
import { qualityService } from '../services/qualityService.js'

import { apiClient } from '../services/api.js'

// Recharts imports for automated EDA
import { 
  ResponsiveContainer, RadarChart, PolarGrid, PolarAngleAxis, Radar,
  BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid
} from 'recharts'

export default function DatasetDetail() {
  const { id } = useParams()
  
  // Data State
  const [dataset, setDataset] = useState(null)
  const [versions, setVersions] = useState([])
  const [selectedVersionId, setSelectedVersionId] = useState('')
  const [versionDetail, setVersionDetail] = useState(null)
  const [showUploadVersion, setShowUploadVersion] = useState(false)

  
  const [qualityResult, setQualityResult] = useState(null)
  const [qualityIssues, setQualityIssues] = useState([])
  const [recommendations, setRecommendations] = useState([])
  const [anomalyResult, setAnomalyResult] = useState(null)
  const [anomalyAlg, setAnomalyAlg] = useState('isolation_forest')
  
  const [driftResults, setDriftResults] = useState([])
  const [driftRefId, setDriftRefId] = useState('')
  
  // Loading & Error States
  const [loading, setLoading] = useState(true)
  const [tabLoading, setTabLoading] = useState(false)
  const [analyzing, setAnalyzing] = useState(false)
  const [error, setError] = useState(null)
  const [activeTab, setActiveTab] = useState('overview')

  const tabs = [
    { id: 'overview', label: 'Overview' },
    { id: 'profile', label: 'Profile' },
    { id: 'quality', label: 'Quality' },
    { id: 'anomalies', label: 'Anomalies' },
    { id: 'drift', label: 'Drift' }
  ]

  useEffect(() => {
    fetchInitialData()
  }, [id])

  useEffect(() => {
    if (selectedVersionId) {
      fetchTabContent()
    }
  }, [activeTab, selectedVersionId])

  const fetchInitialData = async () => {
    setLoading(true)
    setError(null)
    try {
      const dsData = await datasetService.getDataset(id)
      setDataset(dsData)
      setVersions(dsData.versions || [])
      
      const latestId = dsData.latest_version?.id || ''
      setSelectedVersionId(latestId)
    } catch (err) {
      setError(err.message || 'Failed to load dataset details.')
    } finally {
      setLoading(false)
    }
  };

  const fetchTabContent = async () => {
    setTabLoading(true)
    try {
      if (activeTab === 'overview' || activeTab === 'quality') {
        try {
          const qRes = await qualityService.getQualityResult(id, selectedVersionId)
          setQualityResult(qRes)
          
          const qIssues = await qualityService.getQualityIssues(id, selectedVersionId)
          setQualityIssues(qIssues)
          
          const recsRes = await apiClient.get(`/datasets/${id}/recommendations`, {
            params: { version_id: selectedVersionId }
          })
          setRecommendations(recsRes.data || [])
        } catch (err) {
          setQualityResult(null)
          setQualityIssues([])
          setRecommendations([])
        }
      }
      
      if (activeTab === 'profile') {
        const vDetail = await datasetService.getVersionDetail(id, selectedVersionId)
        setVersionDetail(vDetail)
      }
      
      if (activeTab === 'anomalies') {
        try {
          const aRes = await apiClient.get(`/datasets/${id}/anomalies`, {
            params: { version_id: selectedVersionId }
          })
          setAnomalyResult(aRes.data)
        } catch (err) {
          setAnomalyResult(null)
        }
      }

      if (activeTab === 'drift') {
        if (driftRefId) {
          try {
            const dRes = await apiClient.get(`/datasets/${id}/drift`, {
              params: {
                reference_version_id: driftRefId,
                current_version_id: selectedVersionId
              }
            })
            setDriftResults(dRes.data || [])
          } catch (err) {
            setDriftResults([])
          }
        } else {
          setDriftResults([])
        }
      }
    } catch (err) {
      console.error('Error fetching tab data:', err)
    } finally {
      setTabLoading(false)
    }
  };

  const handleRunAnalysis = async () => {
    setAnalyzing(true)
    try {
      await datasetService.analyzeDataset(id, {
        version_id: selectedVersionId,
        detect_anomalies: true,
        detect_drift: !!driftRefId,
        reference_version_id: driftRefId ? parseInt(driftRefId) : null
      })
      await fetchTabContent()
    } catch (err) {
      alert(err.message || 'Failed to execute analysis.')
    } finally {
      setAnalyzing(false)
    }
  };

  if (loading) return <div className="h-full flex items-center justify-center"><LoadingSpinner size="lg" label="Loading dataset..." /></div>
  if (error) return <div className="p-4"><ErrorAlert message={error} onRetry={fetchInitialData} /></div>
  if (!dataset) return <div className="p-4 text-gray-400">Dataset not found</div>

  const currentVersion = versions.find(v => v.id === selectedVersionId) || dataset.latest_version

  // Radar data format for Quality Radar Chart
  const radarData = qualityResult ? [
    { name: 'Completeness', score: qualityResult.completeness_score },
    { name: 'Validity', score: qualityResult.validity_score },
    { name: 'Consistency', score: qualityResult.consistency_score },
    { name: 'Uniqueness', score: qualityResult.uniqueness_score },
    { name: 'Outliers', score: qualityResult.distribution_health_score },
    { name: 'ML Readiness', score: qualityResult.ml_readiness_score }
  ] : []

  return (
    <div className="flex flex-col h-full space-y-6">
      {/* Header */}
      <div className="flex items-start gap-4">
        <Link to="/datasets" className="p-2 mt-1 hover:bg-surface-elevated rounded-md text-gray-400 hover:text-white transition-colors border border-transparent hover:border-surface-border">
          <ArrowLeft className="w-5 h-5" />
        </Link>
        <div className="flex-1">
          <div className="flex flex-col md:flex-row md:justify-between md:items-start gap-4">
            <div>
              <h1 className="text-2xl font-bold text-white flex items-center gap-3">
                {dataset.name}
                <span className="text-xs px-2 py-1 bg-surface-elevated border border-surface-border rounded-md text-gray-400 font-normal">
                  Version {currentVersion?.version_number || '1'}
                </span>
              </h1>
              <p className="text-gray-400 mt-1">{dataset.description || 'No description provided.'}</p>
            </div>
            
            <div className="flex flex-wrap gap-3">
              {versions.length > 1 && (
                <div className="flex items-center gap-2">
                  <span className="text-xs text-gray-400">View Version:</span>
                  <select 
                    value={selectedVersionId} 
                    onChange={(e) => setSelectedVersionId(parseInt(e.target.value))}
                    className="bg-surface-elevated border border-surface-border text-sm text-white rounded px-3 py-1.5 focus:outline-none focus:border-accent"
                  >
                    {versions.map(v => (
                      <option key={v.id} value={v.id}>Version {v.version_number} ({v.file_format.toUpperCase()})</option>
                    ))}
                  </select>
                </div>
              )}
              
              <button 
                onClick={() => setShowUploadVersion(true)}
                className="flex items-center gap-2 bg-surface border border-surface-border hover:bg-surface-elevated text-white px-4 py-1.5 rounded text-sm font-semibold transition-colors"
              >
                <Upload className="w-4 h-4" />
                Upload New Version
              </button>

              <button 
                onClick={handleRunAnalysis}
                disabled={analyzing}
                className="flex items-center gap-2 bg-accent hover:bg-accent-hover disabled:bg-accent/40 text-white px-4 py-1.5 rounded text-sm font-semibold transition-colors"
              >
                <Play className="w-4 h-4" />
                {analyzing ? 'Analyzing...' : 'Analyze Dataset'}
              </button>

            </div>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="border-b border-surface-border">
        <nav className="flex space-x-1 overflow-x-auto hide-scrollbar" aria-label="Tabs">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`
                whitespace-nowrap py-3 px-4 border-b-2 font-semibold text-sm transition-colors
                ${activeTab === tab.id
                  ? 'border-accent text-accent'
                  : 'border-transparent text-gray-400 hover:text-gray-200 hover:border-gray-600'
                }
              `}
            >
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Content Area */}
      <div className="flex-1 overflow-y-auto pb-8">
        {tabLoading ? (
          <div className="h-64 flex items-center justify-center"><LoadingSpinner size="md" label="Loading data..." /></div>
        ) : (
          <>
            {/* Tab: Overview */}
            {activeTab === 'overview' && (
              <div className="space-y-6">
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                  <MetadataCard icon={HardDrive} label="File Size" value={formatBytes(currentVersion?.file_size_bytes || 0)} />
                  <MetadataCard icon={FileText} label="Rows" value={currentVersion?.row_count?.toLocaleString() || '0'} />
                  <MetadataCard icon={FileText} label="Columns" value={currentVersion?.column_count?.toLocaleString() || '0'} />
                  <MetadataCard icon={Calendar} label="Uploaded At" value={formatDateTime(currentVersion?.created_at)} />
                </div>

                {qualityResult ? (
                  <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
                    {/* Radar Chart */}
                    <div className="bg-surface rounded-lg p-6 border border-surface-border flex flex-col items-center">
                      <h2 className="text-gray-400 text-sm font-medium uppercase tracking-wider mb-2">Quality Overview</h2>
                      <div className="w-full h-64 mt-2">
                        <ResponsiveContainer width="100%" height="100%">
                          <RadarChart cx="50%" cy="50%" outerRadius="80%" data={radarData}>
                            <PolarGrid stroke="#2d3144" />
                            <PolarAngleAxis dataKey="name" tick={{ fill: '#9ca3af', fontSize: 11 }} />
                            <Radar name="Quality" dataKey="score" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.25} />
                          </RadarChart>
                        </ResponsiveContainer>
                      </div>
                      <div className="mt-4 flex items-center gap-2">
                        <span className="text-xs text-gray-500">Overall Health Score:</span>
                        <ScoreBadge score={qualityResult.overall_score} />
                      </div>
                    </div>
                    
                    {/* Dimension Health list */}
                    <div className="xl:col-span-2 bg-surface rounded-lg p-6 border border-surface-border space-y-4">
                      <h3 className="text-lg font-semibold text-white">Quality Dimensions</h3>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <DimensionRow label="Completeness" score={qualityResult.completeness_score} />
                        <DimensionRow label="Validity" score={qualityResult.validity_score} />
                        <DimensionRow label="Consistency" score={qualityResult.consistency_score} />
                        <DimensionRow label="Uniqueness" score={qualityResult.uniqueness_score} />
                        <DimensionRow label="Outlier Health" score={qualityResult.distribution_health_score} />
                        <DimensionRow label="ML Readiness" score={qualityResult.ml_readiness_score} />
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="bg-surface border border-surface-border rounded-lg p-12 text-center flex flex-col items-center justify-center">
                    <HelpCircle className="w-12 h-12 text-gray-500 mb-4" />
                    <h3 className="text-lg font-semibold text-white mb-2">No Analysis Run Yet</h3>
                    <p className="text-gray-400 max-w-md mb-6">Quality scores, outlier checks, anomalies, and recommendations are available after triggering a dataset analysis.</p>
                    <button 
                      onClick={handleRunAnalysis}
                      disabled={analyzing}
                      className="bg-accent hover:bg-accent-hover text-white px-5 py-2 rounded font-semibold transition-colors flex items-center gap-2"
                    >
                      <Play className="w-4 h-4" />
                      Run Analysis Now
                    </button>
                  </div>
                )}
              </div>
            )}

            {/* Tab: Profile */}
            {activeTab === 'profile' && versionDetail && (
              <div className="space-y-6">
                {/* Columns Table */}
                <div className="bg-surface border border-surface-border rounded-lg overflow-hidden">
                  <div className="overflow-x-auto">
                    <table className="data-table w-full text-left">
                      <thead>
                        <tr>
                          <th className="w-16">#</th>
                          <th>Name</th>
                          <th>Type</th>
                          <th>Missing Values</th>
                          <th>Unique Values</th>
                          <th>Stats Summary</th>
                        </tr>
                      </thead>
                      <tbody>
                        {versionDetail.columns.map((col, idx) => (
                          <tr key={col.id}>
                            <td className="text-gray-500 font-mono text-xs">{idx + 1}</td>
                            <td className="font-semibold text-white">{col.name}</td>
                            <td>
                              <span className="text-xs px-2 py-0.5 rounded bg-surface-elevated text-gray-400 font-mono">
                                {col.inferred_type}
                              </span>
                            </td>
                            <td>
                              <div className="flex items-center gap-2">
                                <div className="w-24 bg-surface-elevated rounded-full h-2 overflow-hidden">
                                  <div className="bg-status-critical h-full" style={{ width: `${col.null_pct * 100}%` }} />
                                </div>
                                <span className="text-xs text-gray-400">
                                  {col.null_count.toLocaleString()} ({formatPercent(col.null_pct * 100)})
                                </span>
                              </div>
                            </td>
                            <td>
                              <span className="text-xs text-gray-300">
                                {col.unique_count.toLocaleString()} ({formatPercent(col.unique_pct * 100)})
                              </span>
                            </td>
                            <td className="max-w-md text-xs text-gray-400 font-mono">
                              {col.inferred_type === 'numerical' && col.stats && (
                                <span>Min: {col.stats.min?.toFixed(2)} | Max: {col.stats.max?.toFixed(2)} | Mean: {col.stats.mean?.toFixed(2)}</span>
                              )}
                              {col.inferred_type === 'datetime' && col.stats && (
                                <span>Min: {col.stats.min?.split('T')[0]} | Max: {col.stats.max?.split('T')[0]}</span>
                              )}
                              {col.stats?.top_values && (
                                <span>Top: {col.stats.top_values.slice(0, 2).map(v => `"${v.value}" (${v.count})`).join(', ')}</span>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>

                {/* Automated EDA: Missing Values & Correlation Matrix */}
                <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
                  {/* Missing Values Bar Chart */}
                  {versionDetail.missing_values_by_column && Object.keys(versionDetail.missing_values_by_column).length > 0 && (
                    <div className="bg-surface border border-surface-border rounded-lg p-5">
                      <div className="flex items-center gap-2 mb-4">
                        <BarChart2 className="w-5 h-5 text-accent-light" />
                        <h3 className="text-base font-semibold text-white">Missing Values per Column</h3>
                      </div>
                      <div className="w-full h-64">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart
                            data={Object.entries(versionDetail.missing_values_by_column).map(([col, cnt]) => ({ name: col, count: cnt }))}
                            margin={{ top: 10, right: 10, left: -20, bottom: 20 }}
                          >
                            <CartesianGrid strokeDasharray="3 3" stroke="#2d3144" />
                            <XAxis dataKey="name" tick={{ fill: '#9ca3af', fontSize: 10 }} angle={-25} textAnchor="end" interval={0} height={40} />
                            <YAxis tick={{ fill: '#9ca3af', fontSize: 10 }} />
                            <Tooltip contentStyle={{ backgroundColor: '#21242f', borderColor: '#2d3144', color: '#fff' }} />
                            <Bar dataKey="count" fill="#ef4444" radius={[4, 4, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  )}

                  {/* Correlation Matrix Heatmap */}
                  {versionDetail.correlation_matrix && Object.keys(versionDetail.correlation_matrix).length > 1 && (
                    <div className="bg-surface border border-surface-border rounded-lg p-5">
                      <div className="flex items-center gap-2 mb-4">
                        <Activity className="w-5 h-5 text-accent-light" />
                        <h3 className="text-base font-semibold text-white">Numerical Correlation Heatmap</h3>
                      </div>
                      <div className="overflow-x-auto">
                        <table className="min-w-full border-collapse">
                          <thead>
                            <tr>
                              <th className="p-2 border border-surface-border bg-surface-elevated text-xs font-semibold text-gray-400">Column</th>
                              {Object.keys(versionDetail.correlation_matrix).map(col => (
                                <th key={col} className="p-2 border border-surface-border bg-surface-elevated text-xs font-semibold text-gray-400 text-center font-mono">{col}</th>
                              ))}
                            </tr>
                          </thead>
                          <tbody>
                            {Object.entries(versionDetail.correlation_matrix).map(([rowCol, corrMap]) => (
                              <tr key={rowCol}>
                                <td className="p-2 border border-surface-border text-xs text-gray-300 font-semibold font-mono bg-surface-elevated">{rowCol}</td>
                                {Object.entries(corrMap).map(([colCol, corrVal]) => {
                                  const val = Number(corrVal)
                                  const intensity = Math.abs(val)
                                  // Color mapping: Positive corr in green, Negative in red, close to 0 in transparent
                                  const cellBg = val > 0 
                                    ? `rgba(34, 197, 94, ${intensity * 0.4})` 
                                    : `rgba(239, 68, 68, ${intensity * 0.4})`
                                  return (
                                    <td 
                                      key={colCol} 
                                      style={{ backgroundColor: cellBg }}
                                      className="p-2 border border-surface-border text-center font-mono text-xs text-white"
                                      title={`Correlation between ${rowCol} and ${colCol}: ${val.toFixed(4)}`}
                                    >
                                      {val.toFixed(2)}
                                    </td>
                                  )
                                })}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Tab: Quality */}
            {activeTab === 'quality' && (
              <div className="space-y-6">
                {qualityResult ? (
                  <>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                      <ScoreCard label="Overall Score" score={qualityResult.overall_score} />
                      <ScoreCard label="Completeness" score={qualityResult.completeness_score} />
                      <ScoreCard label="Validity" score={qualityResult.validity_score} />
                      <ScoreCard label="Consistency" score={qualityResult.consistency_score} />
                    </div>

                    <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
                      <div className="xl:col-span-2 bg-surface border border-surface-border rounded-lg overflow-hidden">
                        <div className="px-5 py-4 border-b border-surface-border">
                          <h3 className="text-base font-semibold text-white">Detected Quality Issues</h3>
                        </div>
                        <div className="overflow-x-auto">
                          <table className="data-table w-full text-left">
                            <thead>
                              <tr>
                                <th>Severity</th>
                                <th>Issue Type</th>
                                <th>Column</th>
                                <th>Description</th>
                              </tr>
                            </thead>
                            <tbody>
                              {qualityIssues.map(issue => (
                                <tr key={issue.id}>
                                  <td><SeverityBadge severity={issue.severity} /></td>
                                  <td>
                                    <span className="text-xs px-2 py-0.5 rounded bg-surface-elevated text-gray-400 capitalize">
                                      {issue.issue_type}
                                    </span>
                                  </td>
                                  <td className="font-medium text-white">{issue.column_name || 'Dataset Global'}</td>
                                  <td className="text-gray-300">
                                    <p className="font-semibold text-white text-sm">{issue.title}</p>
                                    <p className="text-xs text-gray-400 mt-0.5">{issue.description}</p>
                                  </td>
                                </tr>
                              ))}
                              {qualityIssues.length === 0 && (
                                <tr>
                                  <td colSpan="4" className="text-center py-8 text-gray-500">No issues found. The dataset is fully healthy!</td>
                                </tr>
                              )}
                            </tbody>
                          </table>
                        </div>
                      </div>

                      <div className="bg-surface border border-surface-border rounded-lg p-5 space-y-4">
                        <h3 className="text-base font-semibold text-white">Recommendations</h3>
                        <div className="space-y-4 overflow-y-auto max-h-96">
                          {recommendations.map(rec => (
                            <div key={rec.id} className="p-3 bg-surface-elevated rounded-md border border-surface-border space-y-2">
                              <div className="flex justify-between items-start">
                                <h4 className="text-sm font-semibold text-white">{rec.title}</h4>
                                <SeverityBadge severity={rec.severity} />
                              </div>
                              <p className="text-xs text-gray-400">{rec.description}</p>
                              <div className="text-xs">
                                <p className="font-semibold text-accent-light">Action:</p>
                                <p className="text-gray-300">{rec.action}</p>
                              </div>
                            </div>
                          ))}
                          {recommendations.length === 0 && (
                            <div className="text-center py-8 text-gray-500 text-xs">No active recommendations.</div>
                          )}
                        </div>
                      </div>
                    </div>
                  </>
                ) : (
                  <div className="bg-surface border border-surface-border rounded-lg p-12 text-center flex flex-col items-center justify-center">
                    <HelpCircle className="w-12 h-12 text-gray-500 mb-4" />
                    <h3 className="text-lg font-semibold text-white mb-2">No Analysis Run</h3>
                    <p className="text-gray-400 max-w-md mb-6">Analyze this dataset version to view the quality metrics and issues.</p>
                  </div>
                )}
              </div>
            )}

            {/* Tab: Anomalies */}
            {activeTab === 'anomalies' && (
              <div className="space-y-6">
                {anomalyResult ? (
                  <>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                      <div className="bg-surface p-5 rounded-lg border border-surface-border">
                        <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Total Records</p>
                        <p className="text-2xl font-bold text-white mt-1">{currentVersion?.row_count?.toLocaleString() || '0'}</p>
                      </div>
                      <div className="bg-surface p-5 rounded-lg border border-surface-border">
                        <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Anomalies Detected</p>
                        <p className="text-2xl font-bold text-white mt-1">{anomalyResult.anomaly_count.toLocaleString()}</p>
                      </div>
                      <div className="bg-surface p-5 rounded-lg border border-surface-border">
                        <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Anomaly Rate</p>
                        <p className="text-2xl font-bold text-white mt-1">{formatPercent(anomalyResult.anomaly_pct * 100)}</p>
                      </div>
                    </div>

                    <div className="bg-surface border border-surface-border rounded-lg p-5">
                      <div className="flex justify-between items-center mb-4">
                        <div>
                          <h3 className="text-base font-semibold text-white">Anomalous Records</h3>
                          <p className="text-xs text-gray-400 mt-0.5">
                            An anomaly is an unusual observation and is not necessarily an incorrect record.
                          </p>
                        </div>
                        <div className="flex gap-2">
                          <select 
                            value={anomalyAlg}
                            onChange={(e) => setAnomalyAlg(e.target.value)}
                            className="bg-surface-elevated border border-surface-border text-xs text-white rounded px-2.5 py-1 focus:outline-none"
                          >
                            <option value="isolation_forest">Isolation Forest</option>
                            <option value="local_outlier_factor">Local Outlier Factor</option>
                          </select>
                        </div>
                      </div>

                      <div className="overflow-x-auto max-h-80 overflow-y-auto">
                        <table className="data-table w-full text-left">
                          <thead>
                            <tr>
                              <th>Record Index</th>
                              <th>Anomaly Status</th>
                              <th>Anomaly Score</th>
                              <th>Features Analyzed</th>
                            </tr>
                          </thead>
                          <tbody>
                            {anomalyResult.anomaly_indices.map(idx => (
                              <tr key={idx}>
                                <td className="font-mono text-white text-sm">Row #{idx}</td>
                                <td>
                                  <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold text-red-500 bg-red-500/10 border border-red-500/20">
                                    Anomaly
                                  </span>
                                </td>
                                <td className="text-gray-300 font-mono text-xs">{(anomalyResult.scores[idx] || 0).toFixed(4)}</td>
                                <td className="text-gray-400 text-xs truncate max-w-md">{anomalyResult.features_used.join(', ')}</td>
                              </tr>
                            ))}
                            {anomalyResult.anomaly_indices.length === 0 && (
                              <tr>
                                <td colSpan="4" className="text-center py-8 text-gray-500">No anomalies detected in the dataset.</td>
                              </tr>
                            )}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  </>
                ) : (
                  <div className="bg-surface border border-surface-border rounded-lg p-12 text-center flex flex-col items-center justify-center">
                    <HelpCircle className="w-12 h-12 text-gray-500 mb-4" />
                    <h3 className="text-lg font-semibold text-white mb-2">No Anomaly Data</h3>
                    <p className="text-gray-400 max-w-md mb-6">Analyze this dataset to run multivariate anomaly detection.</p>
                  </div>
                )}
              </div>
            )}

            {/* Tab: Drift */}
            {activeTab === 'drift' && (
              <div className="space-y-6">
                <div className="bg-surface border border-surface-border p-5 rounded-lg flex flex-col md:flex-row md:items-center gap-4">
                  <div className="flex-1">
                    <h3 className="text-base font-semibold text-white">Select Reference Version</h3>
                    <p className="text-xs text-gray-400 mt-0.5">Compare distributions of the current version with a reference baseline.</p>
                  </div>
                  <div className="flex gap-3">
                    <select 
                      value={driftRefId}
                      onChange={(e) => setDriftRefId(e.target.value)}
                      className="bg-surface-elevated border border-surface-border text-sm text-white rounded px-3 py-1.5 focus:outline-none"
                    >
                      <option value="">-- Choose Baseline --</option>
                      {versions
                        .filter(v => v.id !== selectedVersionId)
                        .map(v => (
                          <option key={v.id} value={v.id}>Version {v.version_number} ({v.file_format.toUpperCase()})</option>
                        ))}
                    </select>
                    <button 
                      onClick={fetchTabContent}
                      disabled={!driftRefId}
                      className="bg-accent hover:bg-accent-hover disabled:bg-accent/40 text-white text-sm px-4 py-1.5 rounded font-semibold transition-colors"
                    >
                      Compare
                    </button>
                  </div>
                </div>

                {driftResults.length > 0 ? (
                  <div className="bg-surface border border-surface-border rounded-lg overflow-hidden">
                    <table className="data-table w-full text-left">
                      <thead>
                        <tr>
                          <th>Feature Name</th>
                          <th>Drift Status</th>
                          <th>Severity</th>
                          <th>Drift Test</th>
                          <th>Drift Magnitude</th>
                          <th>P-Value / Shift Details</th>
                        </tr>
                      </thead>
                      <tbody>
                        {driftResults.map((drift, idx) => (
                          <tr key={idx}>
                            <td className="font-semibold text-white">{drift.column_name}</td>
                            <td>
                              {drift.drift_detected ? (
                                <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold text-red-500 bg-red-500/10 border border-red-500/20">
                                  Drifted
                                </span>
                              ) : (
                                <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold text-status-healthy bg-status-healthy/10 border border-status-healthy/20">
                                  Stable
                                </span>
                              )}
                            </td>
                            <td><SeverityBadge severity={drift.severity} /></td>
                            <td className="text-gray-400 font-mono text-xs">{drift.test_used}</td>
                            <td className="text-gray-300 font-mono text-xs">{(drift.drift_magnitude || 0).toFixed(4)}</td>
                            <td className="text-gray-400 font-mono text-xs">
                              {drift.drift_type === 'schema' ? (
                                <span className="text-accent-light font-semibold">{drift.evidence?.status === 'type_changed' ? `Type: ${drift.evidence?.expected_type} → ${drift.evidence?.current_type}` : drift.evidence?.status === 'removed' ? 'Removed from dataset' : 'New column added'}</span>
                              ) : (
                                drift.p_value !== null ? `p: ${drift.p_value.toFixed(6)}` : '-'
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div className="bg-surface border border-surface-border rounded-lg p-12 text-center flex flex-col items-center justify-center text-gray-500">
                    <Activity className="w-12 h-12 text-gray-500 mb-4" />
                    <p className="max-w-md">Choose a baseline version above and click 'Compare' to inspect data drift and schema changes.</p>
                  </div>
                )}
              </div>
            )}
          </>
        )}
      {showUploadVersion && (
        <UploadVersionModal 
          datasetId={id} 
          onClose={() => setShowUploadVersion(false)} 
          onSuccess={fetchInitialData} 
        />
      )}
      </div>
    </div>
  )
}


function UploadVersionModal({ datasetId, onClose, onSuccess }) {
  const [file, setFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!file) return
    setUploading(true)
    setError('')
    try {
      await datasetService.uploadVersion(datasetId, file)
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
        <h2 className="text-lg font-semibold text-white mb-4">Upload New Version</h2>
        <form onSubmit={handleSubmit} className="space-y-4">
          {error && <div className="text-red-500 text-sm bg-red-500/10 p-2 rounded">{error}</div>}
          <p className="text-xs text-gray-400">
            Upload a new version of the dataset. This file must be a CSV or Excel file matching the schema structure of the existing dataset.
          </p>
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1">File (CSV or XLSX)</label>
            <input 
              type="file" 
              accept=".csv,.xlsx" 
              required 
              onChange={e => setFile(e.target.files[0])} 
              className="w-full bg-surface-elevated border border-surface-border rounded px-3 py-2 text-sm text-gray-300 file:mr-4 file:py-1 file:px-3 file:rounded file:border-0 file:text-xs file:font-semibold file:bg-accent file:text-white hover:file:bg-accent-hover cursor-pointer" 
            />
          </div>
          <div className="flex justify-end gap-3 mt-6">
            <button 
              type="button" 
              onClick={onClose} 
              disabled={uploading} 
              className="px-4 py-2 rounded text-sm font-medium text-gray-400 hover:text-white"
            >
              Cancel
            </button>
            <button 
              type="submit" 
              disabled={uploading || !file} 
              className="px-4 py-2 bg-accent hover:bg-accent-hover text-white rounded text-sm font-medium disabled:opacity-50"
            >
              {uploading ? 'Uploading...' : 'Upload'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

function MetadataCard({ icon: Icon, label, value }) {
  return (
    <div className="bg-surface p-4 rounded-lg border border-surface-border flex items-start gap-4">
      <div className="p-2 bg-surface-elevated rounded-md text-gray-400"><Icon className="w-5 h-5" /></div>
      <div>
        <p className="text-xs font-medium text-gray-500 uppercase tracking-wider">{label}</p>
        <p className="text-lg font-semibold text-white mt-1">{value}</p>
      </div>
    </div>
  )
}

function ScoreCard({ label, score }) {
  const colorClass = getScoreColor(score)
  return (
    <div className="bg-surface p-5 rounded-lg border border-surface-border">
      <p className="text-xs font-medium text-gray-500 uppercase tracking-wider">{label}</p>
      <div className="flex items-baseline gap-2 mt-2">
        <span className="text-3xl font-bold text-white">{score.toFixed(0)}%</span>
        <span className={`text-xs px-2 py-0.5 rounded font-semibold border ${colorClass}`}>
          {score >= 80 ? 'Healthy' : score >= 60 ? 'Warning' : 'Critical'}
        </span>
      </div>
    </div>
  )
}

function DimensionRow({ label, score }) {
  const barColor = score >= 80 ? 'bg-status-healthy' : score >= 60 ? 'bg-status-warning' : 'bg-status-critical'
  return (
    <div className="space-y-1">
      <div className="flex justify-between text-xs font-semibold text-gray-400">
        <span>{label}</span>
        <span>{score.toFixed(0)}%</span>
      </div>
      <div className="w-full bg-surface-elevated h-2 rounded-full overflow-hidden border border-surface-border">
        <div className={`h-full ${barColor}`} style={{ width: `${score}%` }} />
      </div>
    </div>
  )
}

