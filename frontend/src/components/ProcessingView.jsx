import React from 'react';
import ShelfLoader from './ShelfLoader';

export default function ProcessingView({ fileName }) {
  return (
    <div className="work-card processing-card state-enter">
      <h2 className="processing-title" tabIndex={-1}>
        Reading {fileName || 'syllabus.pdf'}
      </h2>
      <ShelfLoader />
    </div>
  );
}
