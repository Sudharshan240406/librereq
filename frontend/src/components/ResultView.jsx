import React, { useState, useEffect } from 'react';
import { apiUrl } from '../api';

const STORAGE_KEY = 'librereq_pdf_watermark';

export default function ResultView({ data, onReset }) {
  const [watermarkOn, setWatermarkOn] = useState(() => {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved !== null) {
      return saved === 'true';
    }
    return data?.watermark_default !== undefined ? data.watermark_default : true;
  });

  const [previewOpen, setPreviewOpen] = useState(false);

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

  const excelUrl = apiUrl(data?.downloads?.xlsx || `/api/download/${data?.syllabus_id}/xlsx`);
  const basePdfUrl = apiUrl(data?.downloads?.pdf || `/api/download/${data?.syllabus_id}/pdf`);
  const pdfUrl = `${basePdfUrl}?watermark=${watermarkOn}`;

  const warnings = data?.warnings || [];
  const courses = data?.courses || [];
  const courseCount = data?.course_count || courses.length || 0;
  const bookCount = data?.book_count || 0;
  const isSimplePdf = data?.pdf_method === 'reportlab';

  return (
    <div className="work-card result-card result-container state-enter" id="result-section">
      <div className="result-heading-row">
        <span className="sage-check-circle" aria-hidden="true">
          <svg
            width="14"
            height="14"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.8"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <polyline points="20 6 9 17 4 12" />
          </svg>
        </span>
        <h2 className="result-main-heading main-title" tabIndex={-1}>
          Books Indent is ready
        </h2>
      </div>

      {/* Three Stat Tiles */}
      <div className="summary-grid">
        <div className="summary-tile">
          <span className="summary-label">Semester</span>
          <span className="summary-value" data-testid="summary-semester">
            {data?.semester ? `Sem ${data.semester}` : 'V'}
          </span>
        </div>
        <div className="summary-tile">
          <span className="summary-label">Courses</span>
          <span className="summary-value" data-testid="summary-courses">
            {courseCount}
          </span>
        </div>
        <div className="summary-tile">
          <span className="summary-label">Books</span>
          <span className="summary-value" data-testid="summary-books">
            {bookCount}
          </span>
        </div>
      </div>

      {isSimplePdf && (
        <p className="pdf-fallback-note" data-testid="pdf-fallback-note">
          This PDF uses the simple layout, so it may differ a little from the Excel.
        </p>
      )}

      {/* Download Buttons */}
      <div className="actions-section">
        <div className="actions-row">
          <a
            href={excelUrl}
            id="download-excel-link"
            className="btn btn-excel"
            download
            data-testid="download-excel-btn"
          >
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
              <polyline points="7 10 12 15 17 10" />
              <line x1="12" y1="15" x2="12" y2="3" />
            </svg>
            Download Excel (.xlsx)
          </a>

          <a
            href={pdfUrl}
            id="download-pdf-link"
            className="btn btn-pdf"
            download
            data-testid="download-pdf-btn"
          >
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
              <polyline points="14 2 14 8 20 8" />
              <line x1="16" y1="13" x2="8" y2="13" />
              <line x1="16" y1="17" x2="8" y2="17" />
            </svg>
            Download PDF
          </a>
        </div>

        {/* Watermark Row */}
        <div className="watermark-row">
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

          <span id="watermark-label" className="watermark-label">
            KSIT watermark on the PDF
          </span>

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

      {/* Warnings Box */}
      {warnings.length > 0 && (
        <div className="warnings-box" role="alert">
          <h3 className="warnings-heading">Please check these entries</h3>
          <ul className="warnings-list">
            {warnings.map((warn, idx) => (
              <li key={idx}>{warn}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Collapsible Preview Table */}
      {courses.length > 0 && (
        <div className="preview-section">
          <button
            type="button"
            className="btn-preview-toggle"
            onClick={() => setPreviewOpen(!previewOpen)}
            aria-expanded={previewOpen}
            data-testid="preview-toggle-btn"
          >
            <span className="preview-toggle-left">
              <svg
                className={`preview-chevron ${previewOpen ? 'chevron-open' : ''}`}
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
                <polyline points="6 9 12 15 18 9" />
              </svg>
              <span>
                {previewOpen
                  ? 'Hide extracted books preview'
                  : 'Show extracted books preview'}
              </span>
            </span>
            <span className="preview-count">
              {bookCount} books across {courses.length} courses
            </span>
          </button>

          {previewOpen && (
            <div
              className="preview-table-container"
              data-testid="preview-table-container"
            >
              <table className="preview-table">
                <thead>
                  <tr>
                    <th style={{ width: '36px' }}>#</th>
                    <th>Book title</th>
                    <th>Author(s)</th>
                    <th>Publisher / edition / year</th>
                    <th style={{ width: '96px' }}>Type</th>
                  </tr>
                </thead>
                <tbody>
                  {courses.map((course, cIdx) => (
                    <React.Fragment key={cIdx}>
                      <tr className="course-heading-row">
                        <td colSpan={5}>
                          <span className="course-code-badge">
                            {course.course_code}
                          </span>
                          <span className="course-title-text">
                            {course.course_title}
                          </span>
                        </td>
                      </tr>
                      {(course.books || []).map((b, bIdx) => (
                        <tr key={`${cIdx}-${bIdx}`} className="book-data-row">
                          <td className="col-num">{bIdx + 1}</td>
                          <td className="book-title-cell">{b.title}</td>
                          <td className="book-authors-cell">{b.authors || '—'}</td>
                          <td className="book-pub-cell">
                            {[b.publisher, b.edition, b.year]
                              .filter(Boolean)
                              .join(', ') || '—'}
                          </td>
                          <td className="book-type-cell">
                            <span
                              className={`type-pill ${
                                b.type === 'text' ? 'pill-text' : 'pill-ref'
                              }`}
                            >
                              {b.type === 'text' ? 'Text' : 'Reference'}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </React.Fragment>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Reset Row */}
      <div className="reset-row">
        <button
          type="button"
          className="btn btn-outline-quiet"
          onClick={onReset}
          data-testid="reset-btn"
        >
          Process another syllabus
        </button>
      </div>
    </div>
  );
}
