import { Link } from 'react-router-dom'

export default function RegisterChooser() {
  return (
    <div style={{ padding: 24 }}>
      <h1>Register</h1>
      <p>Choose your account type.</p>
      <Link to="/register/employee">I'm an employee (candidate)</Link>
      <br />
      <Link to="/register/employer">I'm an employer</Link>
    </div>
  )
}