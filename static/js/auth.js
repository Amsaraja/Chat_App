// Handles login modal and authentication
export function showLoginModal(onLogin) {
  let modal = document.createElement('div');
  modal.className = 'modal';
  modal.innerHTML = `
    <div class="modal-content">
      <h2>Login</h2>
      <input id="login-name" placeholder="Enter your name" maxlength="32" />
      <select id="login-room">
        <option value="general"># general</option>
        <option value="random"># random</option>
      </select>
      <button id="login-btn">Join Chat</button>
    </div>
  `;
  document.body.appendChild(modal);
  document.getElementById('login-btn').onclick = () => {
    const name = document.getElementById('login-name').value.trim() || 'You';
    const room = document.getElementById('login-room').value;
    modal.remove();
    onLogin({ name, room });
  };
}

