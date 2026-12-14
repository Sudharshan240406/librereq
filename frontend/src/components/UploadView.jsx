import React, { useState, useRef } from 'react';
import { mapErrorToMessage } from '../utils/errorMapper';

const MAX_SIZE_BYTES = 20 * 1024 * 1024; // 20 MB

export default function UploadView({ onFileSelected, isWakingUp = false }) {
  const [isDragging, setIsDragging] = useState(false);
  const [inlineError, setInlineError] = useState(null);
  const fileInputRef = useRef(null);

  const validateAndProceed = (file) => {
    if (!file) return;

    if (file.size === 0) {
      setInlineError(mapErrorToMessage('EMPTY_FILE'));
      return;
    }

    if (file.size > MAX_SIZE_BYTES) {
      setInlineError(mapErrorToMessage('FILE_TOO_LARGE'));
      return;
    }

    const name = file.name || '';
    if (!name.toLowerCase().endsWith('.pdf') && file.type !== 'application/pdf') {
      setInlineError(mapErrorToMessage('INVALID_FILE_TYPE'));
      return;
    }

    setInlineError(null);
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
    e.target.value = '';
  };

  return (
    <div className="upload-wrapper state-enter">
      <div className="work-card upload-card">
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
          <div className="upload-icon-circle" aria-hidden="true">
            <svg
              width="24"
              height="24"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
              <polyline points="17 8 12 3 7 8" />
              <line x1="12" y1="3" x2="12" y2="15" />
            </svg>
          </div>

          <h2 className="drop-tray-heading" tabIndex={-1}>
            Drop the syllabus PDF here
          </h2>
          <p className="drop-tray-sub">
            or pick the file from your computer
          </p>

          <div className="upload-chips" aria-label="Accepted file requirements">
            <span className="upload-chip">PDF only</span>
            <span className="upload-chip">Up to 20 MB</span>
            <span className="upload-chip">VTU syllabus</span>
          </div>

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

        {inlineError && (
          <p
            className="upload-inline-error"
            role="alert"
            data-testid="error-message"
          >
            {inlineError}
          </p>
        )}

        {isWakingUp && (
          <p
            className="cold-start-notice"
            role="status"
            data-testid="cold-start-notice"
          >
            The server is waking up. The first upload can take up to a minute.
          </p>
        )}
      </div>

      <p className="upload-reassurance">
        <svg
          width="16"
          height="16"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <polyline points="20 6 9 17 4 12" />
        </svg>
        <span>You get the Excel and the PDF in the KSIT format.</span>
      </p>
    </div>
  );
}
