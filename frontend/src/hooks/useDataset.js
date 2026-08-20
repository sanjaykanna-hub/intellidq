import { useState, useEffect } from 'react'
import { datasetService } from '../services/datasetService.js'

export function useDataset(datasetId) {
  const [dataset, setDataset] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!datasetId) return
    setLoading(true)
    datasetService.getDataset(datasetId)
      .then(data => { setDataset(data); setError(null) })
      .catch(err => setError(err.message || 'Failed to load dataset'))
      .finally(() => setLoading(false))
  }, [datasetId])

  return { dataset, loading, error }
}
