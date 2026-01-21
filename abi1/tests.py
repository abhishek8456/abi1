import unittest
from app import create_app
from extensions import db
from models import User, Question
from ml_logic import analyze_answer

class ProjectTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///test.db'
        self.app.config['WTF_CSRF_ENABLED'] = False 
        self.client = self.app.test_client()
        
        with self.app.app_context():
            db.create_all()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
        # Remove file
        import os
        if os.path.exists('test.db'): # Note: Path is relative to CWD
             try:
                 os.remove('test.db')
             except:
                 pass

    def test_index_route(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)

    def test_user_registration(self):
        response = self.client.post('/register', data={
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'password123'
        }, follow_redirects=True)
        self.assertIn(b'Account created', response.data)
        
        with self.app.app_context():
            user = User.query.filter_by(email='test@example.com').first()
            self.assertIsNotNone(user)

    def test_user_login(self):
        # Register first
        self.client.post('/register', data={
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'password123'
        })
        # Login
        response = self.client.post('/login', data={
            'email': 'test@example.com',
            'password': 'password123'
        }, follow_redirects=True)
        self.assertIn(b'Dashboard', response.data)

    def test_admin_question_add(self):
        from werkzeug.security import generate_password_hash
        # Create admin
        with self.app.app_context():
            admin = User(username='admin', email='admin@example.com', password=generate_password_hash('password'), is_admin=True)
            db.session.add(admin)
            db.session.commit()
            
        login_resp = self.client.post('/login', data={'email': 'admin@example.com', 'password': 'password'}, follow_redirects=True)
        self.assertIn(b'Dashboard', login_resp.data, "Admin login failed")
        
        response = self.client.post('/admin/questions/add', data={
            'category': 'TestCat',
            'text': 'What is Python?',
            'ideal_answer': 'programming language'
        }, follow_redirects=True)
        
        self.assertIn(b'Question added', response.data)
        
        with self.app.app_context():
            q = Question.query.first()
            self.assertEqual(q.text, 'What is Python?')

    def test_ml_logic(self):
        s, r, f = analyze_answer("Python is a programming language", "programming language")
        self.assertGreater(r, 50) # Should be relevant
        
if __name__ == '__main__':
    unittest.main()
