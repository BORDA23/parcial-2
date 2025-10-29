from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///blog.db'
app.config['SECRET_KEY'] = 'clave-secreta-cambia-esto'  # Cambia esto por algo más seguro
db = SQLAlchemy(app)

# MODELO
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

with app.app_context():
    db.create_all()

# Rutas

# Ruta de registro de usuario
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password'].strip()

        # Validar campos vacíos
        if not username or not password:
            flash('Por favor ingrese ambos campos.', 'error')
            return redirect(url_for('register'))

        # Verificar si el nombre de usuario ya existe
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash('El nombre de usuario ya está en uso. Por favor elige otro.', 'danger')
            return redirect(url_for('register'))

        # Hashear la contraseña
        hashed_password = generate_password_hash(password)

        # Crear nuevo usuario
        new_user = User(username=username, password_hash=hashed_password)
        db.session.add(new_user)
        db.session.commit()

        flash('Registro exitoso. ¡Ya puedes iniciar sesión!', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')

# Ruta de inicio de sesión
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = user.id
            flash('Inicio de sesión exitoso.', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Usuario o contraseña incorrectos.', 'error')

    return render_template('login.html')

# Ruta para el dashboard
@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'user_id' not in session:
        flash('Debes iniciar sesión primero.', 'error')
        return redirect(url_for('login'))

    user = User.query.get(session['user_id'])
    posts = Post.query.filter_by(user_id=user.id).all()

    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']

        if not title or not content:
            flash('El título y el contenido son obligatorios.', 'error')
            return redirect(url_for('dashboard'))

        new_post = Post(title=title, content=content, user_id=user.id)
        db.session.add(new_post)
        db.session.commit()

        flash('Post creado exitosamente.', 'success')
        return redirect(url_for('dashboard'))

    return render_template('dashboard.html', user=user, posts=posts)

# Ruta para editar un post
@app.route('/edit_post/<int:post_id>', methods=['GET', 'POST'])
def edit_post(post_id):
    if 'user_id' not in session:
        flash('Debes iniciar sesión primero.', 'error')
        return redirect(url_for('login'))

    post = Post.query.get(post_id)
    if not post or post.user_id != session['user_id']:
        flash('No tienes permiso para editar este post.', 'error')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        post.title = request.form['title']
        post.content = request.form['content']
        db.session.commit()

        flash('Post actualizado exitosamente.', 'success')
        return redirect(url_for('dashboard'))

    return render_template('edit_post.html', post=post)

# Ruta para eliminar un post
@app.route('/delete_post/<int:post_id>', methods=['GET'])
def delete_post(post_id):
    if 'user_id' not in session:
        flash('Debes iniciar sesión primero.', 'error')
        return redirect(url_for('login'))

    post = Post.query.get(post_id)
    if not post or post.user_id != session['user_id']:
        flash('No tienes permiso para eliminar este post.', 'error')
        return redirect(url_for('dashboard'))

    db.session.delete(post)
    db.session.commit()

    flash('Post eliminado exitosamente.', 'success')
    return redirect(url_for('dashboard'))

# Ruta para cerrar sesión
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash('Has cerrado sesión correctamente.', 'info')
    return redirect(url_for('login'))

# Ruta para la página principal
@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(debug=True)
