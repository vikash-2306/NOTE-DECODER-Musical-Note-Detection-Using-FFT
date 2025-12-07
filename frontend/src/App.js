import React from 'react';
import UploadPanel from './components/UploadPanel';
import './styles.css';

function App() {
  return (
    <div className="app-container">
      <header className="app-header">
        🎵 <span className="highlight">Note Decoder</span> — FFT-based Musical Note Detector
      </header>
      <UploadPanel />
      <footer className="footer">
        © 2025 Note Decoder | Built with 💡 FastAPI + React
      </footer>
    </div>
  );
}

export default App;
