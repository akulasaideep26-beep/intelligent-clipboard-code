from flask import Flask, render_template, redirect, url_for, request, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from flask_migrate import Migrate
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, ClipboardEntry
from datetime import datetime

# ---------------------- CREATE APP ----------------------
app = Flask(__name__)
app.config['SECRET_KEY'] = 'supersecretkey'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
db.init_app(app)

# ---------------------- MIGRATION ----------------------
migrate = Migrate(app, db)

# ---------------------- LOGIN MANAGER ----------------------
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---------------------- CREATE DB ----------------------
with app.app_context():
    db.create_all()

# ---------------------- INDEX ----------------------
@app.route('/')
@login_required
def index():
    query = request.args.get("q", "")
    if query:
        entries = ClipboardEntry.query.filter(
            ClipboardEntry.user_id == current_user.id,
            ClipboardEntry.content.contains(query)
        ).order_by(ClipboardEntry.pinned.desc(), ClipboardEntry.favorite.desc(), ClipboardEntry.timestamp.desc()).all()
    else:
        entries = ClipboardEntry.query.filter_by(user_id=current_user.id) \
            .order_by(ClipboardEntry.pinned.desc(), ClipboardEntry.favorite.desc(), ClipboardEntry.timestamp.desc()).all()
    return render_template('index.html', entries=entries, query=query)

# ---------------------- ADD CLIP ----------------------
@app.route('/add', methods=['POST'])
def add_clip():
    content = request.form.get('content')
    user_id = request.form.get('user_id')
    if content and user_id:
        new_entry = ClipboardEntry(content=content, user_id=user_id)
        db.session.add(new_entry)
        db.session.commit()
        return "Saved", 200
    return "Failed", 400

# ---------------------- DELETE ----------------------
@app.route('/delete/<int:id>')
@login_required
def delete_clip(id):
    entry = ClipboardEntry.query.get_or_404(id)
    if entry.user_id == current_user.id:
        db.session.delete(entry)
        db.session.commit()
    return redirect(url_for('index'))

# ---------------------- PIN / UNPIN ----------------------
@app.route('/pin/<int:id>')
@login_required
def pin_clip(id):
    entry = ClipboardEntry.query.get_or_404(id)
    if entry.user_id == current_user.id:
        entry.pinned = True
        db.session.commit()
    return redirect(url_for('index'))

@app.route('/unpin/<int:id>')
@login_required
def unpin_clip(id):
    entry = ClipboardEntry.query.get_or_404(id)
    if entry.user_id == current_user.id:
        entry.pinned = False
        db.session.commit()
    return redirect(url_for('index'))

# ---------------------- FAVORITE / UNFAVORITE ----------------------
@app.route('/favorite/<int:id>')
@login_required
def favorite_clip(id):
    entry = ClipboardEntry.query.get_or_404(id)
    if entry.user_id == current_user.id:
        entry.favorite = True
        db.session.commit()
    return redirect(url_for('index'))

@app.route('/unfavorite/<int:id>')
@login_required
def unfavorite_clip(id):
    entry = ClipboardEntry.query.get_or_404(id)
    if entry.user_id == current_user.id:
        entry.favorite = False
        db.session.commit()
    return redirect(url_for('index'))

# ---------------------- DASHBOARD ----------------------
@app.route('/dashboard')
@login_required
def dashboard():
    total = ClipboardEntry.query.filter_by(user_id=current_user.id).count()
    pinned = ClipboardEntry.query.filter_by(user_id=current_user.id, pinned=True).count()
    favorites = ClipboardEntry.query.filter_by(user_id=current_user.id, favorite=True).count()
    last_copied = ClipboardEntry.query.filter_by(user_id=current_user.id).order_by(ClipboardEntry.timestamp.desc()).first()
    return render_template('dashboard.html', total=total, pinned=pinned, favorites=favorites, last=last_copied)

# ---------------------- AUTH ----------------------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and check_password_hash(user.password, request.form['password']):
            login_user(user)
            return redirect(url_for('index'))
        flash('Invalid credentials')
    return render_template('login.html')

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        existing = User.query.filter_by(username=username).first()
        if existing:
            flash("User already exists!")
            return redirect(url_for('register'))

        hashed_pw = generate_password_hash(password, method='pbkdf2:sha256')
        new_user = User(username=username, password=hashed_pw)
        db.session.add(new_user)
        db.session.commit()
        flash("User created! Please log in.")
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# ---------------------- API LOGIN FOR WATCHER ----------------------
@app.route('/api/login', methods=['POST'])
def api_login():
    username = request.form.get("username")
    password = request.form.get("password")

    user = User.query.filter_by(username=username).first()
    if user and check_password_hash(user.password, password):
        return jsonify({"success": True, "user_id": user.id})
    return jsonify({"success": False}), 401

if __name__ == '__main__':
    app.run(debug=True)
