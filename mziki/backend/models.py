from main import db
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy_serializer import SerializerMixin

class User(db.Model, SerializerMixin):
    __tablename__ = 'users'
    __serialize_only__ = ('id', 'email', 'role', 'is_approved')
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(80), nullable=False, default='composer')
    is_approved = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class MusicUpload(db.Model, SerializerMixin):
    __tablename__ = 'music_uploads'
    __serialize_rules__ = ('-composer.password_hash',)
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    composer_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    pdf_file = db.Column(db.String(256))
    audio_file = db.Column(db.String(256))
    is_approved = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    composer = db.relationship('User', backref='music_uploads')

    