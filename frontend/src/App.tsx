import './App.css'
import {getHealth} from './services/api'
import {useEffect, useState} from 'react'
import type {HealthResponse} from './services/api'

function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getHealth()
      .then(setHealth)
      .catch((err) => setError(err.message));
  }, []);

  return (
    <div>
      <h1>J.A.R.V.I.S.</h1>
      <p>System initialized.</p>

      <h2>System Status</h2>

      {error ? (
        <p>Backend offline: {error}</p>
      ) : health ? (
        <div>
          <p>Service: {health.service}</p>
          <p>Status: {health.status}</p>
          <p>Database: {health.database}</p>
          <p>Version: {health.version}</p>
        </div>
      ) : (
        <p> Connecting to backend...</p>
      )}
    </div>
  )
}

export default App
