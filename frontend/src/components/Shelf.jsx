import React from 'react';

const SPINES = [
  { height: 20, color: '#2f4b7c' },
  { height: 26, color: '#b5832a' },
  { height: 18, color: '#d6ad55' },
  { height: 24, color: '#f6f1e7' },
  { height: 15, color: '#2f4b7c' },
  { height: 27, color: '#b5832a' },
  { height: 21, color: '#2f4b7c' },
  { height: 17, color: '#b5832a' },
  { height: 25, color: '#d6ad55' },
  { height: 19, color: '#f6f1e7' },
  { height: 23, color: '#2f4b7c' },
  { height: 16, color: '#b5832a' },
  { height: 26, color: '#2f4b7c' },
  { height: 20, color: '#b5832a' },
  { height: 22, color: '#d6ad55' },
  { height: 18, color: '#f6f1e7' },
  { height: 24, color: '#2f4b7c' },
  { height: 21, color: '#b5832a' }
];

export default function Shelf({ className = '' }) {
  return (
    <svg
      className={`decorative-shelf-svg ${className}`.trim()}
      viewBox="0 0 360 30"
      preserveAspectRatio="xMidYMax meet"
      aria-hidden="true"
      focusable="false"
    >
      {SPINES.map((spine, idx) => {
        const x = 14 + idx * 18;
        const y = 28 - spine.height;
        return (
          <rect
            key={idx}
            x={x}
            y={y}
            width={14}
            height={spine.height}
            rx={1.5}
            fill={spine.color}
          />
        );
      })}
      <rect x="0" y="27" width="360" height="3" fill="#b5832a" />
    </svg>
  );
}
