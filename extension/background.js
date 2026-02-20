const BACKEND_URL = 'http://localhost:8000';
let pollInterval = null;

// Open the side panel when the extension icon is clicked
chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true });

async function pollForCommands() {
  try {
    const response = await fetch(`${BACKEND_URL}/browser/command?timeout=0.5`);
    if (!response.ok) return;
    const data = await response.json();
    if (data.status === 'idle' || !data.command) return;
    await handleCommand(data);
  } catch (error) {
    // Silently fail - backend may not be running yet
  }
}

async function handleCommand(data) {
  const { id, session_id, command, params } = data;
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab) throw new Error('No active tab found');

    let result;
    if (command === 'OPEN_URL') {
      await chrome.tabs.update(tab.id, { url: params.url });
      result = { status: 'success', detail: `Navigating to ${params.url}` };
    } else {
      result = await chrome.tabs.sendMessage(tab.id, { id, command, params });
    }

    await reportResult(session_id, id, result);

    // Notify the side panel about the action
    chrome.runtime.sendMessage({
      type: 'AGENT_ACTION',
      action: command,
      params,
      result
    }).catch(() => { }); // Side panel may not be open
  } catch (error) {
    await reportResult(session_id, id, { status: 'error', detail: error.message });
  }
}

async function reportResult(session_id, command_id, result) {
  try {
    await fetch(`${BACKEND_URL}/browser/result`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id, result: { ...result, command_id } })
    });
  } catch (error) {
    console.error('Error reporting result:', error);
  }
}

// Listen for messages from the side panel (e.g., send chat message)
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === 'SEND_CHAT') {
    handleChatMessage(message.payload).then(sendResponse);
    return true; // async
  }
  if (message.type === 'CHECK_STATUS') {
    checkBackendStatus().then(sendResponse);
    return true;
  }
});

async function handleChatMessage({ message, session_id }) {
  try {
    const response = await fetch(`${BACKEND_URL}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, session_id })
    });
    if (!response.ok) {
      const err = await response.json();
      return { status: 'error', detail: err.detail || 'Server error' };
    }
    return { status: 'success', data: await response.json() };
  } catch (error) {
    return { status: 'error', detail: 'Cannot reach Orbi backend. Is the server running?' };
  }
}

async function checkBackendStatus() {
  try {
    const response = await fetch(`${BACKEND_URL}/`, { signal: AbortSignal.timeout(3000) });
    return { online: response.ok };
  } catch {
    return { online: false };
  }
}

function startPolling() {
  if (pollInterval) clearInterval(pollInterval);
  pollInterval = setInterval(pollForCommands, 2000);
}

chrome.runtime.onInstalled.addListener(() => startPolling());
chrome.runtime.onStartup.addListener(() => startPolling());
startPolling();
