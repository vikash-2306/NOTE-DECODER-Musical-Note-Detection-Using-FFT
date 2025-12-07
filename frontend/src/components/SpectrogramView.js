import React from 'react';

export default function SpectrogramView({ src }) {
  return (
    <div className="spectrogram">
      <h4>📊 Spectrogram</h4>
      <img src={src} alt="Spectrogram" style={{ maxWidth: '100%' }} />
    </div>
  );
}
