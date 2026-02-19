/**
 * Orbi Content Script
 * Handles real DOM interactions on web pages.
 */

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    console.log('Orbi Content Script received message:', message);
    const { command, params } = message;

    handleContentCommand(command, params)
        .then(result => sendResponse(result))
        .catch(error => sendResponse({ status: 'error', detail: error.message }));

    return true; // Keep message channel open for async response
});

async function handleContentCommand(command, params) {
    switch (command) {
        case 'open_url':
            window.location.href = params.url;
            return { status: 'success', detail: `Navigating to ${params.url}` };

        case 'click_element':
            return await clickElement(params.selector);

        case 'type_text':
            return await typeText(params.selector, params.text);

        case 'scroll_page':
            return scrollPage(params.direction, params.amount);

        case 'extract_dom':
            return { status: 'success', detail: document.body.innerText };

        case 'wait_for_element':
            return await waitForElement(params.selector);

        default:
            throw new Error(`Unknown command: ${command}`);
    }
}

async function clickElement(selector) {
    const element = document.querySelector(selector);
    if (!element) {
        return { status: 'error', detail: `Element not found: ${selector}` };
    }
    element.click();
    return { status: 'success', detail: `Clicked element: ${selector}` };
}

async function typeText(selector, text) {
    const element = document.querySelector(selector);
    if (!element) {
        return { status: 'error', detail: `Element not found: ${selector}` };
    }
    element.focus();
    element.value = text;
    element.dispatchEvent(new Event('input', { bubbles: true }));
    element.dispatchEvent(new Event('change', { bubbles: true }));
    return { status: 'success', detail: `Typed text into: ${selector}` };
}

function scrollPage(direction, amount) {
    const scrollAmount = direction === 'down' ? amount : -amount;
    window.scrollBy(0, scrollAmount);
    return { status: 'success', detail: `Scrolled ${direction} by ${amount}` };
}

async function waitForElement(selector, timeout = 5000) {
    const startTime = Date.now();
    while (Date.now() - startTime < timeout) {
        if (document.querySelector(selector)) {
            return { status: 'success', detail: `Element found: ${selector}` };
        }
        await new Promise(resolve => setTimeout(resolve, 500));
    }
    return { status: 'error', detail: `Timed out waiting for: ${selector}` };
}
