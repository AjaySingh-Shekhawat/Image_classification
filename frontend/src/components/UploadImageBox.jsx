
import React, { useState } from "react";

export default function UploadImageBox({ onFileSelect }) {
  const [file, setFile] = useState(null);
  const handleChange = (e) => {
    const f = e.target.files[0];
    setFile(f);
    if (onFileSelect) onFileSelect(f);
  };

  return (
    <div>
      <input type="file" accept="image/*" onChange={handleChange} />
      {file && <div>{file.name}</div>}
    </div>
  );
}

