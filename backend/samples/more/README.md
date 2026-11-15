# Additional VTU Syllabus Samples

Drop more VTU syllabus PDFs (.pdf) here for batch verification.

The batch processing script `backend/scripts/batch_check.py` scans this directory, runs each file through the `/api/process` pipeline, and prints a summary verification table with course counts, book counts, warnings, and PDF generation methods. It will gracefully report errors for any corrupted or non-syllabus PDFs without crashing.
