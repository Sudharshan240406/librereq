# Verification Summary (All Unique PDFs)

> Unverified automated extraction reports across all unique PDFs in `backend/samples/`, `backend/samples/more/`, and `samples/` (deduplicated by SHA-256).

| File | Semester | Courses | Text | Ref | Total | Warnings | PDF Method | Time | Status |
|---|---|---:|---:|---:|---:|---:|---|---:|---|
| `backend/samples/34cscommsyll.pdf` | III | 9 | 15 | 27 | 42 | 1 | libreoffice | 15.52s | OK |
| `backend/samples/3csesyll.pdf` | V | 9 | 14 | 25 | 39 | 1 | libreoffice | 10.42s | OK |
| `samples/4th sem syllabus.pdf` | IV | 8 | 11 | 31 | 42 | 7 | libreoffice | 19.98s | OK |
| `samples/6th sem syllabus.pdf` | VI | 13 | 20 | 28 | 48 | 3 | libreoffice | 11.80s | OK |
| `samples/7th sem syllabus.pdf` | VII | 3 | 3 | 5 | 8 | 1 | libreoffice | 7.74s | OK |
| `samples/BCHES102.pdf` | - | 0 | 0 | 0 | 0 | 0 | - | 0.92s | NO_SEMESTER_FOUND |
| `samples/BMATS101.pdf` | - | 0 | 0 | 0 | 0 | 0 | - | 0.90s | NO_SEMESTER_FOUND |
| `samples/BMATS201.pdf` | - | 0 | 0 | 0 | 0 | 0 | - | 0.92s | NO_SEMESTER_FOUND |
| `samples/BPHYS102.pdf` | - | 0 | 0 | 0 | 0 | 0 | - | 0.88s | NO_SEMESTER_FOUND |
| `samples/BPOPS103.pdf` | - | 0 | 0 | 0 | 0 | 0 | - | 0.66s | NO_COURSES_FOUND |

## Warnings Emitted

| File | Warning |
|---|---|
| `backend/samples/34cscommsyll.pdf` | 1BAIL307A, reference book 3: this may not be a book. Syllabus text: 3. Documentation of NumPy, Pandas, Matplotlib and Seaborn Libraries: https://numpy.org, https://pandas.pydata.org, https://matplotlib.org, https://seaborn.py... |
| `backend/samples/3csesyll.pdf` | Course code 'BAI515A' was normalized to 'BCS515A' |
| `samples/4th sem syllabus.pdf` | Semester mismatch for course '1BCS401': header indicates semester 'III' (Sem 3), but course code indicates digit 4 (Sem IV). Using semester 'IV' from course code. |
| `samples/4th sem syllabus.pdf` | Course 1BCS401: No 'Suggested Learning Resources' section found. |
| `samples/4th sem syllabus.pdf` | Semester mismatch for course '1BCS403': header indicates semester 'III' (Sem 3), but course code indicates digit 4 (Sem IV). Using semester 'IV' from course code. |
| `samples/4th sem syllabus.pdf` | Semester mismatch for course '1BCS404': header indicates semester 'III' (Sem 3), but course code indicates digit 4 (Sem IV). Using semester 'IV' from course code. |
| `samples/4th sem syllabus.pdf` | 1BCSL406A, reference book 2: could not tell where the authors end and the title starts. Syllabus text: 2. React Router Team, React Router Documentation and API Reference, Latest Edition, React Router, latest online edition. |
| `samples/4th sem syllabus.pdf` | 1BCSL406A, reference book 5: could not tell where the authors end and the title starts. Syllabus text: 5. Testing Library Community, React Testing Library Documentation, Latest Edition, Testing Library, latest online edition. |
| `samples/4th sem syllabus.pdf` | 1BCSL406A, reference book 6: the title looks cut off. Syllabus text: 6. Official React Documentation, React Team, Available at: https://react.dev/ |
| `samples/6th sem syllabus.pdf` | BCS601, text book 3: this may not be a book. Syllabus text: 3. Google Cloud Teaching Resources – LMS [for practical component] |
| `samples/6th sem syllabus.pdf` | BCS601, text book 4: this may not be a book. Syllabus text: 4. AWS Cloud Developing – AWS Academy Courses [for practical component] |
| `samples/6th sem syllabus.pdf` | BCSL657D: no books found in Suggested Learning Resources. |
| `samples/7th sem syllabus.pdf` | Course BCS703: No 'Suggested Learning Resources' section found. |

Verified by: ______ (name and date)
