import React, { useState, useEffect, useRef } from "react";
import API from "../services/api";

// ✅ Safe helper to avoid NaN in UI
const safe = (v) => (isNaN(v) || v == null || v < 0 ? 0 : v);

export default function UploadZipBox({ user_uuid, onFinish, showStopButton = true }) {
  const [eta, setEta] = useState({
    elapsed: 0,
    remaining: null,
    epoch: 0,
    totalEpochs: 0,
    ready: false,
  });

  const intervalRef = useRef(null);

  const [flashMsg, setFlashMsg] = useState("");
  const [flashType, setFlashType] = useState("");

  const [zip1, setZip1] = useState(null);
  const [zip2, setZip2] = useState(null);
  const [modelName, setModelName] = useState("");
  const [epochs, setEpochs] = useState(10);
  const [batchSize, setBatchSize] = useState(16);

  const [batchOptions, setBatchOptions] = useState([4, 8, 16, 32, 64, 128, 256, 512, 1024]);
  const [totalImages, setTotalImages] = useState(null);
  const [maxAllowed, setMaxAllowed] = useState(null);
  const [analyzeMessage, setAnalyzeMessage] = useState("");

  const [jobId, setJobId] = useState(null);
  const [trainingStatus, setTrainingStatus] = useState("idle");

  const [steps, setSteps] = useState({ current: 0, total: 0 });


  useEffect(() => {
    return () => {
      if (intervalRef.current) {
        clearTimeout(intervalRef.current);
        intervalRef.current = null;
      }
    };
  }, []);

  // ----------------------------
  useEffect(() => {
    const savedJobId = localStorage.getItem("active_training_job");

    if (savedJobId && !jobId) {
      setJobId(savedJobId);
      setTrainingStatus("training");
      startPolling(savedJobId);
    }
  }, []);


  // ---------------- ANALYZE DATASET ----------------
  const handleAnalyze = async (f1, f2) => {
    if (!f1 || !f2) return;

    const fd = new FormData();
    fd.append("zip1", f1);
    fd.append("zip2", f2);

    try {
      const res = await API.post("/train/analyze", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });

      const data = res.data;
      setTotalImages(data.total_images || 0);
      setMaxAllowed(data.max_allowed || 0);

      if ((data.recommended_batches || []).length > 0) {
        setBatchOptions(data.recommended_batches);
        setBatchSize(data.default_batch || data.recommended_batches[0]);
      }

      setAnalyzeMessage(data.message || "");
    } catch (err) {
      setAnalyzeMessage("Analyze failed");
    }
  };

  const onZip1Change = (e) => {
    const f = e.target.files[0];
    setZip1(f);
    if (zip2) handleAnalyze(f, zip2);
  };

  const onZip2Change = (e) => {
    const f = e.target.files[0];
    setZip2(f);
    if (zip1) handleAnalyze(zip1, f);
  };


// ------------------------------ display page remain the same after reload
  const startPolling = (job_id) => {
  let interval = 10000;

  const pollStatus = async () => {
    try {
      const statusRes = await API.get(`/train/status/${job_id}`);
      const data = statusRes.data;

      setTrainingStatus(data.status);

      setEta({
        elapsed: safe(data.elapsed_seconds),
        remaining: data.eta_ready ? safe(data.remaining_seconds) : null,
        totalEstimated: safe(data.estimated_total_seconds),
        epoch: Number.isInteger(data.epoch) ? data.epoch : 0,
        totalEpochs: Number.isInteger(data.total_epochs) ? data.total_epochs : 0,
        batchSize: data.dataloader?.batch_size,
        ready: data.eta_ready,
      });

      setSteps({
        current: Number.isInteger(data.current_step) ? data.current_step : 0,
        total: Number.isInteger(data.steps_per_epoch) ? data.steps_per_epoch : 0,
      });

      if (["completed", "failed", "stopped"].includes(data.status)) {
        localStorage.removeItem("active_training_job");
        return;
      }

      interval = Math.min(interval * 1.5, 30000);
      intervalRef.current = setTimeout(pollStatus, interval);
    } catch (err) {
      intervalRef.current = setTimeout(pollStatus, interval);
    }
  };

  pollStatus();
};


  // ---------------- START TRAINING ----------------
  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!zip1 || !zip2) return alert("Select both zip files");
    if (!modelName) return alert("Enter model name");

    if (maxAllowed && batchSize > maxAllowed) {
      return alert(`Max allowed batch size: ${maxAllowed}`);
    }

    const formData = new FormData();
    formData.append("user_uuid", user_uuid);
    formData.append("modelFilename", modelName);
    formData.append("zip1", zip1);
    formData.append("zip2", zip2);
    formData.append("epochs", Number(epochs));
    formData.append("batch_size", batchSize);

    try {
      const res = await API.post("/train/upload-and-train", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });

      const { job_id } = res.data;
      setJobId(job_id);
      setTrainingStatus("training");

      localStorage.setItem("active_training_job", job_id);
      startPolling(job_id);

    } catch (err) {
      alert("Training failed");
    }
  };


  // ---------------- STOP TRAINING ----------------
  const stopTraining = async () => {
    if (!jobId) return;
    localStorage.removeItem("active_training_job");


    try {
      await API.post(`/train/stop/${jobId}`);
      setTrainingStatus("stopped");
      setFlashMsg("Training stopped");
      setFlashType("success");
    } catch {
      setFlashMsg("Failed to stop training");
      setFlashType("error");
    }

    setTimeout(() => {
      setFlashMsg("");
      setFlashType("");
    }, 3000);
  };
