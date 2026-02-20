(() => {
  'use strict';

  // ─── State ─────────────────────────────────────────────────────────────────
  const SESSION_KEY = 'orbi_session_id';
  let sessionId = localStorage.getItem(SESSION_KEY);
  if (!sessionId) {
    sessionId = 'session_' + Math.random().toString(36).slice(2, 11);
    localStorage.setItem(SESSION_KEY, sessionId);
  }

  let isThinking = false;
  let currentTodos = [];

  // ─── Elements ──────────────────────────────────────────────────────────────
  const chatArea = document.getElementById('chatArea');
  const messages = document.getElementById('messages');
  const welcomeScreen = document.getElementById('welcomeScreen');
  const messageInput = document.getElementById('messageInput');
  const sendBtn = document.getElementById('sendBtn');
  const statusDot = document.getElementById('statusDot');
  const statusLabel = document.getElementById('statusLabel');
  const showTasks = document.getElementById('showTasks');
  const clearChat = document.getElementById('clearChat');
  const todoDrawer = document.getElementById('todoDrawer');
  const closeDrawer = document.getElementById('closeDrawer');
  const todoList = document.getElementById('todoList');

  // ─── Status Checker ────────────────────────────────────────────────────────
  async function checkStatus() {
    chrome.runtime.sendMessage({ type: 'CHECK_STATUS' }, resp => {
      if (resp?.online) {
        statusDot.className = 'status-dot online';
        statusLabel.textContent = 'Connected';
      } else {
        statusDot.className = 'status-dot offline';
        statusLabel.textContent = 'Offline';
      }
    });
  }

  checkStatus();
  setInterval(checkStatus, 8000);

  // ─── Agent Action Listener ─────────────────────────────────────────────────
  chrome.runtime.onMessage.addListener(msg => {
    if (msg.type === 'AGENT_ACTION') {
      appendActionBadge(msg.action, msg.params);
    }
  });

  // ─── Input Handling ────────────────────────────────────────────────────────
  messageInput.addEventListener('input', () => {
    sendBtn.disabled = messageInput.value.trim().length === 0 || isThinking;
    // Auto-resize textarea
    messageInput.style.height = 'auto';
    messageInput.style.height = Math.min(messageInput.scrollHeight, 120) + 'px';
  });

  messageInput.addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey && !sendBtn.disabled) {
      e.preventDefault();
      sendMessage();
    }
  });

  sendBtn.addEventListener('click', sendMessage);
  showTasks.addEventListener('click', () => todoDrawer.classList.add('open'));
  closeDrawer.addEventListener('click', () => todoDrawer.classList.remove('open'));

  clearChat.addEventListener('click', () => {
    messages.innerHTML = '';
    currentTodos = [];
    renderTodoDrawer([]);
    welcomeScreen.style.display = 'flex';
    sessionId = 'session_' + Math.random().toString(36).slice(2, 11);
    localStorage.setItem(SESSION_KEY, sessionId);
  });

  // ─── Message Sending ────────────────────────────────────────────────────────
  async function sendMessage() {
    const text = messageInput.value.trim();
    if (!text || isThinking) return;

    welcomeScreen.style.display = 'none';
    appendUserBubble(text);
    messageInput.value = '';
    messageInput.style.height = 'auto';
    sendBtn.disabled = true;
    isThinking = true;

    const thinkingEl = appendThinking('Orbi is planning your task...');

    chrome.runtime.sendMessage(
      { type: 'SEND_CHAT', payload: { message: text, session_id: sessionId } },
      response => {
        thinkingEl.remove();
        isThinking = false;
        sendBtn.disabled = messageInput.value.trim().length === 0;

        if (!response || response.status === 'error') {
          appendAgentBubble(response?.detail || 'Something went wrong. Please try again.', 'error');
          return;
        }

        const { todos, actions, result } = response.data;
        // todos are Todo objects from the API — extract .description for display
        currentTodos = (todos || []).map(t => (typeof t === 'object' && t !== null) ? (t.description || String(t)) : t);

        // Show task plan card first
        if (currentTodos.length > 0) {
          appendTodosCard(currentTodos, actions);
          renderTodoDrawer(currentTodos);
        }

        // Show the final result
        if (result) {
          appendAgentBubble(result);
        }

        scrollToBottom();
      }
    );

    scrollToBottom();
  }

  // ─── Render Helpers ─────────────────────────────────────────────────────────
  function appendUserBubble(text) {
    const group = document.createElement('div');
    group.className = 'message-group user';
    group.innerHTML = `
      <span class="message-sender">You</span>
      <div class="bubble user">${escapeHtml(text)}</div>
    `;
    messages.appendChild(group);
    scrollToBottom();
  }

  function appendAgentBubble(text, type = '') {
    const group = document.createElement('div');
    group.className = 'message-group agent';
    group.innerHTML = `
      <div class="message-avatar orbi"></div>
      <div class="bubble agent ${type}">${escapeHtml(text)}</div>
    `;
    messages.appendChild(group);
    scrollToBottom();
  }

  function appendThinking(label) {
    const group = document.createElement('div');
    group.className = 'message-group agent';
    group.innerHTML = `
      <div class="message-avatar orbi"></div>
      <div class="thinking-bubble">
        <div class="thinking-spinner"></div>
        <span class="thinking-text" id="thinkingLabel">${escapeHtml(label)}</span>
      </div>
    `;
    messages.appendChild(group);
    scrollToBottom();
    return group;
  }

  function appendActionBadge(action, params) {
    const badge = document.createElement('div');
    badge.style.cssText = 'display:flex; justify-content:flex-start; padding:4px 0;';
    const label = formatActionLabel(action, params);
    badge.innerHTML = `<div class="action-badge"><span class="dot"></span>${escapeHtml(label)}</div>`;
    messages.appendChild(badge);
    scrollToBottom();
  }

  function appendTodosCard(todos, actions) {
    const card = document.createElement('div');
    card.className = 'message-group agent';

    const statusMap = {};
    // Mark all as completed since we got a final response
    todos.forEach((_, i) => { statusMap[i] = 'completed'; });

    const items = todos.map((desc, i) => {
      desc = (typeof desc === 'object' && desc !== null) ? (desc.description || String(desc)) : desc;
      const status = statusMap[i] || 'completed';
      const icon = { pending: '○', in_progress: '◉', completed: '✓', failed: '✗' }[status] || '○';
      return `
        <div class="todo-item">
          <div class="todo-icon ${status}">${icon}</div>
          <div class="todo-desc">${escapeHtml(desc)}</div>
        </div>
      `;
    }).join('');

    card.innerHTML = `
      <div class="message-avatar orbi"></div>
      <div class="todos-card">
        <div class="todos-card-header">📋 Task Plan (${todos.length} steps)</div>
        ${items}
      </div>
    `;
    messages.appendChild(card);
  }

  function renderTodoDrawer(todos) {
    todoList.innerHTML = todos.map((desc, i) => {
      desc = (typeof desc === 'object' && desc !== null) ? (desc.description || String(desc)) : desc;
      return `
      <li class="todo-item">
        <div class="todo-icon completed">✓</div>
        <div class="todo-desc">${escapeHtml(desc)}</div>
      </li>
    `;
    }).join('') || '<li style="color:var(--text-muted);padding:12px;font-size:13px;">No tasks yet.</li>';
  }

  // ─── Utilities ──────────────────────────────────────────────────────────────
  function scrollToBottom() {
    requestAnimationFrame(() => {
      chatArea.scrollTop = chatArea.scrollHeight;
    });
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/\n/g, '<br/>');
  }

  function formatActionLabel(action, params) {
    const map = {
      open_url: `🌐 Navigating to ${params?.url || '...'}`,
      click_element: `🖱️ Clicking ${params?.selector || 'element'}`,
      type_text: `⌨️ Typing "${params?.text?.slice(0, 30) || '...'}${params?.text?.length > 30 ? '…' : ''}"`,
      scroll_page: `📜 Scrolling ${params?.direction || 'down'}`,
      extract_dom: `📄 Reading page content`,
      screenshot_page: `📸 Taking screenshot`,
    };
    return map[action] || `⚡ ${action}`;
  }

  // ─── Example Chips ──────────────────────────────────────────────────────────
  window.useExample = function (text) {
    messageInput.value = text;
    messageInput.dispatchEvent(new Event('input'));
    messageInput.focus();
  };

})();
