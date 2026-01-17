

import React, { useEffect, useState, useContext } from "react";
import { getModels } from "../services/api";
import { AuthContext } from "../context/AuthContext";
import ModelCard from "../components/ModelCard";
import { useNavigate } from "react-router-dom";


export default function Dashboard() {
  
  const { user } = useContext(AuthContext);
  const [models, setModels] = useState([]);
  const navigate = useNavigate();

  const fetchModels = async () => {
    try {
      const res = await getModels(user.uuid);
      setModels(res.data.models || []);
    } catch (err) {
      alert("Failed to fetch models");
    }
  };

  useEffect(() => {
    if (user) fetchModels();
  }, [user]);

  const onSelect = (model) => {
    localStorage.setItem("selected_model_uuid", model.uuid);
    localStorage.setItem("selected_model_name", model.name);
    navigate("/test");
  };


  //--------------------------
  const apiBase = process.env.REACT_APP_API_URL || "http://localhost:8000";

  const deleteModel = async (modelUuid) => {
    try {
      const res = await fetch(`${apiBase}/dashboard/models/${modelUuid}`, {
        method: "DELETE",
      });

      if (!res.ok) {
        throw new Error("Delete failed");
      }

      // refresh list after delete
      await fetchModels();
    } catch (err) {
      console.error(err);
      alert("Failed to delete model");
    }
  };

  //-------------------------

  return (
    <div style={{ padding: 20 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h2>Your Models ({models.length})</h2>
        <div>
          <button onClick={() => fetchModels()}>Refresh</button>
        </div>
      </div>

      <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
        {models.length === 0 ? <div>No models yet — train one from Home</div> : models.map(m => (
          <ModelCard
            key={m.uuid}
            model={m}
            onSelect={onSelect}
            onDelete={deleteModel}
          />

        ))}
      </div>
    </div>
  );
}
