import React from "react";

export default function ModelCard({ model, onSelect, onDelete }) {

  const apiBase = process.env.REACT_APP_API_URL || "http://localhost:8000";
  const meta = model.metadata || {};

  return (
    <div
      style={{
        border: "1px solid #ddd",
        padding: 12,
        margin: 8,
        width: 280,
        borderRadius: 8,
        background: "#fafafa"
      }}
    >
      <div style={{ fontSize: 15, fontWeight: 600 }}>{model.name}</div>

      <div style={{ fontSize: 12, color: "#666" }}>
        UUID: {model.uuid}
      </div>

      <div style={{ fontSize: 12, color: "#666" }}>
        Created: {new Date(model.created_at).toLocaleString()}
      </div>

      {/* ===== Training Info ===== */}
      <div style={{ marginTop: 8, fontSize: 12 }}>
        <div><b>Architecture:</b> {meta.architecture || "—"}</div>
        <div><b>Epochs:</b> {meta.epochs_used ?? "—"}</div>
        <div><b>Batch Size:</b> {meta.batch_size_used ?? "—"}</div>
        <div><b>Classes:</b> {meta.num_classes || "Unknown"}</div>
        <div><b>Hardware:</b> {meta.hardware || "—"}</div>
        <div><b>Data Size:</b> {meta.data_size ?? "—"} images</div>
        <div><b>Model Complexity:</b> {meta.model_complexity ? meta.model_complexity.toLocaleString() : "—"} params</div>
        {model.total_training_seconds != null && (
          <p><b>
            Training Time:{" "}
            {Math.floor(model.total_training_seconds / 3600)}h{" "}
            {Math.floor((model.total_training_seconds % 3600) / 60)}m
            </b>
          </p>
        )}



      </div>

      {/* ===== Actions ===== */}
      <div style={{ marginTop: 10, display: "flex", gap: 6 }}>
        <button onClick={() => onSelect(model)} style={{ flex: 1 }}>
          Test
        </button>

        <button
          style={{ flex: 1 }}
          onClick={() =>
              window.open(`${apiBase}/train/download/${model.name}`)
            }

        >
          Download
        </button>

        <button
          style={{ flex: 1, background: "#ffdddd" }}
          onClick={() => {
            if (!window.confirm("Delete this model permanently?")) return;
            onDelete(model.uuid);
          }}


        >
          Delete
        </button>
      </div>
    </div>
  );
}
