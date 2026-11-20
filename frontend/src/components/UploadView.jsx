import React, { useState, useRef } from 'react';

const MAX_SIZE_BYTES = 20 * 1024 * 1024; // 20 MB

export default function UploadView({ onFileSelected, onError }) {
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef(null);

  const validateAndProceed = (file) => {
    if (!file) return;

    if (file.size === 0) {
      onError('EMPTY_FILE');
      return;
    }

    if (file.size > MAX_SIZE_BYTES) {
      onError('FILE_TOO_LARGE');
      return;
    }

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
    <div className="upload-container drop-tray-container">
      <div
        className={`drop-tray dropzone ${isDragging ? 'dragging' : ''}`}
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
        <div className="drop-tray-icon" aria-hidden="true">
          <svg
            width="44"
            height="44"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.75"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
            <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
            <path d="M12 6v6" />
            <path d="M9 9l3-3 3 3" />
          </svg>
        </div>

        <h2 className="drop-tray-heading" tabIndex={-1}>
          Drag and drop the syllabus PDF here
        </h2>
        <p className="drop-tray-meta">
          VTU syllabus, PDF only. Maximum file size 20 MB.
        </p>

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
          data-testid="file-input"
          accept=".pdf,application/pdf"
          style={{ display: 'none' }}
          onChange={handleInputChange}
        />
      </div>
    </div>
  );
}
