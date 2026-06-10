"""
EVENTIFY — Web-Based Event Planner
====================================
A Flask application for managing events, guests, and RSVPs.

Run:
    pip install -r requirements.txt
    python app.py
"""

import os
from datetime import datetime, date

from flask import Flask, render_template, redirect, url_for, flash, request
from flask_login import (LoginManager, login_user, logout_user,
                         login_required, current_user)

from models import db, User, Event, Guest

# ---------------------------------------------------------------------------
# App factory & configuration
# ---------------------------------------------------------------------------

app = Flask(__name__)
app.config['SECRET_KEY']                  = os.environ.get('SECRET_KEY', 'eventify-dev-secret-2024')
app.config['SQLALCHEMY_DATABASE_URI']     = os.environ.get('DATABASE_URL', 'sqlite:///eventify.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view         = 'login'
login_manager.login_message      = 'Please log in to access this page.'
login_manager.login_message_category = 'warning'


@login_manager.user_loader
def load_user(user_id: str):
    return User.query.get(int(user_id))


# ---------------------------------------------------------------------------
# Context processor — make current date available in all templates
# ---------------------------------------------------------------------------

@app.context_processor
def inject_today():
    return {'today': date.today()}


# ---------------------------------------------------------------------------
# Authentication routes
# ---------------------------------------------------------------------------

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm  = request.form.get('confirm_password', '')

        error = None
        if not all([username, email, password, confirm]):
            error = 'All fields are required.'
        elif len(password) < 6:
            error = 'Password must be at least 6 characters.'
        elif password != confirm:
            error = 'Passwords do not match.'
        elif User.query.filter_by(email=email).first():
            error = 'That email address is already registered.'
        elif User.query.filter_by(username=username).first():
            error = 'That username is already taken.'

        if error:
            flash(error, 'danger')
        else:
            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash('Account created! You can now log in.', 'success')
            return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = request.form.get('remember') == 'on'

        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user, remember=remember)
            flash(f'Welcome back, {user.username}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard'))

        flash('Invalid email or password. Please try again.', 'danger')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been signed out successfully.', 'info')
    return redirect(url_for('login'))


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

@app.route('/dashboard')
@login_required
def dashboard():
    all_events = (Event.query
                  .filter_by(organizer_id=current_user.id)
                  .order_by(Event.date.asc())
                  .all())

    today      = date.today()
    upcoming   = [e for e in all_events if e.date >= today and e.status not in ('cancelled', 'completed')]
    past       = [e for e in all_events if e.date < today or e.status in ('cancelled', 'completed')]

    total_guests = sum(e.guest_count    for e in all_events)
    total_confirmed = sum(e.confirmed_count for e in all_events)

    return render_template('dashboard.html',
                           all_events=all_events,
                           upcoming=upcoming,
                           past=past,
                           total_guests=total_guests,
                           total_confirmed=total_confirmed)


# ---------------------------------------------------------------------------
# Event CRUD
# ---------------------------------------------------------------------------

@app.route('/events/create', methods=['GET', 'POST'])
@login_required
def create_event():
    if request.method == 'POST':
        title       = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        date_str    = request.form.get('date', '')
        time_str    = request.form.get('time', '')
        venue       = request.form.get('venue', '').strip()
        capacity    = request.form.get('capacity', '').strip()

        error = None
        if not title:
            error = 'Event title is required.'
        elif not date_str:
            error = 'Event date is required.'
        elif not venue:
            error = 'Venue is required.'

        if error:
            flash(error, 'danger')
        else:
            try:
                event_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                event_time = datetime.strptime(time_str, '%H:%M').time() if time_str else None
                event = Event(
                    title=title,
                    description=description,
                    date=event_date,
                    time=event_time,
                    venue=venue,
                    capacity=int(capacity) if capacity.isdigit() else None,
                    organizer_id=current_user.id,
                    status='upcoming'
                )
                db.session.add(event)
                db.session.commit()
                flash(f'Event "{title}" created successfully!', 'success')
                return redirect(url_for('event_detail', event_id=event.id))
            except ValueError:
                flash('Invalid date or time format.', 'danger')

    return render_template('event_form.html', event=None, action='Create')


@app.route('/events/<int:event_id>')
@login_required
def event_detail(event_id):
    event = Event.query.filter_by(id=event_id,
                                  organizer_id=current_user.id).first_or_404()
    return render_template('event_detail.html', event=event)


