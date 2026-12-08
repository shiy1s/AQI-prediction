import { useEffect, useState } from "react";
import { Activity, Wind, BrainCircuit, MapPin, RefreshCw, Radio } from "lucide-react";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export default function App() {
  const [apiStatus, setApiStatus] = useState("checking");
  const [lastChecked, setLastChecked] = useState(null);

  async function checkBackend() {
    setApiStatus("checking");
    try {
      const response = await fetch(`${API_URL}/health`);
      if (!response.ok) throw new Error("API returned an error");
      const data = await response.json();
      setApiStatus(data.status === "ok" ? "connected" : "unavailable");
      setLastChecked(new Date());
    } catch {
      setApiStatus("unavailable");
      setLastChecked(new Date());
    }
  }

  useEffect(() => {
    checkBackend();
  }, []);

  const statusLabel = {
    checking: "Checking connection",
    connected: "Backend connected",
    unavailable: "Backend not reachable",
  }[apiStatus];

  return (
    <main className="app-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="AirSense AI home">
          <span className="brand-mark"><Wind size={21} /></span>
          <span>AirSense <b>AI</b></span>
        </a>
        <div className="topbar-right">
          <span className={`connection-dot ${apiStatus}`} />
          <span className="connection-label">{statusLabel}</span>
        </div>
      </header>

      <section className="hero">
        <div className="eyebrow"><Activity size={15} /> AIR QUALITY INTELLIGENCE</div>
        <h1>Understand the air.<br /><span>Make informed decisions.</span></h1>
        <p className="hero-copy">
          A platform for current air-quality observations and machine-learning
          predictions, built with transparent data and validated models.
        </p>
        <div className="hero-meta">
          <span><MapPin size={15} /> India · City monitoring</span>
          <span><Radio size={15} /> Live data connection in setup</span>
        </div>
      </section>

      <section className="status-grid" aria-label="Project component status">
        <article className="status-card">
          <div className="card-icon"><Radio size={19} /></div>
          <p className="card-kicker">LIVE DATA</p>
          <h2>Not connected</h2>
          <p>We will connect a verified air-quality provider before showing current readings.</p>
          <span className="badge pending">Integration pending</span>
        </article>
        <article className="status-card">
          <div className="card-icon"><BrainCircuit size={19} /></div>
          <p className="card-kicker">ML PREDICTION</p>
          <h2>Model validation pending</h2>
          <p>The trained model will be integrated after checking its features and preprocessing.</p>
          <span className="badge pending">Model not loaded</span>
        </article>
        <article className="status-card">
          <div className="card-icon"><Wind size={19} /></div>
          <p className="card-kicker">CITY EXPLORER</p>
          <h2>Coming next</h2>
          <p>Choose supported cities and explore their verified pollutant observations.</p>
          <span className="badge planned">Planned</span>
        </article>
      </section>

      <section className="setup-panel">
        <div>
          <p className="card-kicker">DEVELOPMENT STATUS</p>
          <h2>Building the foundation</h2>
          <p>We are setting up the API and interface first. No sample or fabricated AQI values are displayed.</p>
          <small>{lastChecked ? `Last connection check: ${lastChecked.toLocaleTimeString()}` : "Waiting for first connection check"}</small>
        </div>
        <button className="refresh-button" onClick={checkBackend} disabled={apiStatus === "checking"}>
          <RefreshCw size={16} className={apiStatus === "checking" ? "spin" : ""} />
          Check API
        </button>
      </section>

      <footer>
        <span>AirSense AI</span>
        <span>Built for clearer air-quality insights.</span>
      </footer>
    </main>
  );
}
