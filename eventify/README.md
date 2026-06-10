# EVENTIFY — Web-Based Event Planner

A Python/Flask web application for managing events, guest lists, and RSVPs.

## Tech Stack

- **Backend:** Python 3, Flask
- **Database:** SQLite via Flask-SQLAlchemy
- **Auth:** Flask-Login + Werkzeug password hashing
- **Frontend:** Bootstrap 5, Bootstrap Icons

## Project Structure

```
eventify/
├── app.py              # Flask app — all routes & logic
├── models.py           # Database models (User, Event, Guest)
├── requirements.txt    # Python dependencies
├── README.md
└── templates/
    ├── base.html       # Shared layout (sidebar, topbar, flash messages)
    ├── login.html      # Sign-in page
    ├── register.html   # Account creation
    ├── dashboard.html  # Main overview with stats
    ├── event_form.html # Create / Edit event form
    ├── event_detail.html # Single event view
    ├── guests.html     # Guest management (add, RSVP, remove)
    └── report.html     # Printable event summary
```

## Setup & Run

```bash
# 1. Create a virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app (database is created automatically)
python app.py
```

Open your browser at **http://127.0.0.1:5000**

## Features

| Feature | Details |
|---|---|
| User Registration & Login | Secure password hashing, remember-me, session management |
| Dashboard | Stats overview, upcoming and past event lists |
| Event Management | Create, edit, delete events with title, date, time, venue, capacity, status |
| Guest Management | Add guests, live search, update RSVP (Confirmed / Pending / Declined) |
| Capacity Tracking | Progress bar showing confirmed vs. total capacity |
| Event Reports | Printable/PDF summary with grouped guest lists and RSVP stats |

## Database Models

- **User** — `id, username, email, password_hash, is_admin, created_at`
- **Event** — `id, title, description, date, time, venue, capacity, status, organizer_id, created_at`
- **Guest** — `id, name, email, phone, rsvp_status, event_id, added_at`
