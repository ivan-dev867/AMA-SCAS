# AMA Student Counseling Appointment System

## Project Defense Description

The AMA Student Counseling Appointment System (AMA-SCAS) is a web-based counseling appointment management system developed for ACLC College–Bukidnon. It provides students and staff with a convenient way to request counseling appointments while giving administrators a centralized dashboard for reviewing, managing, and monitoring counseling activities.

The system is designed to improve the organization, accessibility, and confidentiality of counseling appointment records. It replaces manual appointment coordination with a structured digital workflow that supports role-based access, appointment status management, email notifications, and statistical reporting.

## Objectives

- Provide students and staff with an accessible online appointment system.
- Allow administrators to review and manage appointment requests efficiently.
- Organize appointment information using a centralized SQLite database.
- Notify students through email when appointments are cancelled or rescheduled.
- Present counseling data through visual statistics and PDF reports.
- Protect account passwords using secure password hashing.

## Main Features

- Role-based login for students, staff, and administrators.
- Student appointment booking and appointment history.
- Admin dashboard with appointment summaries and latest bookings.
- Separate student and staff booking management pages.
- Appointment statuses: Pending, Approved, Declined, Cancelled, and Rescheduled.
- Cancellation and rescheduling notifications through SMTP email.
- Student and staff appointment statistics using Matplotlib pie charts.
- PDF export for statistical reports.
- Responsive blue-and-white user interface with ACLC branding.

## Technology Stack

- Python and Flask
- SQLite
- HTML, CSS, and JavaScript
- Matplotlib
- SMTP email service
- PBKDF2-SHA256 password hashing

## Installation and Usage

Install the dependencies:

```bash
pip install -r requirements.txt
```

Create a local `.env` file based on `.env.example`, then configure the secret key and SMTP credentials.

For local testing, create the sample accounts and appointments:

```bash
python seed_data.py
```

Start the application:

```bash
python app.py
```

Open `http://127.0.0.1:5000` in a browser.

## Demo Accounts

The demo accounts are intended for local testing only:

```text
Admin:   admin@aclcbukidnon.com / Admin@123
Student: student@aclcbukidnon.com / Student@123
Staff:   staff1@aclcbukidnon.com / Staff@123
```

## Project Status

This project is prepared as an academic project defense demonstrating the use of Flask, SQLite, role-based access control, email communication, appointment management, and data visualization in a practical student counseling environment.
