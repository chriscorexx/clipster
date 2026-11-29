import { useState, useRef, useEffect } from "react";
import "./App.css";

const API_BASE = "http://127.0.0.1:8000";

interface VideoMetadata {
  duration: number;
  size: number;
  streams: any[];
}

interface ClipResult {
  clip_filename: string;
  duration: number;
  download_url: string;
  viral_score?: number;
  segment_type?: string;
}

const CAPTION_STYLES: { id: string; label: string; preview: string }[] = [
  { id: "classic", label: "Classic", preview: "Large bottom text" },
  { id: "karaoke", label: "Karaoke", preview: "Center pop-up" },
  { id: "subtitle", label: "Subtitle", preview: "Bottom bar" },
  { id: "minimal", label: "Minimal", preview: "Small clean text" },
];

function formatTime(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  const ms = Math.floor((seconds % 1) * 100);
  return `${mins}:${secs.toString().padStart(2, "0")}.${ms.toString().padStart(2, "0")}`;
}

function App() {
  const [file, setFile] = useState<File | null>(null);
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);
  const [uploadedFilename, setUploadedFilename] = useState<string | null>(null);
  const [originalFilename, setOriginalFilename] = useState<string | null>(null);
  const [metadata, setMetadata] = useState<VideoMetadata | null>(null);
  const [currentStep, setCurrentStep] = useState<"upload" | "analyze" | "create">("upload");

  const [clips, setClips] = useState<ClipResult[]>([]);
  const [autoClipResults, setAutoClipResults] = useState<ClipResult[]>([]);
  const [showClipGallery, setShowClipGallery] = useState(false);

  const [selectedClip, setSelectedClip] = useState<ClipResult | null>(null);
  const [clipMeta, setClipMeta] = useState<{
    title: string;
    description: string;
    hashtags: string;
    platform: string;
  }>({ title: "", description: "", hashtags: "", platform: "shorts" });
  const [metaLoading, setMetaLoading] = useState(false);

  const [ytUrl, setYtUrl] = useState("");
  const [ytLoading, setYtLoading] = useState(false);

  const videoRef = useRef<HTMLVideoElement>(null);
  const [videoDuration, setVideoDuration] = useState(0);
  const [videoCurrentTime, setVideoCurrentTime] = useState(0);
  const [startTime, setStartTime] = useState(0);
  const [endTime, setEndTime] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [aspectRatio, setAspectRatio] = useState<"original" | "9:16" | "1:1">("9:16");
  const [captionText, setCaptionText] = useState("");
  const [captionStyle, setCaptionStyle] = useState("classic");
  const [addCaptions, setAddCaptions] = useState(true);
  const [brandText, setBrandText] = useState("CLIPSTER");
  const [brandPosition, setBrandPosition] = useState("bottom-right");

  const PROJECT_STORAGE_KEY = "clipster_project";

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
      const response = await fetch(`${API_BASE}/api/upload`, {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Upload failed.");
      }

      setUploadedFilename(data.filename);
      setOriginalFilename(data.original_filename);
      setStatus(`Success! ${data.original_filename} uploaded. Analyzing...`);
      setCurrentStep("analyze");
      await analyzeVideo(data.filename);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Something went wrong.");
    } finally {
      setLoading(false);
    }
  };

  const analyzeVideo = async (filename: string) => {
    setLoading(true);
    setStatus("Analyzing video...");

    try {
      const response = await fetch(`${API_BASE}/api/analyze/${filename}`);
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Analysis failed.");
      }

      setMetadata(data.metadata);
      setVideoDuration(data.metadata.duration);
      setEndTime(data.metadata.duration);
      setStatus("Video analyzed! Ready to create clips.");
      setCurrentStep("create");
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Analysis failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleDownloadYouTube = async () => {
    const url = ytUrl.trim();
    if (!url) {
      setStatus("Please paste a YouTube link.");
      return;
    }
    if (!/youtube\.com|youtu\.be/.test(url)) {
      setStatus("Paste a valid YouTube link.");
      return;
    }

    setYtLoading(true);
    setStatus("Downloading from YouTube...");

    try {
      const response = await fetch(`${API_BASE}/api/download-youtube`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "YouTube download failed.");
      }

      setUploadedFilename(data.filename);
      setOriginalFilename(data.original_filename);
      setStatus(`YouTube video ready. Analyzing...`);
      setCurrentStep("analyze");
      await analyzeVideo(data.filename);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "YouTube download failed.");
    } finally {
      setYtLoading(false);
    }
  };

  const handleVideoLoaded = () => {
    if (videoRef.current) {
      setVideoDuration(videoRef.current.duration);
      setEndTime(videoRef.current.duration);
    }
  };

  const handleTimeUpdate = () => {
    if (videoRef.current) {
      setVideoCurrentTime(videoRef.current.currentTime);
    }
  };

  const togglePlay = () => {
    if (videoRef.current) {
      if (isPlaying) {
        videoRef.current.pause();
      } else {
        videoRef.current.play();
      }
      setIsPlaying(!isPlaying);
    }
  };

  const setStartToCurrent = () => {
    setStartTime(videoCurrentTime);
  };

  const setEndToCurrent = () => {
    setEndTime(videoCurrentTime);
  };

  const seekTo = (time: number) => {
    if (videoRef.current) {
      videoRef.current.currentTime = time;
      setVideoCurrentTime(time);
    }
  };

  const createClip = async () => {
    if (!uploadedFilename) return;
    if (endTime <= startTime) {
      setStatus("End time must be after start time.");
      return;
    }

    setLoading(true);
    setStatus("Creating clip...");

    try {
      const response = await fetch(`${API_BASE}/api/clips/${uploadedFilename}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          start_time: startTime,
          end_time: endTime,
          aspect_ratio: aspectRatio,
          add_captions: addCaptions && !!captionText,
          caption_text: captionText,
          caption_style: captionStyle,
          brand_text: brandText,
          brand_position: brandPosition,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Clip creation failed.");
      }

      const newClip: ClipResult = {
        clip_filename: data.clip_filename,
        duration: data.duration,
        download_url: data.download_url,
      };

      setClips((prev) => [newClip, ...prev]);
      setStatus(`Clip created! Duration: ${formatTime(data.duration)}`);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Failed to create clip.");
    } finally {
      setLoading(false);
    }
  };

  const autoGenerateClips = async () => {
    if (!uploadedFilename) return;

    setLoading(true);
    setStatus("AI finding viral moments...");

    try {
      const response = await fetch(`${API_BASE}/api/auto-clip/${uploadedFilename}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          target_duration: 30,
          max_clips: 10,
          aspect_ratio: aspectRatio,
          caption_style: captionStyle,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Auto-clipping failed.");
      }

      const successfulClips = data.results.filter((r: any) => r.success);
      setAutoClipResults(successfulClips);
      setClips((prev) => [...successfulClips, ...prev]);
      setStatus(`AI generated ${successfulClips.length} viral clips!`);
      setShowClipGallery(true);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Auto-clipping failed.");
    } finally {
      setLoading(false);
    }
  };

  const fetchClips = async () => {
    try {
      const response = await fetch(`${API_BASE}/api/clips/list`);
      const data = await response.json();
      if (response.ok) {
        setClips(data.clips.map((c: any) => ({
          clip_filename: c.filename,
          duration: 0,
          download_url: c.download_url,
        })));
      }
    } catch (error) {
      console.error("Failed to fetch clips:", error);
    }
  };

  const deleteClip = async (filename: string) => {
    try {
      const response = await fetch(`${API_BASE}/api/clips/${filename}`, {
        method: "DELETE",
      });
      if (response.ok) {
        setClips((prev) => prev.filter((c) => c.clip_filename !== filename));
        setAutoClipResults((prev) => prev.filter((c) => c.clip_filename !== filename));
        setStatus("Clip deleted.");
      }
    } catch (error) {
      setStatus("Failed to delete clip.");
    }
  };

  const downloadClip = (url: string, filename: string) => {
    const a = document.createElement("a");
    a.href = `${API_BASE}${url}`;
    a.download = filename;
    a.click();
  };

  const loadClipMeta = async (filename: string) => {
    setMetaLoading(true);
    try {
      const response = await fetch(`${API_BASE}/api/clips/${filename}/meta`);
      const data = await response.json();
      if (response.ok) {
        setClipMeta({
          title: data.title || "",
          description: data.description || "",
          hashtags: data.hashtags || "",
          platform: data.platform || "shorts",
        });
        setSelectedClip(clips.find((c) => c.clip_filename === filename) || null);
      }
    } catch (error) {
      console.error("Failed to load clip meta:", error);
    } finally {
      setMetaLoading(false);
    }
  };

  const saveClipMeta = async () => {
    if (!selectedClip) return;
    setMetaLoading(true);
    try {
      const response = await fetch(
        `${API_BASE}/api/clips/${selectedClip.clip_filename}/meta`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(clipMeta),
        }
      );
      if (response.ok) {
        setStatus("Social post text saved.");
      }
    } catch (error) {
      setStatus("Failed to save metadata.");
    } finally {
      setMetaLoading(false);
    }
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    setStatus("Copied to clipboard.");
  };

  const fullPostText = () => {
    const parts = [clipMeta.title, clipMeta.description, clipMeta.hashtags]
      .filter(Boolean)
      .join("\n\n");
    return parts.trim();
  };

  useEffect(() => {
    try {
      const stored = localStorage.getItem(PROJECT_STORAGE_KEY);
      if (stored) {
        const parsed = JSON.parse(stored);
        if (Array.isArray(parsed.clips)) {
          setClips(parsed.clips);
        }
      }
    } catch {
      // ignore corrupt stored project
    }
  }, []);

  useEffect(() => {
    try {
      localStorage.setItem(PROJECT_STORAGE_KEY, JSON.stringify({ clips }));
    } catch {
      // ignore storage failures
    }
  }, [clips]);

  if (currentStep === "upload") {
    return (
      <main className="app">
        <header className="header">
          <div className="logo">CLIPSTER<span>.</span></div>
          <p>Turn long videos into viral Shorts &amp; Reels with AI</p>
        </header>

        <section className="upload-card">
          <h2>Start with a video</h2>
          <p>Upload a file or paste a YouTube link. AI will find the best moments to clip.</p>

          <label className="upload-area" onClick={() => document.getElementById("file-input")?.click()}>
            <span className="upload-icon">↑</span>
            <strong>{file ? file.name : "Choose a video"}</strong>
            <span>MP4, MOV, MKV or WEBM · Up to 2GB</span>
            <input
              id="file-input"
              type="file"
              accept=".mp4,.mov,.mkv,.webm,video/*"
              onChange={(event) => {
                setFile(event.target.files?.[0] ?? null);
                setStatus("");
              }}
            />
          </label>

          <button onClick={handleUpload} disabled={loading || !file} className="primary-btn">
            {loading ? "Uploading..." : "Upload video"}
          </button>

          <section className="yt-card">
            <h2>Or import from YouTube</h2>
            <p>Paste a YouTube link (video, Short, or youtu.be) to pull it straight into Clipster.</p>

            <div className="yt-input-row">
              <input
                id="yt-url-input"
                type="text"
                value={ytUrl}
                onChange={(e) => setYtUrl(e.target.value)}
                placeholder="https://youtube.com/watch?v=..."
                className="text-input"
              />
              <button
                onClick={handleDownloadYouTube}
                disabled={ytLoading || !ytUrl.trim()}
                className="primary-btn"
              >
                {ytLoading ? "Downloading..." : "Download from YouTube"}
              </button>
            </div>

            <p className="yt-hint">Supports YouTube videos, Shorts, and youtu.be links.</p>
          </section>

          {status && <p className="status">{status}</p>}
        </section>

        <footer>CLIPSTER · LOCAL VIDEO WORKSPACE</footer>
      </main>
    );
  }

  return (
    <main className="app">
      <header className="header">
        <div className="logo">CLIPSTER<span>.</span></div>
        <p>{originalFilename}</p>
      </header>

      <div className="workspace">
        <div className="main-panel">
          {currentStep === "analyze" && metadata && (
            <section className="card analysis-card">
              <h3>Video Analysis</h3>
              <div className="metadata-grid">
                <div className="meta-item">
                  <span className="meta-label">Duration</span>
                  <span className="meta-value">{formatTime(metadata.duration)}</span>
                </div>
                <div className="meta-item">
                  <span className="meta-label">File Size</span>
                  <span className="meta-value">{(metadata.size / 1024 / 1024).toFixed(1)} MB</span>
                </div>
                <div className="meta-item">
                  <span className="meta-label">Video Codec</span>
                  <span className="meta-value">
                    {metadata.streams.find((s: any) => s.codec_type === "video")?.codec_name || "N/A"}
                  </span>
                </div>
                <div className="meta-item">
                  <span className="meta-label">Resolution</span>
                  <span className="meta-value">
                    {metadata.streams.find((s: any) => s.codec_type === "video")?.width || "N/A"}×
                    {metadata.streams.find((s: any) => s.codec_type === "video")?.height || "N/A"}
                  </span>
                </div>
              </div>
              <button onClick={() => setCurrentStep("create")} className="primary-btn">
                Continue to Clip Creator
              </button>
            </section>
          )}

          {currentStep === "create" && (
            <>
              <section className="card video-player-card">
                <div className="video-wrapper" style={{ aspectRatio: aspectRatio === "9:16" ? "9/16" : aspectRatio === "1:1" ? "1/1" : "16/9" }}>
                  <video
                    ref={videoRef}
                    src={`${API_BASE}/api/uploads/${uploadedFilename}`}
                    onLoadedMetadata={handleVideoLoaded}
                    onTimeUpdate={handleTimeUpdate}
                    onEnded={() => setIsPlaying(false)}
                    playsInline
                    crossOrigin="anonymous"
                  />
                  {videoRef.current?.paused !== false && (
                    <div className="play-overlay" onClick={togglePlay}>
                      <svg viewBox="0 0 24 24" width="64" height="64" fill="white">
                        <path d="M8 5v14l11-7z" />
                      </svg>
                    </div>
                  )}
                </div>
                <div className="video-controls">
                  <button onClick={togglePlay} className="control-btn">
                    {isPlaying ? (
                      <svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor"><path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z" /></svg>
                    ) : (
                      <svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor"><path d="M8 5v14l11-7z" /></svg>
                    )}
                  </button>
                  <div className="time-display">
                    <span>{formatTime(videoCurrentTime)}</span>
                    <span>/</span>
                    <span>{formatTime(videoDuration)}</span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={videoDuration}
                    step={0.1}
                    value={videoCurrentTime}
                    onChange={(e) => seekTo(parseFloat(e.target.value))}
                    className="timeline-scrubber"
                  />
                </div>
              </section>

              <section className="card clip-range-card">
                <h3>Clip Range</h3>
                <div className="range-controls">
                  <div className="range-input">
                    <label>Start: {formatTime(startTime)}</label>
                    <input
                      type="range"
                      min={0}
                      max={videoDuration}
                      step={0.1}
                      value={startTime}
                      onChange={(e) => setStartTime(Math.min(parseFloat(e.target.value), endTime - 0.5))}
                      className="timeline-scrubber"
                    />
                    <button onClick={setStartToCurrent} className="secondary-btn small">Set to Current</button>
                  </div>
                  <div className="range-input">
                    <label>End: {formatTime(endTime)}</label>
                    <input
                      type="range"
                      min={0}
                      max={videoDuration}
                      step={0.1}
                      value={endTime}
                      onChange={(e) => setEndTime(Math.max(parseFloat(e.target.value), startTime + 0.5))}
                      className="timeline-scrubber"
                    />
                    <button onClick={setEndToCurrent} className="secondary-btn small">Set to Current</button>
                  </div>
                </div>
                <div className="duration-preview">
                  Duration: <strong>{formatTime(endTime - startTime)}</strong>
                  {(endTime - startTime > 60) && <span className="warning"> ⚠ Over 60s</span>}
                  {(endTime - startTime < 3) && <span className="warning"> ⚠ Too short</span>}
                </div>
              </section>

              <section className="card settings-card">
                <h3>Shorts/Reels Settings</h3>
                <div className="settings-grid">
                  <div className="setting-group">
                    <label>Aspect Ratio</label>
                    <div className="ratio-buttons">
                      {["9:16", "1:1", "original"].map((ratio) => (
                        <button
                          key={ratio}
                          onClick={() => setAspectRatio(ratio as "original" | "9:16" | "1:1")}
                          className={`ratio-btn ${aspectRatio === ratio ? "active" : ""}`}
                        >
                          {ratio === "9:16" && "📱 Shorts/Reels (9:16)"}
                          {ratio === "1:1" && "⬜ Square (1:1)"}
                          {ratio === "original" && "📺 Original"}
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="setting-group">
                    <label>Auto Captions</label>
                    <div className="caption-controls">
                      <label className="toggle-label">
                        <input
                          type="checkbox"
                          checked={addCaptions}
                          onChange={(e) => setAddCaptions(e.target.checked)}
                        />
                        Enable captions
                      </label>
                      <select
                        value={captionStyle}
                        onChange={(e) => setCaptionStyle(e.target.value as any)}
                        className="text-input caption-style-select"
                      >
                        {CAPTION_STYLES.map((s) => (
                          <option key={s.id} value={s.id}>{s.label}</option>
                        ))}
                      </select>
                    </div>
                    {addCaptions && (
                      <textarea
                        value={captionText}
                        onChange={(e) => setCaptionText(e.target.value)}
                        placeholder="Caption text to burn into video..."
                        rows={2}
                        className="caption-input"
                      />
                    )}
                  </div>
                  <div className="setting-group">
                    <label>Brand / Watermark</label>
                    <input
                      value={brandText}
                      onChange={(e) => setBrandText(e.target.value)}
                      placeholder="e.g. CLIPSTER"
                      className="text-input"
                    />
                    <div className="ratio-buttons" style={{ marginTop: 8 }}>
                      {["bottom-right", "bottom-left", "top-right", "top-left"].map((pos) => (
                        <button
                          key={pos}
                          onClick={() => setBrandPosition(pos as any)}
                          className={`ratio-btn ${brandPosition === pos ? "active" : ""}`}
                          style={{ fontSize: 12, padding: 8, textTransform: "uppercase", letterSpacing: 1 }}
                        >
                          {pos}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
              </section>

              <section className="card actions-card">
                <div className="action-buttons">
                  <button onClick={autoGenerateClips} disabled={loading} className="primary-btn large hero-btn">
                    {loading ? "🤖 AI Finding Viral Moments..." : "🤖 Auto-Generate Viral Clips (AI)"}
                  </button>
                  <button onClick={createClip} disabled={loading || endTime <= startTime} className="primary-btn large">
                    {loading ? "Creating..." : "Create Clip"}
                  </button>
                </div>
                {status && <p className={`status ${status.includes("error") || status.includes("failed") || status.includes("Failed") ? "error" : ""}`}>{status}</p>}
              </section>
            </>
          )}

          {(clips.length > 0 || autoClipResults.length > 0) && (
            <section className="card clips-gallery">
              <div className="gallery-header">
                <h3>Generated Clips ({clips.length})</h3>
                <div className="gallery-actions">
                  <button onClick={() => setShowClipGallery(!showClipGallery)} className="secondary-btn small">
                    {showClipGallery ? "Hide Gallery" : "Show Gallery"}
                  </button>
                  <button onClick={fetchClips} className="secondary-btn small" disabled={loading}>
                    Refresh
                  </button>
                </div>
              </div>

              {showClipGallery && (
                <div className="clips-grid">
                  {clips.map((clip) => (
                    <div key={clip.clip_filename} className="clip-item">
                      <div className="clip-preview-wrap">
                        <video
                          src={`${API_BASE}${clip.download_url}`}
                          controls
                          preload="metadata"
                          className="clip-preview"
                        />
                        {clip.viral_score !== undefined && (
                          <div className={`viral-badge ${clip.viral_score >= 75 ? "hot" : clip.viral_score >= 50 ? "warm" : "cold"}`}>
                            Viral {Math.round(clip.viral_score)}
                          </div>
                        )}
                        {clip.segment_type && (
                          <div className="segment-chip">{clip.segment_type}</div>
                        )}
                      </div>
                      <div className="clip-info">
                        <span className="clip-filename">{clip.clip_filename}</span>
                        <span className="clip-duration">{clip.duration > 0 ? formatTime(clip.duration) : "Unknown"}</span>
                      </div>
                      <div className="clip-actions">
                        <button
                          onClick={() => loadClipMeta(clip.clip_filename)}
                          className="secondary-btn small"
                          disabled={loading}
                        >
                          Edit post
                        </button>
                        <button onClick={() => downloadClip(clip.download_url, clip.clip_filename)} className="secondary-btn small">
                          Download
                        </button>
                        <button onClick={() => deleteClip(clip.clip_filename)} className="danger-btn small">
                          Delete
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>
          )}

          {selectedClip && (
            <section className="card social-panel">
              <div className="panel-header">
                <h3>📱 Social post</h3>
                <button onClick={() => setSelectedClip(null)} className="secondary-btn small">Close</button>
              </div>
              <div className="clip-row">
                <video src={`${API_BASE}${selectedClip.download_url}`} controls preload="metadata" className="clip-preview" />
                <div className="clip-meta-summary">
                  <span className="clip-filename">{selectedClip.clip_filename}</span>
                  {selectedClip.viral_score !== undefined && <span className="viral-score">Viral score: {selectedClip.viral_score.toFixed(0)}</span>}
                  {selectedClip.segment_type && <span className="segment-type">{selectedClip.segment_type}</span>}
                </div>
              </div>
              <div className="form-group">
                <label>Title</label>
                <input
                  value={clipMeta.title}
                  onChange={(e) => setClipMeta({ ...clipMeta, title: e.target.value })}
                  placeholder="Catchy title for your Short/Reel..."
                  className="text-input"
                />
              </div>
              <div className="form-group">
                <label>Description</label>
                <textarea
                  value={clipMeta.description}
                  onChange={(e) => setClipMeta({ ...clipMeta, description: e.target.value })}
                  placeholder="Describe your clip..."
                  rows={3}
                  className="text-input caption-input"
                />
              </div>
              <div className="form-group">
                <label>Hashtags</label>
                <input
                  value={clipMeta.hashtags}
                  onChange={(e) => setClipMeta({ ...clipMeta, hashtags: e.target.value })}
                  placeholder="#shorts #reels #viral ..."
                  className="text-input"
                />
              </div>
              <div className="form-group">
                <label>Platform</label>
                <select
                  value={clipMeta.platform}
                  onChange={(e) => setClipMeta({ ...clipMeta, platform: e.target.value })}
                  className="text-input"
                >
                  <option value="shorts">YouTube Shorts</option>
                  <option value="reels">Instagram Reels</option>
                  <option value="tiktok">TikTok</option>
                  <option value="all">All platforms</option>
                </select>
              </div>
              <div className="post-actions">
                <button onClick={() => copyToClipboard(clipMeta.title)} className="secondary-btn small">Copy title</button>
                <button onClick={() => copyToClipboard(clipMeta.description)} className="secondary-btn small">Copy description</button>
                <button onClick={() => copyToClipboard(clipMeta.hashtags)} className="secondary-btn small">Copy hashtags</button>
                <button onClick={() => copyToClipboard(fullPostText())} className="primary-btn">Copy full post</button>
              </div>
              <div className="post-actions">
                <button onClick={() => downloadClip(selectedClip.download_url, selectedClip.clip_filename)} className="secondary-btn full-width">Download clip</button>
                {metaLoading ? (
                  <button className="secondary-btn full-width" disabled>Saving...</button>
                ) : (
                  <button onClick={saveClipMeta} className="secondary-btn full-width">Save to clip</button>
                )}
              </div>
              <p className="hint">Tip: post 1-3x daily with a hook in the first 3 seconds for best reach.</p>
            </section>
          )}
        </div>

        <aside className="sidebar">
          <div className="card sidebar-card">
            <h3>Workflow</h3>
            <ol className="workflow-steps">
              <li className={currentStep === "analyze" || currentStep === "create" ? "done" : ""}>
                <span className="step-number">1</span> Import Video
              </li>
              <li className={currentStep === "analyze" ? "active" : currentStep === "create" ? "done" : ""}>
                <span className="step-number">2</span> Analyze Content
              </li>
              <li className={currentStep === "create" ? "active" : ""}>
                <span className="step-number">3</span> Create &amp; Export
              </li>
            </ol>
          </div>

          <div className="card sidebar-card">
            <h3>Caption Templates</h3>
            <div className="template-list">
              {CAPTION_STYLES.map((t) => (
                <div key={t.id} className={`template-item ${captionStyle === t.id ? "active" : ""}`} onClick={() => setCaptionStyle(t.id as any)}>
                  <span className="template-dot"></span>
                  <span className="template-label">{t.label}</span>
                  <span className="template-preview">{t.preview}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="card sidebar-card">
            <h3>Pro Tips for Revenue</h3>
            <ul className="tips-list">
              <li>🎯 Target 15-30 seconds for maximum retention</li>
              <li>📱 Use 9:16 aspect ratio for Shorts/Reels/TikTok</li>
              <li>🔥 Hook viewers in first 3 seconds</li>
              <li>💬 Add captions - 85% watch without sound</li>
              <li>🎵 Use trending audio when posting</li>
              <li>📊 Post 1-3x daily for algorithm boost</li>
              <li>🔁 Repurpose: 1 long video = 10+ shorts</li>
            </ul>
          </div>

          <div className="card sidebar-card">
            <h3>Quick Actions</h3>
            <button onClick={fetchClips} className="secondary-btn full-width" disabled={loading}>
              Refresh Clip Gallery
            </button>
            <button onClick={() => { setCurrentStep("upload"); setFile(null); setUploadedFilename(null); setOriginalFilename(null); setMetadata(null); setVideoDuration(0); setVideoCurrentTime(0); setStartTime(0); setEndTime(0); setIsPlaying(false); setCaptionText(""); setStatus(""); if (videoRef.current) { videoRef.current.pause(); videoRef.current.src = ""; } }} className="secondary-btn full-width danger" disabled={loading}>
              Start New Video
            </button>
          </div>
        </aside>
      </div>

      <footer>CLIPSTER · LOCAL VIDEO WORKSPACE</footer>
    </main>
  );
}

export default App;