@app.route('/events/<int:event_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_event(event_id):
    event = Event.query.filter_by(id=event_id,
                                  organizer_id=current_user.id).first_or_404()

    if request.method == 'POST':
        title       = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        date_str    = request.form.get('date', '')
        time_str    = request.form.get('time', '')
        venue       = request.form.get('venue', '').strip()
        capacity    = request.form.get('capacity', '').strip()
        status      = request.form.get('status', 'upcoming')

        error = None
        if not title:
            error = 'Event title is required.'
        elif not date_str:
            error = 'Event date is required.'
        elif not venue:
            error = 'Venue is required.'

        if error:
            flash(error, 'danger')
        else:
            try:
                event.title       = title
                event.description = description
                event.date        = datetime.strptime(date_str, '%Y-%m-%d').date()
                event.time        = datetime.strptime(time_str, '%H:%M').time() if time_str else None
                event.venue       = venue
                event.capacity    = int(capacity) if capacity.isdigit() else None
                event.status      = status
                db.session.commit()
                flash('Event updated successfully!', 'success')
                return redirect(url_for('event_detail', event_id=event.id))
            except ValueError:
                flash('Invalid date or time format.', 'danger')

    return render_template('event_form.html', event=event, action='Edit')


@app.route('/events/<int:event_id>/delete', methods=['POST'])
@login_required
def delete_event(event_id):
    event = Event.query.filter_by(id=event_id,
                                  organizer_id=current_user.id).first_or_404()
    title = event.title
    db.session.delete(event)
    db.session.commit()
    flash(f'Event "{title}" has been permanently deleted.', 'success')
    return redirect(url_for('dashboard'))


# ---------------------------------------------------------------------------
# Guest management
# ---------------------------------------------------------------------------

@app.route('/events/<int:event_id>/guests', methods=['GET', 'POST'])
@login_required
def manage_guests(event_id):
    event = Event.query.filter_by(id=event_id,
                                  organizer_id=current_user.id).first_or_404()

    if request.method == 'POST':
        name  = request.form.get('name',  '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()

        if not name:
            flash('Guest name is required.', 'danger')
        elif email and Guest.query.filter_by(event_id=event_id, email=email).first():
            flash(f'A guest with the email "{email}" is already on the list.', 'warning')
        else:
            guest = Guest(name=name, email=email, phone=phone,
                          event_id=event_id, rsvp_status='pending')
            db.session.add(guest)
            db.session.commit()
            flash(f'{name} has been added to the guest list.', 'success')
            return redirect(url_for('manage_guests', event_id=event_id))

    guests = (Guest.query
              .filter_by(event_id=event_id)
              .order_by(Guest.name.asc())
              .all())
    return render_template('guests.html', event=event, guests=guests)


@app.route('/events/<int:event_id>/guests/<int:guest_id>/rsvp', methods=['POST'])
@login_required
def update_rsvp(event_id, guest_id):
    Event.query.filter_by(id=event_id, organizer_id=current_user.id).first_or_404()
    guest  = Guest.query.filter_by(id=guest_id, event_id=event_id).first_or_404()
    status = request.form.get('rsvp_status', '')

    if status in ('pending', 'confirmed', 'declined'):
        guest.rsvp_status = status
        db.session.commit()
        flash(f'RSVP for {guest.name} updated to "{status}".', 'success')
    else:
        flash('Invalid RSVP status.', 'danger')

    return redirect(url_for('manage_guests', event_id=event_id))


@app.route('/events/<int:event_id>/guests/<int:guest_id>/remove', methods=['POST'])
@login_required
def remove_guest(event_id, guest_id):
    Event.query.filter_by(id=event_id, organizer_id=current_user.id).first_or_404()
    guest = Guest.query.filter_by(id=guest_id, event_id=event_id).first_or_404()
    name  = guest.name
    db.session.delete(guest)
    db.session.commit()
    flash(f'{name} has been removed from the guest list.', 'success')
    return redirect(url_for('manage_guests', event_id=event_id))


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

@app.route('/events/<int:event_id>/report')
@login_required
def event_report(event_id):
    event     = Event.query.filter_by(id=event_id,
                                      organizer_id=current_user.id).first_or_404()
    confirmed = [g for g in event.guests if g.rsvp_status == 'confirmed']
    declined  = [g for g in event.guests if g.rsvp_status == 'declined']
    pending   = [g for g in event.guests if g.rsvp_status == 'pending']
    generated = datetime.now().strftime('%d %B %Y, %I:%M %p')
    return render_template('report.html', event=event,
                           confirmed=confirmed, declined=declined,
                           pending=pending, generated=generated)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        print('Database tables created.')
    app.run(debug=True, host='0.0.0.0', port=5000)
