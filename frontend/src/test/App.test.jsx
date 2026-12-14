import React from 'react';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../App';
import ResultView from '../components/ResultView';
import { ERROR_MESSAGES } from '../utils/errorMapper';

describe('LibreReq App States and Watermark Integration', () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
    vi.restoreAllMocks();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('State 1 (UPLOAD): renders title, subtitle, choose button, and drag-and-drop zone', () => {
    render(<App />);

    expect(screen.getByText('LibreReq')).toBeInTheDocument();
    expect(screen.getByText("Turn a VTU syllabus into the library's Books Indent.")).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /choose pdf/i })).toBeInTheDocument();
    expect(screen.getByText(/Drop the syllabus PDF here/i)).toBeInTheDocument();
    expect(screen.getByText('Up to 20 MB')).toBeInTheDocument();
  });

  it('State 1 (UPLOAD): client-side check prevents non-PDF and displays inline error', async () => {
    render(<App />);

    const fileInput = screen.getByTestId('file-input');
    const fakeTxtFile = new File(['hello text'], 'test.txt', { type: 'text/plain' });

    fireEvent.change(fileInput, { target: { files: [fakeTxtFile] } });

    expect(await screen.findByText(ERROR_MESSAGES.INVALID_FILE_TYPE)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /choose pdf/i })).toBeInTheDocument();
  });

  it('State 1 (UPLOAD): client-side check prevents files > 20 MB inline', async () => {
    render(<App />);

    const fileInput = screen.getByTestId('file-input');
    // Create oversized file mock (21 MB)
    const largeFile = new File([''], 'huge.pdf', { type: 'application/pdf' });
    Object.defineProperty(largeFile, 'size', { value: 21 * 1024 * 1024 });

    fireEvent.change(fileInput, { target: { files: [largeFile] } });

    expect(await screen.findByText(ERROR_MESSAGES.FILE_TOO_LARGE)).toBeInTheDocument();
  });

  it('State 2 (PROCESSING) & State 3 (RESULT): handles successful syllabus upload', async () => {
    const mockResponse = {
      syllabus_id: 'test-uuid-1234',
      semester: 'V',
      course_count: 9,
      book_count: 39,
      warnings: ['Course code BAI515A normalised to BCS515A'],
      pdf_method: 'libreoffice',
      watermark_default: true,
      downloads: {
        xlsx: '/api/download/test-uuid-1234/xlsx',
        pdf: '/api/download/test-uuid-1234/pdf'
      },
      courses: [
        {
          course_code: 'BCS501',
          course_title: 'Software Engineering',
          semester: 'V',
          books: [
            {
              title: 'Software Engineering A Practitioners approach',
              authors: 'Roger S. Pressman',
              publisher: 'Tata McGraw Hill',
              edition: '7th Edition',
              year: '2010',
              type: 'text'
            }
          ]
        }
      ]
    };

    global.fetch = vi.fn().mockImplementation((url) => {
      if (String(url).includes('/health')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({ status: 'ok' })
        });
      }
      return new Promise((resolve) => {
        setTimeout(() => {
          resolve({
            ok: true,
            status: 200,
            json: async () => mockResponse
          });
        }, 150);
      });
    });

    render(<App />);

    const fileInput = screen.getByTestId('file-input');
    const validPdf = new File(['%PDF-1.4 dummy'], 'syllabus.pdf', { type: 'application/pdf' });
    fireEvent.change(fileInput, { target: { files: [validPdf] } });

    // Enters PROCESSING state
    expect(await screen.findByTestId('processing-status')).toBeInTheDocument();

    // Resolves to RESULT state
    expect(await screen.findByText('Books Indent is ready')).toBeInTheDocument();
    expect(screen.getByTestId('summary-semester')).toHaveTextContent('Sem V');
    expect(screen.getByTestId('summary-courses')).toHaveTextContent('9');
    expect(screen.getByTestId('summary-books')).toHaveTextContent('39');
    expect(screen.queryByTestId('pdf-fallback-note')).not.toBeInTheDocument();

    // Warnings list
    expect(screen.getByText('Please check these entries')).toBeInTheDocument();
    expect(screen.getByText(/BAI515A normalised to BCS515A/)).toBeInTheDocument();

    // Download buttons
    expect(screen.getByTestId('download-excel-btn')).toHaveAttribute('href', '/api/download/test-uuid-1234/xlsx');

    // Watermark switch on by default
    const switchBtn = screen.getByTestId('watermark-switch');
    const statusText = screen.getByTestId('watermark-status-text');
    const pdfBtn = screen.getByTestId('download-pdf-btn');

    expect(switchBtn).toHaveAttribute('aria-checked', 'true');
    expect(statusText).toHaveTextContent('On');
    expect(pdfBtn).toHaveAttribute('href', '/api/download/test-uuid-1234/pdf?watermark=true');

    // Toggle switch OFF
    fireEvent.click(switchBtn);
    expect(switchBtn).toHaveAttribute('aria-checked', 'false');
    expect(statusText).toHaveTextContent('Off');
    expect(pdfBtn).toHaveAttribute('href', '/api/download/test-uuid-1234/pdf?watermark=false');
    expect(localStorage.getItem('librereq_pdf_watermark')).toBe('false');

    // Collapsible preview
    const previewToggle = screen.getByTestId('preview-toggle-btn');
    fireEvent.click(previewToggle);
    expect(screen.getByText('Software Engineering A Practitioners approach')).toBeInTheDocument();
    expect(screen.getByText('Roger S. Pressman')).toBeInTheDocument();

    // "Process another syllabus" button resets back to UPLOAD state
    fireEvent.click(screen.getByTestId('reset-btn'));
    expect(screen.getByText("Turn a VTU syllabus into the library's Books Indent.")).toBeInTheDocument();
  });

  it('ResultView shows ReportLab fallback note only when pdf_method is reportlab', () => {
    const dummyData = {
      syllabus_id: 'abc',
      pdf_method: 'reportlab',
      downloads: { xlsx: '/api/download/abc/xlsx', pdf: '/api/download/abc/pdf' },
      watermark_default: true,
      courses: []
    };

    render(<ResultView data={dummyData} onReset={() => {}} />);
    expect(screen.getByTestId('pdf-fallback-note')).toHaveTextContent(
      'This PDF uses the simple layout, so it may differ a little from the Excel.'
    );
  });

  it('Watermark Switch: respects pre-existing browser localStorage preference', () => {
    localStorage.setItem('librereq_pdf_watermark', 'false');

    const dummyData = {
      syllabus_id: 'abc',
      downloads: { xlsx: '/api/download/abc/xlsx', pdf: '/api/download/abc/pdf' },
      watermark_default: true,
      courses: []
    };

    render(<ResultView data={dummyData} onReset={() => {}} />);

    const switchBtn = screen.getByTestId('watermark-switch');
    const statusText = screen.getByTestId('watermark-status-text');
    const pdfBtn = screen.getByTestId('download-pdf-btn');

    // Should initialize to OFF because localStorage had 'false'
    expect(switchBtn).toHaveAttribute('aria-checked', 'false');
    expect(statusText).toHaveTextContent('Off');
    expect(pdfBtn).toHaveAttribute('href', '/api/download/abc/pdf?watermark=false');

    // Toggling ON updates localStorage and PDF href
    fireEvent.click(switchBtn);
    expect(switchBtn).toHaveAttribute('aria-checked', 'true');
    expect(statusText).toHaveTextContent('On');
    expect(pdfBtn).toHaveAttribute('href', '/api/download/abc/pdf?watermark=true');
    expect(localStorage.getItem('librereq_pdf_watermark')).toBe('true');
  });

  it('Cold start notice: appears after 5s while /health is pending and disappears on response without blocking upload', async () => {
    vi.useFakeTimers();

    let resolveHealth;
    global.fetch = vi.fn().mockImplementation((url) => {
      if (String(url).includes('/health')) {
        return new Promise((resolve) => {
          resolveHealth = resolve;
        });
      }
      return Promise.resolve({ ok: true, json: async () => ({}) });
    });

    render(<App />);

    expect(screen.queryByTestId('cold-start-notice')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /choose pdf/i })).toBeEnabled();

    await act(async () => {
      vi.advanceTimersByTime(5000);
    });

    expect(screen.getByTestId('cold-start-notice')).toHaveTextContent(
      'The server is waking up. The first upload can take up to a minute.'
    );
    expect(screen.getByRole('button', { name: /choose pdf/i })).toBeEnabled();

    await act(async () => {
      resolveHealth({ ok: true, status: 200, json: async () => ({ status: 'ok' }) });
    });

    expect(screen.queryByTestId('cold-start-notice')).not.toBeInTheDocument();
  });
});
