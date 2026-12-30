import { useState } from 'react'
import { employeeApi } from '../../features/employee/api'

export default function Preferences() {
  const [visibility, setVisibility] = useState(true)
  const [available, setAvailable] = useState(true)
  return (
    <div>
      <h1>Preferences</h1>
      <label><input type="checkbox" checked={visibility} onChange={(e) => setVisibility(e.target.checked)} /> Visible to employers</label>
      <label><input type="checkbox" checked={available} onChange={(e) => setAvailable(e.target.checked)} /> Available</label>
      <button type="button" onClick={() => employeeApi.visibility({ visibility, available })}>Save</button>
    </div>
  )
}