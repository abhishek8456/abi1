from extensions import db
from flask_login import UserMixin
from datetime import datetime

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    resume_text = db.Column(db.Text, nullable=True) # Storing parsed text
    
    # Relationships
    results = db.relationship('Result', backref='candidate', lazy=True)

class Question(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(100), nullable=False) # e.g., 'Python', 'HR', 'Behavioral'
    text = db.Column(db.Text, nullable=False)
    ideal_answer_keywords = db.Column(db.Text, nullable=True) # Comma separated keywords for NLP scoring
    
    # Relationship
    results = db.relationship('Result', backref='question', lazy=True)

class Interview(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date_taken = db.Column(db.DateTime, default=datetime.utcnow)
    total_score = db.Column(db.Float, default=0.0)
    
    # Relationships
    results = db.relationship('Result', backref='interview', lazy=True)

class Result(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    interview_id = db.Column(db.Integer, db.ForeignKey('interview.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey('question.id'), nullable=False)
    
    user_answer_text = db.Column(db.Text, nullable=True) # Transcribed text
    score_relevance = db.Column(db.Float, default=0.0) # NLP score
    score_sentiment = db.Column(db.Float, default=0.0) # Sentiment score
    feedback = db.Column(db.Text, nullable=True) # Auto-generated feedback
