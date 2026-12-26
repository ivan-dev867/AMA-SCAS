# AMA Student Counseling Appointment System

## Project Defense Description

The AMA Student Counseling Appointment System (AMA-SCAS) is a web application for ACLC College–Bukidnon. It gives students and staff a way to request counseling appointments and gives administrators a central place to review requests, manage appointment statuses, and view service statistics.

The project demonstrates how a web based workflow can organize counseling requests, support role based access, and provide timely appointment updates while keeping records in a local SQLite database.

## Objectives

- Make counseling appointment requests accessible to students and staff.
- Give administrators tools to manage appointment requests.
- Keep account and appointment information organized in SQLite.
- Send email notices when an administrator cancels or reschedules a pending appointment.
- Summarize appointment reasons with charts and PDF reports.
- Store account passwords as secure PBKDF2-SHA256 hashes.

## Features

- Separate Admin, Student, and Staff dashboards selected by account role.
- Student registration with BSIT or BSBA course selection.
- Student and Staff appointment forms and appointment history.
- Email verification during account creation; verification codes expire after five minutes.
- A maximum of three non-cancelled bookings per account in any Monday-to-Sunday appointment week.
- Student and Staff cancellation/edit notices sent to the administrator.
- Email updates to students and staff when an administrator changes an appointment status.
- Student profile editing with photo upload, crop, zoom, and reposition controls.
- Student dashboard watermarks that use the matching BSIT or BSBA logo.
- Admin booking views with appointment status updates and cancellation notices.
- Status labels for Pending, Approved, Cancelled, and Rescheduled appointments.
- Admin statistics by student year level, student overall, and staff overall.
- Matplotlib pie charts and PDF statistics export.
- SMTP health check at `/smtp/health`.
- Responsive interface with ACLC branding.

## Technology

- Python and Flask
- SQLite
- HTML, CSS, and JavaScript
- Matplotlib and Pillow
- SMTP email
- PBKDF2-SHA256 password hashing

## Install and Run

Install dependencies:

```bash
pip install -r requirements.txt
```

Create `.env` from `.env.example` and set a private `SECRET_KEY`, `SMTP_EMAIL`, `SMTP_APP_PASSWORD`, and `SMTP_ADMIN_EMAIL`.

For local testing, create demo accounts and one sample appointment for each student course:

```bash
python seed_data.py
```

Start the app:

```bash
python app.py
```

Open `http://127.0.0.1:5000` in a browser.

## Local Demo Accounts

These accounts are created only when `seed_data.py` is run:

```text
Admin:         admin@aclcbukidnon.com / Admin@123
BSIT student:  it.student@aclcbukidnon.com / Student@123
BSBA student:  bsba.student@aclcbukidnon.com / Student@123
Staff:         staff1@aclcbukidnon.com / Staff@123
```

Do not use demo credentials for a live deployment. Keep `.env`, `counseling.db`, and uploaded profile photos out of GitHub.

## Project Status

AMA-SCAS is an academic project prepared for project defense. It demonstrates appointment workflows, role based dashboards, account profiles, SMTP notifications, database storage, and statistical reporting in a student counseling setting.
