import React, { useState, useRef } from 'react';

const MAX_SIZE_BYTES = 20 * 1024 * 1024; // 20 MB

export default function UploadView({ onFileSelected, onError }) {
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef(null);

  const validateAndProceed = (file) => {
    if (!file) return;

    // Check file size (0 bytes)
    if (file.size === 0) {
      onError('EMPTY_FILE');
      return;
    }

    // Check file size (> 20 MB)
    if (file.size > MAX_SIZE_BYTES) {
      onError('FILE_TOO_LARGE');
      return;
    }

    // Check file extension
    const name = file.name || '';
    if (!name.toLowerCase().endsWith('.pdf') && file.type !== 'application/pdf') {
      onError('INVALID_FILE_TYPE');
      return;
    }

    onFileSelected(file);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    setIsDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      validateAndProceed(e.dataTransfer.files[0]);
    }
  };

  const handleInputChange = (e) => {
    if (e.target.files && e.target.files.length > 0) {
      validateAndProceed(e.target.files[0]);
    }
  };

  return (
    <div className="upload-container">
      <div className="header-block">
        <span className="institution-badge">K.S. INSTITUTE OF TECHNOLOGY</span>
        <h1 className="main-title">LibreReq</h1>
        <p className="subtitle">Upload a VTU syllabus PDF to generate the Books Indent</p>
      </div>

      <div
        className={`dropzone ${isDragging ? 'dragging' : ''}`}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onClick={() => fileInputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            fileInputRef.current?.click();
          }
        }}
        aria-label="Upload syllabus PDF"
      >
        <div className="dropzone-icon" aria-hidden="true">📄</div>
        <h2 className="dropzone-title">Drag & drop your VTU Syllabus PDF here</h2>
        <p className="dropzone-meta">Supports official VTU Syllabus PDFs • Maximum file size 20 MB</p>

        <button
          type="button"
          className="btn btn-primary choose-btn"
          onClick={(e) => {
            e.stopPropagation();
            fileInputRef.current?.click();
          }}
        >
          Choose PDF
        </button>

        <input
          ref={fileInputRef}
          type="file"
          id="syllabus-file"
          accept=".pdf,application/pdf"
          style={{ display: 'none' }}
          onChange={handleInputChange}
          data-testid="file-input"
        />
      </div>

      <div className="info-footer">
        <span>No login required</span>
        <span>•</span>
        <span>Extracts Textbooks & References</span>
        <span>•</span>
        <span>Generates official KSIT Excel & PDF</span>
      </div>
    </div>
  );
}
