from flask import Flask, render_template, request, redirect, url_for, session, send_from_directory, jsonify
from flask_socketio import SocketIO, emit
from werkzeug.utils import secure_filename
import os, uuid
from models import db, User, Message

app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-secret'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///chat.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join('static','uploads')
socketio = SocketIO(app, cors_allowed_origins='*', async_mode='threading')
# Global mapping: username -> sid
user_sid_map = {}
db.init_app(app)

with app.app_context():
    db.create_all()

@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            # Emit user list update after login
            socketio.emit('user_joined', {'users': [u.username for u in User.query.all()]})
            return redirect(url_for('index'))
        return render_template('login.html', error='Invalid credentials')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if User.query.filter_by(username=username).first():
            return render_template('register.html', error='Username exists')
        user = User(username=username)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    # Emit user list update after logout
    socketio.emit('user_joined', {'users': [u.username for u in User.query.all()]})
    return redirect(url_for('login'))

@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return jsonify({'error': 'No file'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No filename'}), 400
    filename = secure_filename(str(uuid.uuid4()) + '_' + file.filename)
    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    return jsonify({'url': url_for('uploaded_file', filename=filename)})

@socketio.on('connect')
def on_connect():
    emit('connected', {'sid': request.sid})

@socketio.on('join_group')
def on_join_group(data):
    username = session.get('username', 'You')
    user_sid_map[username] = request.sid  # Map username to sid
    emit('user_joined', {'users': [u.username for u in User.query.all()]}, broadcast=True)
    # Send group chat history
    messages = Message.query.filter_by(to_user=None).order_by(Message.timestamp.asc()).all()
    emit('group_history', {'messages': [
        {'from': m.from_user, 'text': m.text, 'file_url': m.file_url, 'image_url': m.image_url, 'emoji': m.emoji, 'ts': m.timestamp.isoformat()} for m in messages
    ]}, to=request.sid)

@socketio.on('group_message')
def on_group_message(data):
    username = session.get('username', 'You')
    text = data.get('text','').strip()
    file_url = data.get('file_url')
    image_url = data.get('image_url')
    emoji = data.get('emoji')
    if not text and not file_url and not image_url and not emoji:
        return
    msg = Message(from_user=username, text=text, file_url=file_url, image_url=image_url, emoji=emoji)
    db.session.add(msg)
    db.session.commit()
    emit('new_group_message', {
        'from': username, 'text': text, 'file_url': file_url, 'image_url': image_url, 'emoji': emoji, 'ts': msg.timestamp.isoformat()
    }, broadcast=True)

@socketio.on('private_message')
def on_private_message(data):
    from_user = session.get('username', 'You')
    to_user = data.get('to')
    text = data.get('text','').strip()
    file_url = data.get('file_url')
    image_url = data.get('image_url')
    emoji = data.get('emoji')
    if not text and not file_url and not image_url and not emoji:
        return
    msg = Message(from_user=from_user, to_user=to_user, text=text, file_url=file_url, image_url=image_url, emoji=emoji)
    db.session.add(msg)
    db.session.commit()
    # Send to both users only using sid mapping
    for user in [from_user, to_user]:
        sid = user_sid_map.get(user)
        if sid:
            emit('new_private_message', {
                'from': from_user, 'to': to_user, 'text': text, 'file_url': file_url, 'image_url': image_url, 'emoji': emoji, 'ts': msg.timestamp.isoformat()
            }, to=sid)

@socketio.on('typing')
def on_typing(data):
    username = session.get('username', 'You')
    emit('typing', {'from': username, 'is_typing': bool(data.get('is_typing'))}, broadcast=True)

@socketio.on('disconnect')
def on_disconnect():
    # Remove user from sid map
    username = session.get('username')
    if username in user_sid_map:
        user_sid_map.pop(username)
    # Emit updated user list to all clients
    emit('user_joined', {'users': [u.username for u in User.query.all()]}, broadcast=True)

if __name__ == '__main__':
    import eventlet
    import eventlet.wsgi
    socketio.run(app, host='0.0.0.0', port=5006)


