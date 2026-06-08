from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

class User(UserMixin, db.model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), default="student") #student, mentor, admin, org
    bio = db.Column(db.Text, nullable=True)
    skills = db.Column(db.PickleType, default=[]) #stores list of skills
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    #Relationships

    opportunities_posted = db.Relationship("Opportunity", backref="poster", lazy="dynamic")
    projects_created = db.relationship("Project", backref="creator", lazy="dynamic")
    mentorship_requests_sent = db.relationship("Mentorship", foreign_keys="Mentorship.student_id", backref="student", lazy="dynamic")
    mentorship_requests_received = db.relationship("Mentorship", foreign_keys="Mentorship.mentor_id", backref="mentor", lazy="dynamic")
    ressources_uploaded = db.relationship("Resource", backref="uploader", lazy="dynamic")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.username}>"        