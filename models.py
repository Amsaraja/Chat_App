from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(32), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    avatar = db.Column(db.String(128))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    from_user = db.Column(db.String(32), nullable=False)
    to_user = db.Column(db.String(32))  # null for group chat
    text = db.Column(db.Text)
    file_url = db.Column(db.String(256))
    image_url = db.Column(db.String(256))
    emoji = db.Column(db.String(16))
    timestamp = db.Column(db.DateTime, server_default=db.func.now())
