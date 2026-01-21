from flask import Flask, render_template, redirect, url_for, request, flash
from extensions import db, login_manager
from extensions import db, login_manager
from models import User, Question, Interview, Result
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, logout_user, login_required, current_user
import os

def create_app():
    app = Flask(__name__)
    
    # Configuration
    app.config['SECRET_KEY'] = 'your_secret_key_here' # TODO: Move to .env
    
    # Database Configuration
    # Use MySQL if credentials provided, else fallback to SQLite for easy setup
    # Format: mysql+mysqlconnector://username:password@localhost/db_name
    db_user = 'root'
    db_pass = '' # User needs to set this
    db_name = 'ai_interviewer'
    # app.config['SQLALCHEMY_DATABASE_URI'] = f'mysql+mysqlconnector://{db_user}:{db_pass}@localhost/{db_name}'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///db.sqlite3'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # Initialize Extensions
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'login'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Routes
    @app.route('/')
    def index():
        return render_template('index.html')

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            email = request.form.get('email')
            password = request.form.get('password')
            user = User.query.filter_by(email=email).first()
            
            if user and check_password_hash(user.password, password):
                login_user(user)
                return redirect(url_for('dashboard'))
            else:
                flash('Login failed. Check email and password.', 'danger')
                
        return render_template('login.html')

    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if request.method == 'POST':
            username = request.form.get('username')
            email = request.form.get('email')
            password = request.form.get('password')
            
            user_exists = User.query.filter_by(email=email).first()
            if user_exists:
                flash('Email already registered.', 'warning')
                return redirect(url_for('register'))
            
            hashed_password = generate_password_hash(password)
            new_user = User(username=username, email=email, password=hashed_password)
            
            db.session.add(new_user)
            db.session.commit()
            
            flash('Account created! Please login.', 'success')
            return redirect(url_for('login'))
            
        return render_template('register.html')
        
    @app.route('/dashboard')
    @login_required
    def dashboard():
        return render_template('dashboard_user.html') if not current_user.is_admin else render_template('dashboard_admin.html')

    @app.route('/upload_resume', methods=['POST'])
    @login_required
    def upload_resume():
        if 'resume' not in request.files:
            flash('No file part', 'danger')
            return redirect(url_for('dashboard'))
            
        file = request.files['resume']
        if file.filename == '':
            flash('No selected file', 'danger')
            return redirect(url_for('dashboard'))
            
        if file:
            # Simple text extraction (Assuming text file for now, or install pypdf2)
            # For robustness without extra libs, let's just support .txt or try utf-8 decode
            try:
                text = file.read().decode('utf-8')
                current_user.resume_text = text
                db.session.commit()
                flash('Resume uploaded and parsed successfully!', 'success')
            except Exception as e:
                flash('Error parsing file. Please upload a valid text file.', 'danger')
                
        return redirect(url_for('dashboard'))

    @app.route('/logout')
    @login_required
    def logout():
        logout_user()
        return redirect(url_for('index'))

    # Admin Routes
    @app.route('/admin/questions')
    @login_required
    def manage_questions():
        if not current_user.is_admin:
            flash('Access denied.', 'danger')
            return redirect(url_for('dashboard'))
        questions = db.session.query(Question).all() # Use session.query for older SQLAlchemy versions or models directly
        # questions = Question.query.all() # Alternative
        return render_template('manage_questions.html', questions=questions)

    @app.route('/admin/questions/add', methods=['POST'])
    @login_required
    def add_question():
        if not current_user.is_admin:
            abort(403)
        
        category = request.form.get('category')
        text = request.form.get('text')
        ideal_answer = request.form.get('ideal_answer')
        
        new_q = Question(category=category, text=text, ideal_answer_keywords=ideal_answer)
        db.session.add(new_q)
        db.session.commit()
        
        flash('Question added successfully!', 'success')
        return redirect(url_for('manage_questions'))

    @app.route('/admin/questions/delete/<int:id>')
    @login_required
    def delete_question(id):
        if not current_user.is_admin:
            flash('Access denied.', 'danger')
            return redirect(url_for('dashboard'))
            
        q = Question.query.get(id)
        if q:
            db.session.delete(q)
            db.session.commit()
            flash('Question deleted.', 'success')
        
        return redirect(url_for('manage_questions'))

    # Interview Routes
    @app.route('/interview/start')
    @login_required
    def start_interview():
        # Create new interview
        new_interview = Interview(user_id=current_user.id)
        db.session.add(new_interview)
        db.session.commit()
        
        # Store interview ID in session to track progress
        # Using a simple session variable (could be more robust)
        from flask import session
        session['interview_id'] = new_interview.id
        session['answered_questions'] = []
        
        return render_template('interview.html')

    @app.route('/interview/get_question')
    @login_required
    def get_question():
        from flask import session, jsonify
        interview_id = session.get('interview_id')
        if not interview_id:
            return jsonify({'error': 'No active interview'}), 400
            
        answered_ids = session.get('answered_questions', [])
        
        # Get next question not in answered_ids
        # Simple logic: just get one random or sequential
        question = Question.query.filter(Question.id.notin_(answered_ids)).first()
        
        if not question:
            return jsonify({'status': 'completed'})
            
        return jsonify({
            'id': question.id,
            'text': question.text,
            'category': question.category,
            'status': 'ongoing'
        })

    @app.route('/interview/submit_answer', methods=['POST'])
    @login_required
    def submit_answer():
        from flask import session, jsonify
        from ml_logic import analyze_answer
        
        data = request.get_json()
        question_id = data.get('question_id')
        answer_text = data.get('answer')
        interview_id = session.get('interview_id')
        
        if not interview_id or not question_id:
            return jsonify({'error': 'Invalid data'}), 400
            
        # Get question to compare answer
        question = Question.query.get(question_id)
        
        # Run AI Analysis
        sentiment, relevance, feedback = analyze_answer(answer_text, question.ideal_answer_keywords)
        
        # Save Result
        result = Result(
            interview_id=interview_id,
            user_id=current_user.id,
            question_id=question_id,
            user_answer_text=answer_text,
            score_relevance=relevance,
            score_sentiment=sentiment,
            feedback=feedback
        )
        db.session.add(result)
        
        # Update Session
        answered = session.get('answered_questions', [])
        answered.append(question_id)
        session['answered_questions'] = answered
        
        # Update Interview Total Score (Running average or sum)
        interview = Interview.query.get(interview_id)
        # Simple scoring logic: Average of relevance
        current_results = Result.query.filter_by(interview_id=interview_id).all()
        # Note: current_results includes the one we just added? No, not committed yet.
        # Let's commit first
        db.session.commit()
        
        # Recalculate average
        all_results = Result.query.filter_by(interview_id=interview_id).all()
        total_score = sum([r.score_relevance for r in all_results]) / len(all_results)
        interview.total_score = total_score
        db.session.commit()
        
        return jsonify({'status': 'success'})

    @app.route('/interview/results')
    @login_required
    def interview_results():
        from flask import session
        interview_id = session.get('interview_id')
        if not interview_id:
            return redirect(url_for('dashboard'))
            
        interview = Interview.query.get(interview_id)
        results = Result.query.filter_by(interview_id=interview_id).all()
        
        return render_template('result.html', interview=interview, results=results)

    # Create Database Tables
    with app.app_context():
        db.create_all()

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
