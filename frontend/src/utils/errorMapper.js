/**
 * Plain-language error code mapping for LibreReq.
 * Ensures the professor never sees raw JSON or stack traces.
 */
export const ERROR_MESSAGES = {
  INVALID_FILE_TYPE:
    'The selected file is not a valid PDF. Please upload an official VTU syllabus PDF (.pdf).',
  EMPTY_FILE:
    'The selected file is empty (0 bytes). Please choose a valid VTU syllabus PDF.',
  FILE_TOO_LARGE:
    'The file size exceeds the 20 MB limit. Please upload a syllabus PDF under 20 MB.',
  SCANNED_PDF_NOT_SUPPORTED:
    'This PDF appears to be a scanned image or contains no readable digital text. Please upload an official digital VTU syllabus PDF.',
  NO_COURSES_FOUND:
    'This PDF does not look like a VTU syllabus. No course header (title, semester, course code) was found. Please upload the official VTU syllabus PDF.',
  NO_BOOKS_FOUND:
    'No textbook or reference book entries could be detected in this PDF. Please verify it contains a readable Textbooks or Suggested Learning Resources section.',
  NETWORK_ERROR:
    'Unable to reach the server. Please check your network connection and try again.',
  TIMEOUT_ERROR:
    'Processing timed out after 120 seconds. The file may be unusually complex or the server is busy. Please try again.',
  UNKNOWN_ERROR:
    'An unexpected error occurred while processing the syllabus. Please try again.'
};

/**
 * Maps an error object, string, or error_code into friendly plain language.
 *
 * @param {string|object} error - The error string, code, or response object
 * @returns {string} User-friendly explanation
 */
export function mapErrorToMessage(error) {
  if (!error) return ERROR_MESSAGES.UNKNOWN_ERROR;

  if (typeof error === 'string') {
    const code = error.trim().toUpperCase();
    if (ERROR_MESSAGES[code]) {
      return ERROR_MESSAGES[code];
    }
    if (code.includes('TIMEOUT') || code.includes('ABORT')) {
      return ERROR_MESSAGES.TIMEOUT_ERROR;
    }
    if (code.includes('NETWORK') || code.includes('FAILED TO FETCH')) {
      return ERROR_MESSAGES.NETWORK_ERROR;
    }
    return error;
  }

  // Handle error object { error_code, message } or standard Error
  const code = error.error_code || error.code;
  if (code && ERROR_MESSAGES[code]) {
    return ERROR_MESSAGES[code];
  }

  if (error.name === 'AbortError' || error.message?.includes('timeout') || error.message?.includes('aborted')) {
    return ERROR_MESSAGES.TIMEOUT_ERROR;
  }

  if (error.message?.includes('Failed to fetch') || error.message?.includes('NetworkError')) {
    return ERROR_MESSAGES.NETWORK_ERROR;
  }

  if (error.message && typeof error.message === 'string') {
    return error.message;
  }

  return ERROR_MESSAGES.UNKNOWN_ERROR;
}