//----------------------------
  const pauseTraining = async () => {
    if (!jobId) return;
    await API.post(`/train/pause/${jobId}`);
    setTrainingStatus("paused");
  };

  const resumeTraining = async () => {
    if (!jobId) return;
    await API.post(`/train/resume/${jobId}`);
    setTrainingStatus("training");
  };

  // ---------------- UI ----------------
  return (
    <div style={{ padding: 10 }}>
      <button
        style={{
          position: "fixed",
          top: 50,
          right: 10,
          padding: "6px 12px",
          cursor: "pointer",
          zIndex: 999
        }}
        onClick={() => {
          const savedJobId = localStorage.getItem("active_training_job");
          if (savedJobId) startPolling(savedJobId);
        }}
      >
        🔄 Refresh
      </button>
      
      <h3>Upload Dataset</h3>

      <form onSubmit={handleSubmit}>
        <input
          placeholder="Model name"
          value={modelName}
          onChange={(e) => setModelName(e.target.value)}
          required
        />

        <br /><br />

        <input type="file" accept=".zip" onChange={onZip1Change} required />
        <input type="file" accept=".zip" onChange={onZip2Change} required />

        <br /><br />

        <label>Epochs:</label>
        <input type="number" value={epochs} onChange={(e) => setEpochs(e.target.value)} />

        <br /><br />

        <label>Batch Size:</label>
        <select value={batchSize} onChange={(e) => setBatchSize(Number(e.target.value))}>
          {batchOptions.map((b) => (
            <option key={b} value={b} disabled={maxAllowed && b > maxAllowed}>
              {b}
            </option>
          ))}
        </select>

        <br /><br />
        <button type="submit">Upload & Train</button>
      </form>

      {/* {eta && trainingStatus === "training" && ( */}
      {jobId && (

        <div style={{ marginTop: 12 }}>
          <p>
            <strong>Training Status:</strong>{" "}
            {trainingStatus === "training" && "Training in progress"}
            {trainingStatus === "completed" && "Completed"}
            {trainingStatus === "failed" && "Failed"}
            {trainingStatus === "stopped" && "Stopped"}
            {trainingStatus === "paused" && "Training paused"}

          </p>


          {trainingStatus === "training" && eta.epoch === 0 && (
            <p>Preparing training…</p>
          )} 

          {trainingStatus === "training" && (
            <p>Epoch {Math.max(1, eta.epoch)} / {eta.totalEpochs}</p>
          )}

          {trainingStatus === "training" && steps.total != null && (
            <p>Step {steps.current} / {steps.total}</p>
          )}

          <p>
            Elapsed: {Math.floor(eta.elapsed / 60)}m {eta.elapsed % 60}s
          </p>

          <p>
            ETA: {!eta.ready
                  ? "Calculating..."
                  : `${Math.floor(eta.remaining / 60)}m ${eta.remaining % 60}s`}
          </p>

          <p>
            Total Estimated Time: {!eta.ready
                  ? "Calculating..."
                  : `${Math.floor(eta.totalEstimated / 60)}m ${eta.totalEstimated % 60}s`}
          </p>

        </div>
      )}

      {eta.batchSize && (
        <p>Batch Size Used: {eta.batchSize}</p>
      )}



      {jobId && (
        <div style={{ marginTop: 10, display: "flex", gap: 8 }}>
          {trainingStatus === "training" && (
            <button onClick={pauseTraining}>Pause</button>
          )}

          {trainingStatus === "paused" && (
            <button onClick={resumeTraining}>Resume</button>
          )}

          <button onClick={stopTraining} style={{ background: "#ffdddd" }}>
            Stop Training
          </button>
        </div>
      )}


      {flashMsg && <div style={{ marginTop: 10 }}>{flashMsg}</div>}
    </div>
  );
}
