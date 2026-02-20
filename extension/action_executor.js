/**
 * Orbi Action Executor
 * Executes browser actions safely, reliably, and deterministically.
 * Optimised for modern SPAs and complex web applications.
 */

(function () {
    'use strict';

    const RETRY_COUNT = 3;
    const RETRY_DELAY = 300;

    /**
     * Element Resolution
     * Priority: Selector > XPath
     */
    const findElement = (selector, xpath) => {
        try {
            if (selector) {
                const el = document.querySelector(selector);
                if (el) return el;
            }
            if (xpath) {
                const result = document.evaluate(xpath, document, null, XPathResult.FIRST_ORDERED_NODE_TYPE, null);
                return result.singleNodeValue;
            }
        } catch (e) {
            console.error('[Orbi] Element resolution error:', e);
        }
        return null;
    };

    /**
     * Interactability Validation
     */
    const isInteractable = (element) => {
        if (!element) return false;

        const style = window.getComputedStyle(element);
        const rect = element.getBoundingClientRect();

        return (
            style.display !== 'none' &&
            style.visibility !== 'hidden' &&
            parseFloat(style.opacity) > 0 &&
            rect.width > 0 &&
            rect.height > 0 &&
            !element.disabled
        );
    };

    /**
     * Viewport Management
     */
    const scrollIntoViewIfNeeded = (element) => {
        element.scrollIntoView({
            behavior: "instant",
            block: "center",
            inline: "center"
        });
    };

    /**
     * Action Utilities
     */
    const sleep = (ms) => new Promise(resolve => setTimeout(resolve, ms));

    const wrapActionResult = async (actionFn) => {
        for (let i = 0; i < RETRY_COUNT; i++) {
            try {
                const result = await actionFn();
                if (result.success) return result;
                if (i < RETRY_COUNT - 1) await sleep(RETRY_DELAY);
            } catch (e) {
                if (i === RETRY_COUNT - 1) return { success: false, error: e.message || 'execution_failed' };
                await sleep(RETRY_DELAY);
            }
        }
        return { success: false, error: 'execution_failed' };
    };

    /**
     * Action Implementations
     */

    const executeClick = async (selector, xpath) => {
        return wrapActionResult(async () => {
            const el = findElement(selector, xpath);
            if (!el) return { success: false, error: 'element_not_found' };
            if (!isInteractable(el)) return { success: false, error: 'element_not_interactable' };

            scrollIntoViewIfNeeded(el);

            const rect = el.getBoundingClientRect();
            const x = rect.left + rect.width / 2;
            const y = rect.top + rect.height / 2;

            const events = ['mouseover', 'mousedown', 'mouseup', 'click'];
            for (const type of events) {
                el.dispatchEvent(new MouseEvent(type, {
                    view: window,
                    bubbles: true,
                    cancelable: true,
                    clientX: x,
                    clientY: y
                }));
            }
            return { success: true, error: null };
        });
    };

    const executeType = async (selector, xpath, text) => {
        return wrapActionResult(async () => {
            const el = findElement(selector, xpath);
            if (!el) return { success: false, error: 'element_not_found' };
            if (!isInteractable(el)) return { success: false, error: 'element_not_interactable' };

            scrollIntoViewIfNeeded(el);
            el.focus();

            // Clear existing value if possible
            if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
                el.value = '';
            } else if (el.isContentEditable) {
                el.innerText = '';
            }

            for (const char of text) {
                const keyEventInit = { key: char, bubbles: true };
                el.dispatchEvent(new KeyboardEvent('keydown', keyEventInit));
                el.dispatchEvent(new KeyboardEvent('keypress', keyEventInit));

                if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
                    el.value += char;
                } else if (el.isContentEditable) {
                    el.innerText += char;
                }

                el.dispatchEvent(new InputEvent('input', { bubbles: true }));
                el.dispatchEvent(new KeyboardEvent('keyup', keyEventInit));
                // Subtle delay between keystrokes for realism if needed, 
                // but requirement says under 100ms total.
            }

            el.dispatchEvent(new Event('change', { bubbles: true }));
            el.blur();

            return { success: true, error: null };
        });
    };

    const executeScroll = async (selector, xpath) => {
        return wrapActionResult(async () => {
            const el = findElement(selector, xpath);
            if (!el) return { success: false, error: 'element_not_found' };
            scrollIntoViewIfNeeded(el);
            return { success: true, error: null };
        });
    };

    const executeFocus = async (selector, xpath) => {
        return wrapActionResult(async () => {
            const el = findElement(selector, xpath);
            if (!el) return { success: false, error: 'element_not_found' };
            if (!isInteractable(el)) return { success: false, error: 'element_not_interactable' };
            el.focus();
            return { success: true, error: null };
        });
    };

    const executeOpenUrl = (url) => {
        try {
            window.location.href = url;
            return { success: true, error: null };
        } catch (e) {
            return { success: false, error: 'execution_failed' };
        }
    };

    /**
     * Public API
     */
    window.orbiActionExecutor = {
        executeClick,
        executeType,
        executeScroll,
        executeFocus,
        executeOpenUrl
    };

    /**
     * Extension Message Listener
     */
    if (typeof chrome !== 'undefined' && chrome.runtime && chrome.runtime.onMessage) {
        chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
            const { command, selector, xpath, text, url } = request;

            const handleRequest = async () => {
                switch (command) {
                    case 'click':
                        return await executeClick(selector, xpath);
                    case 'type':
                        return await executeType(selector, xpath, text);
                    case 'scroll':
                        return await executeScroll(selector, xpath);
                    case 'focus':
                        return await executeFocus(selector, xpath);
                    case 'open_url':
                        return executeOpenUrl(url);
                    default:
                        return { success: false, error: 'invalid_command' };
                }
            };

            handleRequest().then(sendResponse);
            return true; // Keep channel open for async response
        });
    }

})();
