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
    const executor = window.orbiActionExecutor;
    const safeParams = params || {};
    const { selector, xpath, text, direction, amount, url } = safeParams;

    switch (command) {
        case 'CLICK_ELEMENT':
            if (executor) {
                const res = await executor.executeClick(selector, xpath);
                return res.success ? { status: 'success', detail: 'Clicked' } : { status: 'error', detail: res.error };
            }
            return await clickElement(selector);

        case 'TYPE_TEXT':
            if (executor) {
                const res = await executor.executeType(selector, xpath, text);
                return res.success ? { status: 'success', detail: 'Typed' } : { status: 'error', detail: res.error };
            }
            return await typeText(selector, text);

        case 'SCROLL':
            return scrollPage(direction, amount);

        case 'SCROLL_TO_ELEMENT':
            if (executor) {
                const res = await executor.executeScroll(selector, xpath);
                return res.success ? { status: 'success', detail: 'Scrolled to element' } : { status: 'error', detail: res.error };
            }
            return { status: 'error', detail: 'Advanced executor not loaded' };

        case 'FOCUS_ELEMENT':
            if (executor) {
                const res = await executor.executeFocus(selector, xpath);
                return res.success ? { status: 'success', detail: 'Focused' } : { status: 'error', detail: res.error };
            }
            return { status: 'error', detail: 'Advanced executor not loaded' };

        case 'EXTRACT_DOM':
            if (typeof window.orbiExtractDOM === 'function') {
                return { status: 'success', data: window.orbiExtractDOM() };
            }
            return { status: 'error', detail: 'DOM extractor not loaded' };

        case 'PRESS_KEY':
            if (executor) {
                const res = await executor.executeKeyPress(safeParams.key);
                return res.success ? { status: 'success', detail: `Pressed ${safeParams.key}` } : { status: 'error', detail: res.error };
            }
            return { status: 'error', detail: 'Advanced executor not loaded' };


        default:
            throw new Error(`Unknown command: ${command}`);
    }
}

async function clickElement(selector) {
    const element = document.querySelector(selector);
    if (!element) {
        return { status: 'error', detail: `Element not found: ${selector}` };
    }
    element.scrollIntoView({ behavior: 'auto', block: 'center', inline: 'center' });
    element.focus();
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
