from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()


class User(UserMixin, db.Model):
    """Represents an event organizer account."""
    __tablename__ = 'users'

    id           = db.Column(db.Integer, primary_key=True)
    username     = db.Column(db.String(80),  unique=True, nullable=False)
    email        = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin     = db.Column(db.Boolean, default=False)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)

    events = db.relationship('Event', backref='organizer', lazy=True,
                             cascade='all, delete-orphan')

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'


class Event(db.Model):
    """Represents a single planned event."""
    __tablename__ = 'events'

    id           = db.Column(db.Integer, primary_key=True)
    title        = db.Column(db.String(200), nullable=False)
    description  = db.Column(db.Text)
    date         = db.Column(db.Date, nullable=False)
    time         = db.Column(db.Time)
    venue        = db.Column(db.String(200), nullable=False)
    capacity     = db.Column(db.Integer)          # None = unlimited
    status       = db.Column(db.String(20), default='upcoming')
    # status values: upcoming | ongoing | completed | cancelled
    organizer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)

    guests = db.relationship('Guest', backref='event', lazy=True,
                             cascade='all, delete-orphan')

    @property
    def guest_count(self) -> int:
        return len(self.guests)

    @property
    def confirmed_count(self) -> int:
        return sum(1 for g in self.guests if g.rsvp_status == 'confirmed')

    @property
    def declined_count(self) -> int:
        return sum(1 for g in self.guests if g.rsvp_status == 'declined')

    @property
    def pending_count(self) -> int:
        return sum(1 for g in self.guests if g.rsvp_status == 'pending')

    @property
    def capacity_percentage(self) -> int:
        if not self.capacity or self.capacity == 0:
            return 0
        return min(100, int((self.confirmed_count / self.capacity) * 100))

    def __repr__(self):
        return f'<Event {self.title}>'


class Guest(db.Model):
    """Represents a guest on an event's list."""
    __tablename__ = 'guests'

    id          = db.Column(db.Integer, primary_key=True)
    name        = db.Column(db.String(100), nullable=False)
    email       = db.Column(db.String(120))
    phone       = db.Column(db.String(20))
    rsvp_status = db.Column(db.String(20), default='pending')
    # rsvp_status values: pending | confirmed | declined
    event_id    = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    added_at    = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Guest {self.name}>'
