import React, { useState, useEffect } from 'react';
import { FiUploadCloud, FiPhoneCall, FiCheckCircle, FiClock, FiXCircle, FiRefreshCw } from 'react-icons/fi';
import axios from 'axios';

// Ensure the backend endpoint points to the FastAPI server running locally
const BACKEND_URL = import.meta.env.VITE_BACKEND_URL;

interface CallLog {
  id: number;
  phone_number: string;
  call_sid: string | null;
  status: string;
  recording_url: string | null;
  transcript: string | null;
  created_at: string;
}

const App = () => {
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [calls, setCalls] = useState<CallLog[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const fetchCalls = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/v1/calls`);
      setCalls(response.data);
    } catch (err) {
      console.error("Error fetching calls:", err);
    }
  };

  useEffect(() => {
    fetchCalls();
    // Poll every 3 seconds for live updates from Exotel webhook
    const interval = setInterval(fetchCalls, 3000);
    return () => clearInterval(interval);
  }, []);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      setFile(e.target.files[0]);
    }
  };

  const handleUpload = async () => {
    if (!file) return;
    setUploading(true);
    setError(null);
    setSuccess(null);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await axios.post(`${BACKEND_URL}/api/v1/campaign/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setSuccess(response.data.message);
      setFile(null);
      fetchCalls();
    } catch (err: any) {
      setError(err.response?.data?.detail || "An unexpected error occurred during upload.");
    } finally {
      setUploading(false);
    }
  };

  const getStatusIcon = (status: string) => {
    switch(status.toLowerCase()) {
      case 'completed': return <FiCheckCircle className="text-green-500" />;
      case 'failed': return <FiXCircle className="text-red-500" />;
      case 'in-progress': return <FiRefreshCw className="text-blue-500 animate-spin" />;
      case 'queued': return <FiClock className="text-orange-500" />;
      default: return <FiPhoneCall className="text-gray-400" />;
    }
  };

  return (
    <div className="min-h-screen bg-[#0E1117] text-white p-8 font-sans">
      <div className="max-w-5xl mx-auto space-y-12">
        
        {/* Header Section */}
        <header className="flex flex-col items-start gap-2 border-b border-gray-800 pb-6">
          <div className="inline-flex items-center gap-3 bg-blue-500/10 text-blue-400 px-4 py-2 rounded-full text-sm font-semibold tracking-wide">
            <span className="w-2 h-2 rounded-full bg-blue-500 animate-pulse"></span>
            Prototype Live
          </div>
          <h1 className="text-4xl md:text-5xl font-extrabold tracking-tight text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-emerald-400 mt-2">
            Automated Multilingual Outbound Call Center
          </h1>
          <p className="text-gray-400 text-lg max-w-2xl mt-4 leading-relaxed">
            Upload an Excel campaign to instantly trigger real-time conversational AI outbound calls using Exotel & Sarvam AI.
          </p>
        </header>

        {/* Upload Section */}
        <section className="bg-gray-900/50 border border-gray-800 rounded-2xl p-8 backdrop-blur-sm shadow-xl transition-all duration-300 hover:border-gray-700">
          <div className="flex flex-col md:flex-row items-center justify-between gap-6">
            <div className="flex-1 w-full">
              <label 
                htmlFor="file-upload" 
                className="flex flex-col items-center justify-center w-full h-40 border-2 border-dashed border-gray-700 hover:border-blue-500/50 hover:bg-gray-800/50 transition-colors rounded-xl cursor-pointer bg-gray-900/30"
              >
                <div className="flex flex-col items-center justify-center pt-5 pb-6">
                  <FiUploadCloud className="w-10 h-10 mb-3 text-gray-400 group-hover:text-blue-400 transition-colors" />
                  <p className="mb-2 text-sm text-gray-300">
                    <span className="font-semibold">{file ? file.name : "Click to upload"}</span> or drag and drop
                  </p>
                  <p className="text-xs text-gray-500">.XLSX files only (Requires a 'phone_number' column)</p>
                </div>
                <input id="file-upload" type="file" className="hidden" accept=".xlsx" onChange={handleFileChange} />
              </label>
            </div>
            
            <div className="flex-none w-full md:w-auto">
              <button 
                onClick={handleUpload}
                disabled={!file || uploading}
                className="w-full md:w-auto px-8 py-4 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 disabled:from-gray-700 disabled:to-gray-800 disabled:text-gray-500 disabled:cursor-not-allowed text-white text-lg font-semibold rounded-xl shadow-lg hover:shadow-blue-500/25 transition-all transform hover:-translate-y-0.5 active:translate-y-0"
              >
                {uploading ? (
                  <span className="flex items-center gap-2">
                    <FiRefreshCw className="animate-spin" /> Triggering Calls...
                  </span>
                ) : (
                  "Launch Campaign"
                )}
              </button>
            </div>
          </div>
          {error && <p className="mt-4 text-red-400 text-sm flex items-center gap-2"><FiXCircle /> {error}</p>}
          {success && <p className="mt-4 text-green-400 text-sm flex items-center gap-2"><FiCheckCircle /> {success}</p>}
        </section>

        {/* Live Tracking List Section */}
        <section>
          <h2 className="text-2xl font-bold mb-6 flex items-center gap-3 border-b border-gray-800 pb-4">
            <FiPhoneCall className="text-emerald-400" /> Live Campaign Logs
          </h2>
          
          <div className="space-y-4">
            {calls.length === 0 ? (
              <div className="text-center py-12 bg-gray-900/50 border border-gray-800 rounded-2xl">
                <FiClock className="w-12 h-12 mx-auto text-gray-700 mb-4" />
                <p className="text-gray-400 text-lg">No calls found in the current log database.</p>
              </div>
            ) : (
              calls.map((call) => (
                <div key={call.id} className="bg-gray-900/80 border border-gray-800 rounded-xl p-6 hover:border-gray-700 transition-colors shadow-sm">
                  <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 mb-4">
                    <div className="flex items-center gap-4">
                      <div className="bg-gray-800 p-3 rounded-xl border border-gray-700">
                        {getStatusIcon(call.status)}
                      </div>
                      <div>
                        <h3 className="text-xl font-bold text-gray-100">{call.phone_number}</h3>
                        <p className="text-xs text-gray-500 font-mono mt-1">ID: {call.call_sid || 'Awaiting webhook...'}</p>
                      </div>
                    </div>
                    <div className="flex flex-col items-end gap-1">
                      <span className={`px-4 py-1.5 rounded-full text-sm font-bold uppercase tracking-wider
                        ${call.status.toLowerCase() === 'completed' ? 'bg-green-500/10 text-green-400 border border-green-500/20' : 
                          call.status.toLowerCase() === 'in-progress' ? 'bg-blue-500/10 text-blue-400 border border-blue-500/20' :
                          call.status.toLowerCase() === 'failed' ? 'bg-red-500/10 text-red-400 border border-red-500/20' :
                          'bg-orange-500/10 text-orange-400 border border-orange-500/20'}`}>
                        {call.status}
                      </span>
                      <span className="text-xs text-gray-500">{new Date(call.created_at).toLocaleString()}</span>
                    </div>
                  </div>
                  
                  {call.transcript && (
                    <div className="mt-4 pl-4 border-l-2 border-gray-700 bg-gray-800/30 p-4 rounded-r-xl">
                      <p className="text-sm font-semibold text-gray-400 mb-2">AI Transcript Output:</p>
                      <p className="text-gray-300 italic text-sm leading-relaxed">"{call.transcript}"</p>
                    </div>
                  )}

                  {call.recording_url && (
                    <div className="mt-4 bg-gray-800/50 rounded-lg p-3 inline-flex items-center gap-3 w-full max-w-sm border border-gray-700">
                      <audio controls src={call.recording_url} className="w-full h-8 outline-none" />
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        </section>

      </div>
    </div>
  );
};

export default App;
