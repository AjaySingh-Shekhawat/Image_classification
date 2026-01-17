import React, { useState, useContext, useEffect } from "react";
import UploadImageBox from "../components/UploadImageBox";
import { testModel, getModels } from "../services/api";
import { AuthContext } from "../context/AuthContext";

export default function TestModel() {
  const [loading, setLoading] = useState(false);
  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [className, setClassName] = useState("");


  const { user } = useContext(AuthContext);
  const [modelName, setModelName] = useState(localStorage.getItem("selected_model_name") || "");
  const [models, setModels] = useState([]);

  useEffect(() => {
    const fetch = async () => {
      try {
        const res = await getModels(user.uuid);
        setModels(res.data.models || []);
      } catch (e) {
        console.error(e);
      }
    };
    if (user) fetch();
  }, [user]);

  const handleTest = async () => {
  if (!file) return alert("Select an image");
  if (!modelName) return alert("No model selected");
  if (!className) return alert("Enter expected class");

  const formData = new FormData();
  formData.append("modelFilename", modelName);
  formData.append("file", file);
  formData.append("className", className);

  try {
    setLoading(true);
    setResult(null);

    const res = await testModel(formData);
    setResult(res.data);
  } catch (err) {
    alert("Prediction failed: " + (err.response?.data?.detail || err.message));
  } finally {
    setLoading(false);
  }
};


  return (
    <div style={{ padding: 20 }}>
      <h2>Test Model</h2>
      <div style={{ marginBottom: 8 }}>
        <label style={{ marginRight: 8 }}>Select model:</label>
        <select
          value={modelName}
          onChange={e => { setModelName(e.target.value); localStorage.setItem("selected_model_name", e.target.value); }}
        >
          <option value="">-- select --</option>
          {models.map(m => <option key={m.uuid} value={m.name}>{m.name}</option>)}
        </select>
      </div>

      <UploadImageBox onFileSelect={setFile} />

      <input
        type="text"
        placeholder="Select / Enter expected class (e.g. bottle_gourd)"
        value={className}
        onChange={(e) => setClassName(e.target.value)}
        style={{ marginTop: 10, padding: 6, width: "300px", display: "block" }}
      />


      <button onClick={handleTest} style={{ marginTop: 12 }}>Predict</button>
      {loading && (
        <div style={{ marginTop: 10, color: "blue" }}>
          Prediction started, please wait...
        </div>
      )}


      {result && (
        <div style={{ marginTop: 20 }}>
          <div>
            <strong>Status:</strong>{" "}
            {result.status === "unknown"
              ? "Low Confidence"
              : result.match
              ? "Match Found"
              : "Not Match"}


          </div>
          <div><strong>Reason:</strong> {result.reason}</div>
          <div><strong>Margin:</strong> {result.margin}</div>


          <div><strong>Predicted Class:</strong> {result.predicted_class}</div>
          <div><strong>Confidence:</strong> {result.confidence}%</div>
        </div>
      )}
    </div>
  );
}
