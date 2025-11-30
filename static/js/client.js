import { showLoginModal } from './auth.js';
const socket = io();
let me = { name: window.username || '' };
const messages = document.getElementById('messages');
const input = document.getElementById('message-input');
const sendBtn = document.getElementById('send-btn');
const typingEl = document.getElementById('typing');
const chatRoom = document.getElementById('chat-room');
const themeToggle = document.getElementById('theme-toggle');

const userList = document.getElementById('user-list');
const privatePanel = document.querySelector('.private-chat-panel');
const privateTitle = document.getElementById('private-title');
const privateUser = document.getElementById('private-user');
const privateMessages = document.getElementById('private-messages');
const privateInput = document.getElementById('private-message-input');
const privateSendBtn = document.getElementById('private-send-btn');
let activePrivate = null;



function fmtTime(ts){ const d = new Date(ts); return d.toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'}); }


function makeMsgEl(m, isMe, isPrivate=false){
  const div = document.createElement('div');
  div.className = 'msg' + (isMe ? ' me' : '') + (isPrivate ? ' private' : '');
  let html = '';
  if (m.text) html += `<div class="text">${m.text}</div>`;
  if (m.file_url) html += `<div class="file"><a href="${m.file_url}" target="_blank">Download file</a></div>`;
  if (m.image_url) html += `<div class="file"><img src="${m.image_url}" alt="image" /></div>`;
  html += `<div class="meta"><span class="from">${m.from}</span> • <span>${fmtTime(m.ts)}</span></div>`;
  div.innerHTML = html;
  return div;
}

socket.on('connected', data => { me.sid = data.sid; document.getElementById('me').textContent = me.name; });
socket.on('connected', data => {
  me.sid = data.sid;
  document.getElementById('me').textContent = me.name;
  // Join group after connecting so backend can map username to sid
  socket.emit('join_group', { username: me.name });
});

// Listen for group chat history
socket.on('group_history', ({messages: history}) => {
  chatRoom.textContent = 'Group Chat';
  messages.innerHTML = '';
  history.forEach(m => messages.appendChild(makeMsgEl(m, m.from === me.name)));
  messages.scrollTop = messages.scrollHeight;
});


// Update user list from backend
socket.on('user_joined', ({users}) => {
  userList.innerHTML = '';
  users.forEach(u => {
    const li = document.createElement('li');
    li.innerHTML = `<span class="avatar">${u[0].toUpperCase()}</span> <span>${u}</span>`;
    if (u !== me.name) {
      const btn = document.createElement('button');
      btn.className = 'start-private';
      btn.textContent = 'Private Chat';
      btn.onclick = () => startPrivateChat(u);
      li.appendChild(btn);
    }
    userList.appendChild(li);
  });
});

socket.on('new_group_message', m => {
  messages.appendChild(makeMsgEl(m, m.from === me.name));
  messages.scrollTop = messages.scrollHeight;
});

socket.on('new_private_message', m => {
  // Determine the other user in the private chat
  const otherUser = m.from === me.name ? m.to : m.from;
  // If not already chatting with this user, open the chat panel
  if (activePrivate !== otherUser) {
    startPrivateChat(otherUser);
  }
  privateMessages.appendChild(makeMsgEl(m, m.from === me.name, true));
  privateMessages.scrollTop = privateMessages.scrollHeight;
});

socket.on('typing', data => {
  typingEl.classList.toggle('hidden', !data.is_typing);
  if (data.is_typing) typingEl.querySelectorAll('.dot').forEach(d=>d.style.opacity=1);
});

// Remove room switching logic, only one group chat

sendBtn.addEventListener('click', send);
input.addEventListener('keydown', e=>{ if(e.key==='Enter'){ e.preventDefault(); send(); } socket.emit('typing',{is_typing:true}); });
input.addEventListener('input', ()=>{ setTimeout(()=>socket.emit('typing',{is_typing:false}),700); });




function send(){
  const text = input.value.trim();
  let file_url = input.dataset.file || '';
  let image_url = input.dataset.image || '';
  if(!text && !file_url && !image_url) return;
  socket.emit('group_message', {text, file_url, image_url});
  input.value='';
  input.dataset.file = '';
  input.dataset.image = '';
}


function sendPrivate(){
  const text = privateInput.value.trim();
  let file_url = privateInput.dataset.file || '';
  let image_url = privateInput.dataset.image || '';
  if(!activePrivate) return;
  socket.emit('private_message', {text, to: activePrivate, file_url, image_url});
  privateInput.value='';
  privateInput.dataset.file = '';
  privateInput.dataset.image = '';
}
// File/image upload
const fileBtn = document.getElementById('file-btn');
const fileInput = document.getElementById('file-input');
const privateFileBtn = document.getElementById('private-file-btn');
const privateFileInput = document.getElementById('private-file-input');

fileBtn && fileBtn.addEventListener('click', () => fileInput.click());
fileInput && fileInput.addEventListener('change', async () => {
  const file = fileInput.files[0];
  if (!file) return;
  const formData = new FormData();
  formData.append('file', file);
  const res = await fetch('/upload', {method:'POST',body:formData});
  const data = await res.json();
  if (data.url) {
    if (file.type.startsWith('image/')) input.dataset.image = data.url;
    else input.dataset.file = data.url;
  }
});

privateFileBtn && privateFileBtn.addEventListener('click', () => privateFileInput.click());
privateFileInput && privateFileInput.addEventListener('change', async () => {
  const file = privateFileInput.files[0];
  if (!file) return;
  const formData = new FormData();
  formData.append('file', file);
  const res = await fetch('/upload', {method:'POST',body:formData});
  const data = await res.json();
  if (data.url) {
    if (file.type.startsWith('image/')) privateInput.dataset.image = data.url;
    else privateInput.dataset.file = data.url;
  }
});

privateSendBtn.addEventListener('click', sendPrivate);
privateInput.addEventListener('keydown', e=>{ if(e.key==='Enter'){ e.preventDefault(); sendPrivate(); }});

function startPrivateChat(user) {
  activePrivate = user;
  privateTitle.textContent = 'Private Chat';
  privateUser.textContent = user;
  privateMessages.innerHTML = '';
  privatePanel.style.display = 'block';
}

// Redirect to login after logout
if (window.location.pathname === '/logout') {
  window.location.replace('/login');
}

// Show login modal on load

document.getElementById('theme-toggle').addEventListener('click', function() {
  const body = document.body;
  if (body.getAttribute('data-theme') === 'light') {
    body.setAttribute('data-theme', 'dark');
    this.textContent = 'Light Mode';
  } else {
    body.setAttribute('data-theme', 'light');
    this.textContent = 'Dark Mode';
  }
});

