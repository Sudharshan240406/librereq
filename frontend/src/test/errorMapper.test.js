import { describe, it, expect } from 'vitest';
import { mapErrorToMessage, ERROR_MESSAGES } from '../utils/errorMapper';

describe('errorMapper', () => {
  it('maps INVALID_FILE_TYPE correctly', () => {
    expect(mapErrorToMessage('INVALID_FILE_TYPE')).toBe(ERROR_MESSAGES.INVALID_FILE_TYPE);
    expect(mapErrorToMessage({ error_code: 'INVALID_FILE_TYPE' })).toBe(ERROR_MESSAGES.INVALID_FILE_TYPE);
  });

  it('maps EMPTY_FILE correctly', () => {
    expect(mapErrorToMessage('EMPTY_FILE')).toBe(ERROR_MESSAGES.EMPTY_FILE);
    expect(mapErrorToMessage({ error_code: 'EMPTY_FILE' })).toBe(ERROR_MESSAGES.EMPTY_FILE);
  });

  it('maps FILE_TOO_LARGE correctly', () => {
    expect(mapErrorToMessage('FILE_TOO_LARGE')).toBe(ERROR_MESSAGES.FILE_TOO_LARGE);
    expect(mapErrorToMessage({ error_code: 'FILE_TOO_LARGE' })).toBe(ERROR_MESSAGES.FILE_TOO_LARGE);
  });

  it('maps SCANNED_PDF_NOT_SUPPORTED correctly', () => {
    expect(mapErrorToMessage('SCANNED_PDF_NOT_SUPPORTED')).toBe(ERROR_MESSAGES.SCANNED_PDF_NOT_SUPPORTED);
    expect(mapErrorToMessage({ error_code: 'SCANNED_PDF_NOT_SUPPORTED' })).toBe(ERROR_MESSAGES.SCANNED_PDF_NOT_SUPPORTED);
  });

  it('maps NO_COURSES_FOUND correctly', () => {
    expect(mapErrorToMessage('NO_COURSES_FOUND')).toBe(ERROR_MESSAGES.NO_COURSES_FOUND);
    expect(mapErrorToMessage({ error_code: 'NO_COURSES_FOUND' })).toBe(ERROR_MESSAGES.NO_COURSES_FOUND);
  });

  it('maps network failure correctly', () => {
    expect(mapErrorToMessage(new Error('Failed to fetch'))).toBe(ERROR_MESSAGES.NETWORK_ERROR);
    expect(mapErrorToMessage('NETWORK_ERROR')).toBe(ERROR_MESSAGES.NETWORK_ERROR);
  });

  it('maps timeout correctly', () => {
    const abortErr = new Error('The operation was aborted');
    abortErr.name = 'AbortError';
    expect(mapErrorToMessage(abortErr)).toBe(ERROR_MESSAGES.TIMEOUT_ERROR);
    expect(mapErrorToMessage('TIMEOUT_ERROR')).toBe(ERROR_MESSAGES.TIMEOUT_ERROR);
  });

  it('maps unknown errors without exposing raw stack or JSON', () => {
    expect(mapErrorToMessage(null)).toBe(ERROR_MESSAGES.UNKNOWN_ERROR);
    expect(mapErrorToMessage({})).toBe(ERROR_MESSAGES.UNKNOWN_ERROR);
  });
});
