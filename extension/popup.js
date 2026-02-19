const BACKEND_URL = 'http://localhost:8000';

async function checkStatus() {
    const statusEl = document.getElementById('backend-status');
    try {
        const response = await fetch(`${BACKEND_URL}/`);
        if (response.ok) {
            statusEl.textContent = 'Online';
            statusEl.className = 'status online';
        } else {
            statusEl.textContent = 'Offline';
            statusEl.className = 'status offline';
        }
    } catch (error) {
        statusEl.textContent = 'Offline';
        statusEl.className = 'status offline';
    }
}

document.getElementById('refresh-btn').addEventListener('click', checkStatus);

// Initial check
checkStatus();
