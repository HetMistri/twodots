import { useState } from 'react'
import { employeeApi } from '../../features/employee/api'

export default function Settings() {
  const [confirm, setConfirm] = useState(false)
  return (
    <div>
      <h1>Settings</h1>
      <button type="button" onClick={() => employeeApi.exportCsv()}>Export my data</button>
      <hr />
      <h2>Delete account</h2>
      <p>Account deletion has a 31-day grace period. You can cancel during that time.</p>
      {!confirm ? (
        <button type="button" onClick={() => setConfirm(true)}>Request deletion</button>
      ) : (
        <div>
          <p>Are you sure? This schedules deletion with a 31-day grace period.</p>
          <button type="button" onClick={async () => { await employeeApi.deletionRequest(); setConfirm(false) }}>Confirm</button>
          <button type="button" onClick={() => setConfirm(false)}>Cancel</button>
        </div>
      )}
      <button type="button" onClick={() => employeeApi.cancelDeletion()}>Cancel deletion</button>
    </div>
  )
}