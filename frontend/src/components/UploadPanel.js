import React, { useState } from "react";
import axios from "axios";
import { motion } from "framer-motion";

const API_URL = "http://127.0.0.1:8000";

export default function UploadPanel() {
  const [file, setFile] = useState(null);
  const [filename, setFilename] = useState("");
  const [stem, setStem] = useState("other");
  const [processing, setProcessing] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const handleUpload = async () => {
    if (!file) return alert("Please choose a file.");
    try {
      const formData = new FormData();
      formData.append("file", file);
      const res = await axios.post(`${API_URL}/upload/`, formData);
      setFilename(res.data.filename);
      alert("✅ File uploaded successfully!");
    } catch (err) {
      console.error(err);
      alert("❌ Upload failed!");
    }
  };

  const handleProcess = async () => {
    if (!filename) return alert("Please upload a file first.");
    setProcessing(true);
    setError("");
    setResult(null);

    try {
      const formData = new FormData();
      formData.append("filename", filename);
      formData.append("stem", stem);

      const res = await axios.post(`${API_URL}/process/`, formData);
      setResult(res.data);
    } catch (err) {
      console.error(err);
      setError("❌ Error processing file. Check backend logs.");
    } finally {
      setProcessing(false);
    }
  };

  return (
    <div className="w-full flex flex-col items-center mt-10 space-y-6 text-white">
      <motion.h2
        className="text-2xl font-bold text-center"
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
      >
        🎧 Upload your audio file
      </motion.h2>

      {/* Upload section */}
      <div className="bg-purple-900/40 w-[90%] max-w-2xl text-center p-6 rounded-2xl shadow-lg">
        <input
          type="file"
          accept="audio/*"
          onChange={(e) => setFile(e.target.files[0])}
          className="text-sm text-gray-300 mb-3"
        />
        <div className="flex justify-center space-x-4">
          <button
            onClick={handleUpload}
            className="px-4 py-2 bg-blue-500 hover:bg-blue-600 rounded-lg font-semibold"
          >
            Upload
          </button>
          <select
            value={stem}
            onChange={(e) => setStem(e.target.value)}
            className="rounded-md bg-purple-800 text-white px-3 py-2"
          >
            <option value="other">other</option>
            <option value="piano">piano</option>
            <option value="vocals">vocals</option>
            <option value="bass">bass</option>
            <option value="drums">drums</option>
          </select>
          <button
            onClick={handleProcess}
            className="px-4 py-2 bg-cyan-400 hover:bg-cyan-500 rounded-lg font-semibold text-black"
          >
            Process
          </button>
        </div>
      </div>

      {/* Loading animation */}
      {processing && (
        <motion.div
          className="flex flex-col items-center space-y-3 mt-10"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
        >
          <div className="w-16 h-16 border-4 border-t-transparent border-purple-400 rounded-full animate-spin"></div>
          <p className="text-lg font-semibold text-purple-300">
            🎶 Processing your audio... please wait
          </p>
        </motion.div>
      )}

      {/* Error message */}
      {error && (
        <p className="text-red-400 font-semibold bg-red-900/30 px-4 py-2 rounded-lg">
          {error}
        </p>
      )}

      {/* Results */}
      {result && !processing && (
        <motion.div
          className="w-[90%] max-w-3xl bg-purple-900/50 p-6 rounded-2xl mt-8 space-y-6 shadow-xl"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <h3 className="text-xl font-semibold text-center text-yellow-400">
            🎹 Predicted Instrument: {result.predicted_instrument}
          </h3>

          {result.instrument_probabilities && (
            <div className="space-y-4">
              <h4 className="text-lg font-semibold text-purple-200">
                🎼 Instrument Probabilities:
              </h4>
              {Object.entries(result.instrument_probabilities).map(
                ([name, value]) => (
                  <div key={name}>
                    <div className="flex justify-between text-sm">
                      <span>{name}</span>
                      <span>{value}%</span>
                    </div>
                    <div className="w-full bg-purple-700 rounded-full h-2 mt-1">
                      <div
                        className="bg-gradient-to-r from-purple-400 to-pink-500 h-2 rounded-full"
                        style={{ width: `${value}%` }}
                      ></div>
                    </div>
                  </div>
                )
              )}
            </div>
          )}

          <div>
            <h4 className="text-lg font-semibold text-purple-200">
              🎵 Detected Notes:
            </h4>
            <pre className="bg-purple-950/60 p-3 rounded-lg text-xs max-h-60 overflow-y-scroll text-gray-300">
              {JSON.stringify(result.events, null, 2)}
            </pre>
          </div>

          <div className="flex flex-wrap justify-center gap-4 mt-4">
            <a
              href={`${API_URL}${result.midi_url}`}
              target="_blank"
              rel="noopener noreferrer"
              className="px-4 py-2 bg-green-500 hover:bg-green-600 text-black rounded-lg font-semibold"
            >
              🎹 Download MIDI
            </a>
            <a
              href={`${API_URL}${result.sheet_url}`}
              target="_blank"
              rel="noopener noreferrer"
              className="px-4 py-2 bg-blue-400 hover:bg-blue-500 text-black rounded-lg font-semibold"
            >
              📄 Download Sheet
            </a>
          </div>

          {result.spectrogram_url && (
            <div className="text-center mt-4">
              <h4 className="text-lg font-semibold text-purple-200">
                📊 Spectrogram
              </h4>
              <img
                src={`${API_URL}${result.spectrogram_url}`}
                alt="Spectrogram"
                className="rounded-lg mt-3 mx-auto shadow-lg"
              />
            </div>
          )}
        </motion.div>
      )}
    </div>
  );
}
