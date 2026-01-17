

import React, { useContext } from "react";
import UploadZipBox from "../components/UploadZipBox";
import { AuthContext } from "../context/AuthContext";
import { useNavigate, Link } from "react-router-dom";

export default function Home() {
  const { user } = useContext(AuthContext);
  const navigate = useNavigate();

  const onFinish = () => {
    if (user) navigate("/dashboard");
  };

  return (
    <div style={{ padding: 20 }}>
      <h1>Image Classifier</h1>
      <p>Train models quickly by uploading two labeled zip folders (train & validation / class folders).</p>

      {!user ? (
        <div style={{ marginTop: 20 }}>
          <div style={{ marginBottom: 10 }}>Please login or register to train models.</div>
          <div style={{ display: "flex", gap: 8 }}>
            <Link to="/login"><button>Login</button></Link>
            <Link to="/register"><button>Register</button></Link>
          </div>
        </div>
      ) : (
        <div>
          <div style={{ marginBottom: 12 }}>Welcome back, <b>{user.username}</b>. Upload dataset to start training.</div>
          <UploadZipBox user_uuid={user?.uuid} onFinish={onFinish} />
          <div style={{ marginTop: 12 }}>
            <button onClick={() => navigate("/dashboard")}>Go to Dashboard</button>
          </div>
        </div>
      )}
    </div>
  );
}
