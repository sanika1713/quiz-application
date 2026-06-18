
from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import date

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///quiz.db'

db = SQLAlchemy(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'

quiz_questions = db.Table(
'quiz_questions',
db.Column('quiz_id', db.Integer, db.ForeignKey('quiz.id')),
db.Column('question_id', db.Integer, db.ForeignKey('question.id'))
)

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100))
    password = db.Column(db.String(200))
    role = db.Column(db.String(20))

class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))

class Topic(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    subject_id = db.Column(db.Integer)

class Question(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer)
    topic_id = db.Column(db.Integer)
    question_text = db.Column(db.Text)
    option1 = db.Column(db.String(200))
    option2 = db.Column(db.String(200))
    option3 = db.Column(db.String(200))
    option4 = db.Column(db.String(200))
    correct_answer = db.Column(db.String(200))

class Quiz(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100))
    subject = db.Column(db.String(100))
    topic = db.Column(db.String(100))
    duration = db.Column(db.Integer)
    scheduled_date = db.Column(db.String(50))
    questions = db.relationship('Question', secondary=quiz_questions)

class Result(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    quiz_id = db.Column(db.Integer)
    percentage = db.Column(db.Float)
    status = db.Column(db.String(50))

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
def home():
    return redirect('/login')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()

        if user and check_password_hash(user.password, request.form['password']):
            login_user(user)

            if user.role == 'admin':
                return redirect('/admin')

            return redirect('/student')

    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect('/login')

@app.route('/admin')
@login_required
def admin():
    return render_template(
        'admin_dashboard.html',
        subjects=Subject.query.all(),
        quizzes=Quiz.query.all()
    )

@app.route('/add_subject', methods=['POST'])
@login_required
def add_subject():
    db.session.add(Subject(name=request.form['name']))
    db.session.commit()
    return redirect('/admin')

@app.route('/add_topic', methods=['POST'])
@login_required
def add_topic():
    db.session.add(
        Topic(
            name=request.form['name'],
            subject_id=request.form['subject_id']
        )
    )
    db.session.commit()
    return redirect('/admin')

@app.route('/add_question', methods=['GET','POST'])
@login_required
def add_question():

    if request.method == 'POST':
        q = Question(
            subject_id=request.form['subject_id'],
            topic_id=request.form['topic_id'],
            question_text=request.form['question_text'],
            option1=request.form['option1'],
            option2=request.form['option2'],
            option3=request.form['option3'],
            option4=request.form['option4'],
            correct_answer=request.form['correct_answer']
        )

        db.session.add(q)
        db.session.commit()

        return redirect('/admin')

    return render_template(
        'add_question.html',
        subjects=Subject.query.all(),
        topics=Topic.query.all()
    )

@app.route('/create_quiz', methods=['GET','POST'])
@login_required
def create_quiz():

    if request.method == 'POST':

        quiz = Quiz(
            title=request.form['title'],
            subject=request.form['subject'],
            topic=request.form['topic'],
            duration=int(request.form['duration']),
            scheduled_date=request.form['scheduled_date']
        )

        for qid in request.form.getlist('questions'):
            quiz.questions.append(Question.query.get(int(qid)))

        db.session.add(quiz)
        db.session.commit()

        return redirect('/admin')

    return render_template(
        'create_quiz.html',
        questions=Question.query.all()
    )

@app.route('/student')
@login_required
def student():

    quizzes = Quiz.query.filter_by(
        scheduled_date=str(date.today())
    ).all()

    results = Result.query.filter_by(user_id=current_user.id).all()

    avg = 0
    best = 0

    if results:
        avg = round(sum([r.percentage for r in results]) / len(results),2)
        best = max([r.percentage for r in results])

    return render_template(
        'student_dashboard.html',
        quizzes=quizzes,
        attempted=len(results),
        avg=avg,
        best=best
    )

@app.route('/quiz/<int:id>', methods=['GET','POST'])
@login_required
def quiz(id):

    quiz = Quiz.query.get(id)

    if request.method == 'POST':

        score = 0

        for q in quiz.questions:
            if request.form.get(str(q.id)) == q.correct_answer:
                score += 1

        percentage = (score / len(quiz.questions)) * 100

        db.session.add(
            Result(
                user_id=current_user.id,
                quiz_id=quiz.id,
                percentage=percentage,
                status='Completed'
            )
        )

        db.session.commit()

        return redirect('/results')

    return render_template('quiz.html', quiz=quiz)

@app.route('/results')
@login_required
def results():

    results = Result.query.filter_by(user_id=current_user.id).all()

    avg = 0
    best = 0

    if results:
        avg = round(sum([r.percentage for r in results]) / len(results),2)
        best = max([r.percentage for r in results])

    return render_template(
        'results.html',
        results=results,
        total_attempted=len(results),
        avg=avg,
        best=best,
        Quiz=Quiz
    )

with app.app_context():
    db.create_all()

    if not User.query.filter_by(username='admin').first():

        db.session.add(
            User(
                username='admin',
                password=generate_password_hash('admin123'),
                role='admin'
            )
        )

        db.session.add(
            User(
                username='student',
                password=generate_password_hash('student123'),
                role='student'
            )
        )

        db.session.commit()

app.run(debug=True)
