import React from 'react';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, act } from '@testing-library/react';
import ShelfLoader from '../components/ShelfLoader';

describe('ShelfLoader Component', () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('renders SVG with role img, title, desc, and polite aria-live status container', () => {
    render(<ShelfLoader />);

    const svg = screen.getByRole('img', { name: /books sliding onto a library shelf/i });
    expect(svg).toBeInTheDocument();

    const statusElem = screen.getByTestId('processing-status');
    expect(statusElem).toHaveTextContent('Opening the PDF');

    const politeContainer = statusElem.closest('[aria-live="polite"]');
    expect(politeContainer).toBeInTheDocument();

    expect(screen.getByText('This usually takes under a minute.')).toBeInTheDocument();
  });

  it('cycles through status steps over time', () => {
    render(<ShelfLoader />);

    expect(screen.getByTestId('processing-status')).toHaveTextContent('Opening the PDF');

    // Advance 3s interval + 300ms fade transition
    act(() => {
      vi.advanceTimersByTime(3300);
    });
    expect(screen.getByTestId('processing-status')).toHaveTextContent('Finding the book lists');

    act(() => {
      vi.advanceTimersByTime(3300);
    });
    expect(screen.getByTestId('processing-status')).toHaveTextContent('Sorting titles and authors');

    act(() => {
      vi.advanceTimersByTime(3300);
    });
    expect(screen.getByTestId('processing-status')).toHaveTextContent('Setting the page');

    act(() => {
      vi.advanceTimersByTime(3300);
    });
    expect(screen.getByTestId('processing-status')).toHaveTextContent('Opening the PDF');
  });

  it('stays on the first status message when prefers-reduced-motion is true', () => {
    // Mock matchMedia for prefers-reduced-motion: reduce
    const originalMatchMedia = window.matchMedia;
    window.matchMedia = vi.fn().mockImplementation((query) => ({
      matches: query === '(prefers-reduced-motion: reduce)',
      media: query,
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn()
    }));

    render(<ShelfLoader />);

    expect(screen.getByTestId('processing-status')).toHaveTextContent('Opening the PDF');

    // Advance 10 seconds
    act(() => {
      vi.advanceTimersByTime(10000);
    });

    // Should still be on the first message
    expect(screen.getByTestId('processing-status')).toHaveTextContent('Opening the PDF');

    window.matchMedia = originalMatchMedia;
  });
});
