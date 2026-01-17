import React, { useContext } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AuthContext } from "../context/AuthContext";

export default function NavBar() {
  const { user, dispatch } = useContext(AuthContext);
  const navigate = useNavigate();

  const handleLogout = () => {
    dispatch({ type: "LOGOUT" });
    // clear any selected model
    localStorage.removeItem("selected_model_uuid");
    localStorage.removeItem("selected_model_name");
    localStorage.removeItem("access_token");
    navigate("/");
  };

  return (
    <nav style={{
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between",
      padding: "10px 18px",
      background: "#0f172a",
      color: "#fff",
      boxShadow: "0 2px 6px rgba(0,0,0,0.15)"
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
        <Link to="/" style={{ textDecoration: "none", color: "white", display: "flex", alignItems: "center", gap: 8 }}>
          {/* simple SVG logo */}
          <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
            <rect x="3" y="3" width="7" height="7" rx="1"></rect>
            <rect x="14" y="3" width="7" height="7" rx="1"></rect>
            <rect x="14" y="14" width="7" height="7" rx="1"></rect>
            <rect x="3" y="14" width="7" height="7" rx="1"></rect>
          </svg>
          <strong>ImageClassifier</strong>
        </Link>
      </div>

      <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
        <Link to="/" style={{ color: "#cbd5e1", textDecoration: "none" }}>Home</Link>
        {user ? (
          <>
            <Link to="/dashboard" style={{ color: "#cbd5e1", textDecoration: "none" }}>Dashboard</Link>
            <Link to="/test" style={{ color: "#cbd5e1", textDecoration: "none" }}>Test</Link>
            <div style={{ padding: "6px 10px", background: "#1f2937", borderRadius: 6 }}>{user.username}</div>
            <button onClick={handleLogout} style={{ background: "#ef4444", color: "white", border: "none", padding: "6px 10px", borderRadius: 6, cursor: "pointer" }}>
              Logout
            </button>
          </>
        ) : (
          <>
            <Link to="/login" style={{ color: "#cbd5e1", textDecoration: "none" }}>Login</Link>
            <Link to="/register" style={{ color: "#cbd5e1", textDecoration: "none" }}>Register</Link>
          </>
        )}
      </div>
    </nav>
  );
}
