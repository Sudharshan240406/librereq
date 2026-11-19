import React from 'react';
import ShelfLoader from './ShelfLoader';

export default function ProcessingView({ fileName }) {
  return (
    <div className="processing-container">
      <ShelfLoader />
      {fileName && (
        <p className="processing-file-label">
          Analyzing: <strong>{fileName}</strong>
        </p>
      )}
    </div>
  );
}
