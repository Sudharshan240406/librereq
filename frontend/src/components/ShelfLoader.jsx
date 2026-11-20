import React, { useState, useEffect } from 'react';
import './ShelfLoader.css';

const STATUS_STEPS = [
  'Opening the PDF',
  'Finding the book lists',
  'Sorting titles and authors',
  'Setting the page'
];

export default function ShelfLoader() {
  const [stepIndex, setStepIndex] = useState(0);
  const [fade, setFade] = useState(true);

  useEffect(() => {
    // Check for reduced motion preference
    if (typeof window !== 'undefined' && window.matchMedia) {
      const mediaQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
      if (mediaQuery.matches) {
        return; // Keep stepIndex at 0
      }
    }

    const interval = setInterval(() => {
      setFade(false);
      setTimeout(() => {
        setStepIndex((prev) => (prev + 1) % STATUS_STEPS.length);
        setFade(true);
      }, 300);
    }, 3000);

    return () => clearInterval(interval);
  }, []);

  return (
    <div className="shelf-loader-wrapper">
      <svg
        className="shelf-svg"
        viewBox="0 0 380 205"
        role="img"
        aria-label="Books sliding onto a library shelf"
      >
        <title>Books sliding onto a library shelf</title>
        <desc>An animated graphic of five books settling onto a shelf</desc>

        {/* Shelf structure */}
        {/* Brass/gold top trim */}
        <rect x="50" y="148" width="280" height="2" fill="#b5832a" />
        {/* Navy shelf beam */}
        <rect x="50" y="150" width="280" height="8" rx="1" fill="#14213d" />

        {/* Book 1: Java (x=93, y=66, w=34, h=84) */}
        <g className="shelf-book shelf-book-1">
          <rect x="93" y="66" width="34" height="84" rx="2" fill="#14213d" />
          <rect x="93" y="76" width="34" height="5" fill="#d6ad55" />
          <text
            x="110"
            y="112"
            fill="#f6f1e7"
            fontSize="11"
            fontWeight="500"
            fontFamily="'Source Sans 3', system-ui, sans-serif"
            textAnchor="middle"
            dominantBaseline="middle"
            transform="rotate(-90 110 112)"
          >
            Java
          </text>
        </g>

        {/* Book 2: Networks (x=133, y=42, w=34, h=108) */}
        <g className="shelf-book shelf-book-2">
          <rect x="133" y="42" width="34" height="108" rx="2" fill="#b5832a" />
          <rect x="133" y="52" width="34" height="5" fill="#14213d" />
          <text
            x="150"
            y="100"
            fill="#14213d"
            fontSize="11"
            fontWeight="500"
            fontFamily="'Source Sans 3', system-ui, sans-serif"
            textAnchor="middle"
            dominantBaseline="middle"
            transform="rotate(-90 150 100)"
          >
            Networks
          </text>
        </g>

        {/* Book 3: AI & ML (x=173, y=58, w=34, h=92) */}
        <g className="shelf-book shelf-book-3">
          <rect x="173" y="58" width="34" height="92" rx="2" fill="#2f4b7c" />
          <rect x="173" y="68" width="34" height="5" fill="#d6ad55" />
          <text
            x="190"
            y="108"
            fill="#f6f1e7"
            fontSize="11"
            fontWeight="500"
            fontFamily="'Source Sans 3', system-ui, sans-serif"
            textAnchor="middle"
            dominantBaseline="middle"
            transform="rotate(-90 190 108)"
          >
            AI &amp; ML
          </text>
        </g>

        {/* Book 4: Algorithms (x=213, y=30, w=34, h=120) */}
        <g className="shelf-book shelf-book-4">
          <rect x="213" y="30" width="34" height="120" rx="2" fill="#d6ad55" />
          <rect x="213" y="40" width="34" height="5" fill="#14213d" />
          <text
            x="230"
            y="94"
            fill="#14213d"
            fontSize="11"
            fontWeight="500"
            fontFamily="'Source Sans 3', system-ui, sans-serif"
            textAnchor="middle"
            dominantBaseline="middle"
            transform="rotate(-90 230 94)"
          >
            Algorithms
          </text>
        </g>

        {/* Book 5: Databases (x=253, y=50, w=34, h=100) */}
        <g className="shelf-book shelf-book-5">
          <rect x="253" y="50" width="34" height="100" rx="2" fill="#14213d" />
          <rect x="253" y="60" width="34" height="5" fill="#b5832a" />
          <text
            x="270"
            y="104"
            fill="#f6f1e7"
            fontSize="11"
            fontWeight="500"
            fontFamily="'Source Sans 3', system-ui, sans-serif"
            textAnchor="middle"
            dominantBaseline="middle"
            transform="rotate(-90 270 104)"
          >
            Databases
          </text>
        </g>
      </svg>

      <div className="shelf-status-container" aria-live="polite">
        <h2
          className="shelf-status-text"
          data-testid="processing-status"
          tabIndex={-1}
          style={{ opacity: fade ? 1 : 0 }}
        >
          {STATUS_STEPS[stepIndex]}
        </h2>
        <p className="shelf-status-note">This usually takes under a minute.</p>
      </div>
    </div>
  );
}
