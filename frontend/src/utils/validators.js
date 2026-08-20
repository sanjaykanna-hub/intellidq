export function isValidEmail(email) {
  if (!email) return false
  const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
  return re.test(String(email).toLowerCase())
}

export function isValidPassword(password) {
  return password && password.length >= 8
}

export function passwordsMatch(p1, p2) {
  return p1 === p2
}

export function isAllowedFileType(file) {
  if (!file) return false
  const allowed = [
    'text/csv', 
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'application/vnd.ms-excel'
  ]
  if (allowed.includes(file.type)) return true
  const name = file.name.toLowerCase()
  return name.endsWith('.csv') || name.endsWith('.xlsx')
}

export function isWithinSizeLimit(file, maxMB = 100) {
  if (!file) return false
  const maxBytes = maxMB * 1024 * 1024
  return file.size <= maxBytes
}
