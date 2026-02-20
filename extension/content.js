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
        case 'CLICK_ELEMENT':
            return await clickElement(params.selector);

        case 'TYPE_TEXT':
            return await typeText(params.selector, params.text);

        case 'SCROLL':
            return scrollPage(params.direction, params.amount);

        case 'EXTRACT_DOM':
            if (typeof window.orbiExtractDOM === 'function') {
                return { status: 'success', data: window.orbiExtractDOM() };
            }
            return { status: 'error', detail: 'DOM extractor not loaded' };

        default:
            throw new Error(`Unknown command: ${command}`);
    }
}

async function clickElement(selector) {
    const element = document.querySelector(selector);
    if (!element) {
        return { status: 'error', detail: `Element not found: ${selector}` };
    }

    // Ensure element is visible
    element.scrollIntoView({ behavior: 'auto', block: 'center', inline: 'center' });

    element.focus();
    element.click();

    // Also dispatch a manual click event just in case
    const clickEvent = new MouseEvent('click', {
        view: window,
        bubbles: true,
        cancelable: true
    });
    element.dispatchEvent(clickEvent);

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
