# AMA-SCAS

Flask-based Student Counseling and Appointment System using the existing SQLite database.

## Run

```bash
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in a browser. The existing `counseling.db` file is reused automatically. `main.py` and `admin.py` remain compatible launchers, but all application code is now in `app.py`.

For test accounts and sample appointment data, run `python seed_data.py` once:

- Admin: `admin@aclcbukidnon.com` / `Admin@123`
- Student: `student@aclcbukidnon.com` / `Student@123`

The SMTP diagnostic endpoint is `GET /smtp/health`. It performs an SSL handshake and authentication only; it does not send an email.
