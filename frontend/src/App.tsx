import { useState } from "react";
import "./App.css";

function App() {
  const [file, setFile] = useState<File | null>(null);
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);

  const handleUpload = async () => {
    if (!file) {
      setStatus("Please select a video first.");
      return;
    }

    setLoading(true);
    setStatus("Uploading video...");

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch(
        "http://127.0.0.1:8000/api/upload",
        {
          method: "POST",
          body: formData,
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Upload failed.");
      }

      setStatus(`Success! ${data.original_filename} uploaded.`);
    } catch (error) {
      setStatus(
        error instanceof Error ? error.message : "Something went wrong."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="app">
      <header className="header">
        <h1>CLIPSTER<span>.</span></h1>
        <p>AI-powered video clipping studio</p>
      </header>

      <section className="upload-card">
        <h2>Start creating clips</h2>
        <p>Upload a video to get started.</p>

        <label className="upload-area">
          <span className="upload-icon">↑</span>
          <strong>
            {file ? file.name : "Choose a video"}
          </strong>
          <span>MP4, MOV, MKV or WEBM</span>

          <input
            type="file"
            accept=".mp4,.mov,.mkv,.webm,video/*"
            onChange={(event) => {
              setFile(event.target.files?.[0] ?? null);
              setStatus("");
            }}
          />
        </label>

        <button onClick={handleUpload} disabled={loading || !file}>
          {loading ? "Uploading..." : "Upload video"}
        </button>

        {status && <p className="status">{status}</p>}
      </section>

      <footer>
        CLIPSTER · LOCAL VIDEO WORKSPACE
      </footer>
    </main>
  );
}

export default App;

