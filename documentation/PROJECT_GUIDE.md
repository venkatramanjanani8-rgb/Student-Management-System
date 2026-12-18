# VS Code & Windows Setup, Testing, and Screenshot Guide

## Running in VS Code on Windows
1. Open VS Code and click **File > Open Folder...**, then select `Student-Management-System`.
2. Open the integrated terminal (`Ctrl + ~`).
3. Create a virtual environment:
   `python -m venv venv`
4. Activate it:
   `venv\Scripts\activate`
5. Install Flask:
   `pip install -r requirements.txt`
6. Run the server:
   `python app.py`
7. Open `http://127.0.0.1:5000` in Chrome or Edge.

## Recommended Screenshots for Project Submission
Capture these views in `screenshots/` using `Win + Shift + S`:
1. `01_dashboard.png` – KPI cards, attendance summary, and enrollment/department charts.
2. `02_add_student.png` – Completed registration form and success notification.
3. `03_view_students.png` – Populated student records table.
4. `04_edit_student.png` – Pre-filled edit form updating a student record.
5. `05_delete_modal.png` – Confirmation popup before deleting a student.
6. `06_search_student.png` – Partial match search results (e.g., `"CSE"` or `"Jan"`).
7. `07_attendance_tracker.png` – Daily attendance register with Present/Absent/Late controls and saved history.
