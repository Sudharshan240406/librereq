import { describe, it, expect } from 'vitest';
import { apiUrl, normalizeBaseUrl } from '../api';

describe('apiUrl helper', () => {
  it('returns relative path when base is empty', () => {
    expect(normalizeBaseUrl('')).toBe('');
    expect(apiUrl('/api/process', '')).toBe('/api/process');
    expect(apiUrl('/health', '')).toBe('/health');
  });

  it('joins base without trailing slash cleanly', () => {
    expect(apiUrl('/api/process', 'https://api.example.com')).toBe(
      'https://api.example.com/api/process'
    );
    expect(apiUrl('api/process', 'https://api.example.com')).toBe(
      'https://api.example.com/api/process'
    );
  });

  it('strips trailing slashes from base URL', () => {
    expect(apiUrl('/api/process', 'https://api.example.com/')).toBe(
      'https://api.example.com/api/process'
    );
    expect(apiUrl('/health', 'https://api.example.com///')).toBe(
      'https://api.example.com/health'
    );
  });

  it('preserves query strings on download and API paths', () => {
    expect(apiUrl('/api/download/123/pdf?watermark=true', '')).toBe(
      '/api/download/123/pdf?watermark=true'
    );
    expect(
      apiUrl('/api/download/123/pdf?watermark=false', 'https://api.example.com/')
    ).toBe('https://api.example.com/api/download/123/pdf?watermark=false');
  });
});
