# Student Management System

## Project Overview
A full-stack Student Management System web application built with HTML5, CSS3, JavaScript, Python Flask, and SQLite. It enables educational institutions to manage student records, perform partial search queries, monitor enrollment analytics, and track daily student attendance.

## Project Objective
Provide an intuitive, responsive, and beginner-friendly academic administration portal supporting complete CRUD operations, input validation, duplicate prevention, live dashboard charts, and persistent daily attendance tracking.

## Technologies Used
- **Frontend:** HTML5, CSS3, Vanilla JavaScript (ES6+)
- **Backend:** Python 3, Flask
- **Database:** SQLite (`database.db`, auto-initialized on startup)
- **Development Environment:** Visual Studio Code

## Features
- **Dashboard Analytics:** Real-time KPI cards (Total, Active, On Hold, Graduated), Daily Attendance Summary card, Student Enrollment Overview chart, and Department-Wise Distribution chart calculated from SQLite.
- **Add & Edit Student:** Validated student registration and update form with auto-generated Student IDs and duplicate email/ID prevention.
- **Student Records Table:** Filterable records table with status indicators, Edit action, and Delete confirmation modal.
- **Search Student:** Partial-match search across Student ID, Name, Email, Department, and Course.
- **Attendance Tracking Module:** Dedicated daily attendance register (`Present`, `Absent`, `Late`, remarks) with bulk "Mark All Present", date selector, department filter, and historical attendance log.
- **Notifications & Responsive UI:** Non-blocking toast alerts and responsive dark navy sidebar navigation.

## Database Description
SQLite creates `database.db` automatically with three tables:
1. **`students`**: Stores `id`, `student_id` (unique), `full_name`, `email` (unique), `phone`, `gender`, `dob`, `department`, `course`, `year_of_study`, `status`, `address`, `created_at`, and `updated_at`.
2. **`attendance`**: Stores `id`, `student_db_id` (foreign key referencing `students.id` with `ON DELETE CASCADE`), `attendance_date`, `status` (`Present`, `Absent`, `Late`), `remarks`, and `marked_at`, enforcing `UNIQUE(student_db_id, attendance_date)`.
3. **`settings`**: Stores persisted `institution_name` and `academic_year`.

## Installation Instructions
1. Open the `Student-Management-System` folder in Visual Studio Code.
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   # Windows PowerShell:
   .\venv\Scripts\Activate.ps1
   # macOS/Linux:
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## How to Run
```bash
python app.py
```
Open your browser and visit `http://127.0.0.1:5000`.

## Testing Instructions
1. **Empty State & Sample Data:** Start the app on a fresh database, observe the clean empty state, then add students manually or click **Load 5 Sample Students**.
2. **Add & Duplicate Check:** Add a student and verify KPIs increment; try submitting a duplicate email or Student ID to verify rejection.
3. **Edit & Delete:** Click **Edit** to modify a student without creating duplicates; click **Delete** and verify the confirmation popup before removal.
4. **Partial Search:** Search `"Jan"` or `"CSE"` in **Search Student** and confirm partial matching; search `"Unknown"` to verify the `"No students found."` state.
5. **Attendance Module:** Open **Attendance**, mark students `Present`, `Absent`, or `Late`, click **Save Attendance**, and confirm the Dashboard Daily Attendance Summary updates immediately and persists across restarts.

## Future Enhancements
- Role-based faculty and administrator authentication
- CSV/PDF export for monthly attendance reports
- Automated email/SMS absence notifications
