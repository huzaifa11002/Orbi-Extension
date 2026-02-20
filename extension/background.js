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
    // Try to find the active tab in the last focused window
    let [tab] = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
    
    // Fallback: search for active tab in ANY window if lastFocused failed
    if (!tab) {
      const tabs = await chrome.tabs.query({ active: true });
      tab = tabs[0];
    }
    
    if (!tab) throw new Error('No active browser tab detected');

    // Prevent interaction with restricted pages
    if (tab.url.startsWith('chrome://') || tab.url.startsWith('edge://') || tab.url.startsWith('about:')) {
      throw new Error('Cannot interact with browser internal pages');
    }

    let result;
    if (command === 'OPEN_URL') {
      const targetUrl = params.url;
      // Normalize URLs to avoid redundant refreshes
      const currentUrl = tab.url.split('#')[0].split('?')[0].replace(/\/$/, '');
      const normalizedTarget = targetUrl.split('#')[0].split('?')[0].replace(/\/$/, '');

      if (currentUrl !== normalizedTarget) {
        await chrome.tabs.update(tab.id, { url: targetUrl });
        await waitForTabLoad(tab.id);
        result = { status: 'success', detail: `Navigated to ${targetUrl}` };
      } else {
        result = { status: 'success', detail: `Already at ${targetUrl}` };
      }
    } else if (command === 'SCREENSHOT_PAGE') {
      const dataUrl = await chrome.tabs.captureVisibleTab();
      result = { status: 'success', data: dataUrl };
    } else {
      // For all other commands, send to content script
      result = await chrome.tabs.sendMessage(tab.id, { id, command, params });
    }

    await reportResult(session_id, id, result);
    notifySidePanel(command, params, result);
  } catch (error) {
    await reportResult(session_id, id, { status: 'error', detail: error.message });
    notifySidePanel(command, params, { status: 'error', detail: error.message });
  }
}

async function waitForTabLoad(tabId) {
  return new Promise((resolve) => {
    const listener = (id, info) => {
      if (id === tabId && info.status === 'complete') {
        chrome.tabs.onUpdated.removeListener(listener);
        resolve();
      }
    };
    chrome.tabs.onUpdated.addListener(listener);
    // Timeout after 15s
    setTimeout(() => {
      chrome.tabs.onUpdated.removeListener(listener);
      resolve();
    }, 15000);
  });
}


function notifySidePanel(command, params, result) {
  chrome.runtime.sendMessage({
    type: 'AGENT_ACTION',
    action: command,
    params,
    result
  }).catch(() => { }); // Side panel may not be open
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

async function pollForCommands() {
  try {
    const response = await fetch(`${BACKEND_URL}/browser/command?timeout=0.1`);
    if (response.ok) {
      const data = await response.json();
      if (data.status !== 'idle' && data.command) {
        await handleCommand(data);
      }
    }
  } catch (error) {
    // Backend might be offline
  }
  // Schedule next poll immediately
  setTimeout(pollForCommands, 100);
}

chrome.runtime.onInstalled.addListener(() => pollForCommands());
chrome.runtime.onStartup.addListener(() => pollForCommands());

// Start initial poll
pollForCommands();

