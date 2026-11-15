import React, { useState, useEffect } from 'react';

const STORAGE_KEY = 'librereq_pdf_watermark';

export default function ResultView({ data, onReset }) {
  // Read initial watermark preference from localStorage, or fall back to API default (true)
  const [watermarkOn, setWatermarkOn] = useState(() => {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved !== null) {
      return saved === 'true';
    }
    return data?.watermark_default !== undefined ? data.watermark_default : true;
  });

  const [previewOpen, setPreviewOpen] = useState(false);

  // Sync state to localStorage whenever toggled
  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, watermarkOn ? 'true' : 'false');
  }, [watermarkOn]);

  const toggleWatermark = () => {
    setWatermarkOn((prev) => !prev);
  };

  const handleSwitchKeydown = (e) => {
    if (e.key === ' ' || e.key === 'Enter') {
      e.preventDefault();
      toggleWatermark();
    }
  };

  const excelUrl = data?.downloads?.xlsx || `/api/download/${data?.syllabus_id}/xlsx`;
  const basePdfUrl = data?.downloads?.pdf || `/api/download/${data?.syllabus_id}/pdf`;
  const pdfUrl = `${basePdfUrl}?watermark=${watermarkOn}`;

  const warnings = data?.warnings || [];
  const courses = data?.courses || [];

  return (
    <div className="result-container" id="result-section">
      <div className="header-block">
        <span className="institution-badge">K.S. INSTITUTE OF TECHNOLOGY</span>
        <h1 className="main-title">LibreReq</h1>
        <p className="subtitle">Official KSIT Books Indent generated successfully</p>
      </div>

      {/* Summary Cards */}
      <div className="summary-grid">
        <div className="summary-card">
          <span className="summary-label">Semester</span>
          <span className="summary-value" data-testid="summary-semester">
            {data?.semester ? `Sem ${data.semester}` : 'V'}
          </span>
        </div>
        <div className="summary-card">
          <span className="summary-label">Courses Extracted</span>
          <span className="summary-value" data-testid="summary-courses">
            {data?.course_count || courses.length || 0}
          </span>
        </div>
        <div className="summary-card">
          <span className="summary-label">Total Books</span>
          <span className="summary-value" data-testid="summary-books">
            {data?.book_count || 0}
          </span>
        </div>
        <div className="summary-card">
          <span className="summary-label">PDF Method</span>
          <span className="summary-value summary-method" data-testid="summary-pdf-method">
            {data?.pdf_method || 'libreoffice'}
          </span>
        </div>
      </div>

      {/* Warnings Yellow Box */}
      {warnings.length > 0 && (
        <div className="warnings-box" role="alert">
          <div className="warnings-header">
            <span className="warnings-icon" aria-hidden="true">⚠️</span>
            <h3 className="warnings-title">Please check these entries</h3>
          </div>
          <ul className="warnings-list">
            {warnings.map((warn, idx) => (
              <li key={idx}>{warn}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Download Action Section */}
      <div className="download-card">
        <h2 className="download-card-title">Download Books Indent</h2>
        <p className="download-card-subtitle">
          Ready to submit to the Library and Information Centre.
        </p>

        <div className="download-buttons-group">
          <a
            href={excelUrl}
            id="download-excel-link"
            className="btn btn-download btn-excel"
            download
            data-testid="download-excel-btn"
          >
            📊 Download Excel
          </a>

          <a
            href={pdfUrl}
            id="download-pdf-link"
            className="btn btn-download btn-pdf"
            download
            data-testid="download-pdf-btn"
          >
            📑 Download PDF
          </a>
        </div>

        {/* Watermark Switch Control */}
        <div className="watermark-switch-row">
          <span id="watermark-label" className="watermark-label">
            KSIT watermark on PDF
          </span>

          <div className="switch-wrapper">
            <button
              type="button"
              role="switch"
              id="watermark-toggle"
              aria-labelledby="watermark-label"
              aria-checked={watermarkOn}
              tabIndex={0}
              className={`switch-control ${watermarkOn ? 'switch-on' : 'switch-off'}`}
              onClick={toggleWatermark}
              onKeyDown={handleSwitchKeydown}
              data-testid="watermark-switch"
            >
              <span className="switch-thumb" />
            </button>

            <span
              id="watermark-status-text"
              className={`switch-status-badge ${watermarkOn ? 'status-on' : 'status-off'}`}
              aria-live="polite"
              data-testid="watermark-status-text"
            >
              {watermarkOn ? 'On' : 'Off'}
            </span>
          </div>
        </div>
      </div>

      {/* Collapsible Read-Only Preview Table */}
      {courses.length > 0 && (
        <div className="preview-container">
          <button
            type="button"
            className="btn-preview-toggle"
            onClick={() => setPreviewOpen(!previewOpen)}
            aria-expanded={previewOpen}
            data-testid="preview-toggle-btn"
          >
            <span>{previewOpen ? '▼ Hide Extracted Books Preview' : '▶ Show Extracted Books Preview'}</span>
            <span className="preview-count">({data?.book_count || 0} books across {courses.length} courses)</span>
          </button>

          {previewOpen && (
            <div className="preview-content" data-testid="preview-table-container">
              {courses.map((course, cIdx) => (
                <div key={cIdx} className="course-preview-block">
                  <div className="course-preview-header">
                    <span className="course-code-tag">{course.course_code}</span>
                    <strong className="course-title-text">{course.course_title}</strong>
                    <span className="course-sem-tag">Sem {course.semester}</span>
                  </div>

                  <div className="table-responsive">
                    <table className="books-table">
                      <thead>
                        <tr>
                          <th style={{ width: '45px' }}>#</th>
                          <th>Book Title</th>
                          <th>Author(s)</th>
                          <th>Publisher / Edition / Year</th>
                          <th style={{ width: '90px' }}>Type</th>
                        </tr>
                      </thead>
                      <tbody>
                        {(course.books || []).map((b, bIdx) => (
                          <tr key={bIdx}>
                            <td>{bIdx + 1}</td>
                            <td className="book-title-cell">{b.title}</td>
                            <td>{b.authors || '—'}</td>
                            <td>
                              {[b.publisher, b.edition, b.year].filter(Boolean).join(', ') || '—'}
                            </td>
                            <td>
                              <span className={`type-pill ${b.type === 'text' ? 'pill-text' : 'pill-ref'}`}>
                                {b.type === 'text' ? 'Text' : 'Reference'}
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Reset Button */}
      <div className="reset-row">
        <button
          type="button"
          className="btn btn-secondary"
          onClick={onReset}
          data-testid="reset-btn"
        >
          Process another syllabus
        </button>
      </div>
    </div>
  );
}
