from flask import Flask, render_template, send_from_directory, request
from flask_socketio import SocketIO, join_room, leave_room, emit
import os, time, uuid
from collections import defaultdict, deque

app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-secret'
app.config['UPLOAD_FOLDER'] = os.path.join('static','uploads')
socketio = SocketIO(app, cors_allowed_origins='*', async_mode='eventlet')

room_messages = defaultdict(lambda: deque(maxlen=500))
users = {}
room_users = defaultdict(set)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@socketio.on('connect')
def on_connect():
    emit('connected', {'sid': request.sid})

@socketio.on('join')
def on_join(data):
    name = data.get('name','You')[:32]
    room = data.get('room','general')[:64]
    users[request.sid] = name
    room_users[room].add(request.sid)
    join_room(room)
    emit('room_history', {'room': room, 'messages': list(room_messages[room])}, to=request.sid)
    emit('user_joined', {'name': name, 'room': room, 'users': [users[s] for s in room_users[room]]}, to=room)

@socketio.on('message_room')
def on_message_room(data):
    text = data.get('text','').strip()
    room = data.get('room','general')
    if not text: return
    msg = {'id': str(uuid.uuid4()), 'from': users.get(request.sid,'You'), 'text': text, 'ts': int(time.time()*1000)}
    room_messages[room].append(msg)
    emit('new_message', msg, to=room)

@socketio.on('private_message')
def on_private_message(data):
    to_name = data.get('to')
    from_name = data.get('from')
    text = data.get('text','').strip()
    room = data.get('room','general')
    if not text or not to_name or not from_name: return
    to_sid = None
    for sid, name in users.items():
        if name == to_name:
            to_sid = sid
            break
    msg = {'id': str(uuid.uuid4()), 'from': from_name, 'to': to_name, 'text': text, 'ts': int(time.time()*1000)}
    if to_sid:
        emit('new_message', msg, to=to_sid)
        emit('new_message', msg, to=request.sid)

@socketio.on('typing')
def on_typing(data):
    room = data.get('room','general')
    is_typing = bool(data.get('is_typing'))
    emit('typing', {'from': users.get(request.sid,'You'), 'is_typing': is_typing}, to=room, include_self=False)

@socketio.on('disconnect')
def on_disconnect():
    name = users.pop(request.sid, None)
    for r, sset in room_users.items():
        if request.sid in sset:
            sset.discard(request.sid)
            emit('user_joined', {'name': name, 'room': r, 'users': [users[s] for s in sset]}, to=r)

if __name__ == '__main__':
    import eventlet
    socketio.run(app, host='0.0.0.0', port=5006)
