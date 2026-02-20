/**
 * Orbi Action Executor
 * Executes browser actions safely, reliably, and deterministically.
 * Optimised for modern SPAs and complex web applications.
 */

(function () {
    'use strict';

    const RETRY_COUNT = 3;
    const RETRY_DELAY = 300;
    const sleep = (ms) => new Promise(resolve => setTimeout(resolve, ms));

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
     * Lenient check to handle Gmail's complex overlays while still avoiding truly hidden elements.
     */
    const isInteractable = (element) => {
        if (!element) return false;

        const style = window.getComputedStyle(element);
        const rect = element.getBoundingClientRect();

        // More lenient for Gmail: if it has dimensions and isn't display:none, it's likely okay.
        return (
            style.display !== 'none' &&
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
            behavior: "smooth",
            block: "center",
            inline: "center"
        });
    };


    /**
     * Visual Feedback
     * Highlights elements before interaction
     */
    const showFeedback = async (element, type = 'click') => {
        const originalTransition = element.style.transition;
        const originalOutline = element.style.outline;
        const originalZIndex = element.style.zIndex;

        const color = type === 'click' ? '#ff4757' : '#2f3542';
        const shadow = type === 'click' ? '0 0 0 6px rgba(255, 71, 87, 0.4)' : '0 0 0 6px rgba(47, 53, 66, 0.4)';

        element.style.transition = 'all 0.2s ease';
        element.style.outline = `3px solid ${color}`;
        element.style.outlineOffset = '2px';
        element.style.boxShadow = shadow;
        element.style.zIndex = '1000000';

        // Add a "ripple" or indicator
        const indicator = document.createElement('div');
        const rect = element.getBoundingClientRect();
        indicator.style.cssText = `
            position: fixed;
            top: ${rect.top + rect.height / 2 - 20}px;
            left: ${rect.left + rect.width / 2 - 20}px;
            width: 40px;
            height: 40px;
            background: ${color};
            border-radius: 50%;
            opacity: 0.6;
            pointer-events: none;
            z-index: 1000001;
            transform: scale(0);
            transition: transform 0.4s ease-out, opacity 0.4s ease-out;
        `;
        document.body.appendChild(indicator);

        requestAnimationFrame(() => {
            indicator.style.transform = 'scale(2)';
            indicator.style.opacity = '0';
        });

        await sleep(400); // Let the user see the highlight

        element.style.outline = originalOutline;
        element.style.boxShadow = 'none';
        element.style.transition = originalTransition;
        element.style.zIndex = originalZIndex;
        
        setTimeout(() => indicator.remove(), 400);
    };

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
            await showFeedback(el, 'click');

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
            // Final native click to ensure standard browser behavior
            if (typeof el.click === 'function') el.click();
            return { success: true, error: null };

        });
    };

    const executeType = async (selector, xpath, text) => {
        return wrapActionResult(async () => {
            const el = findElement(selector, xpath);
            if (!el) return { success: false, error: 'element_not_found' };
            if (!isInteractable(el)) return { success: false, error: 'element_not_interactable' };

            scrollIntoViewIfNeeded(el);
            await showFeedback(el, 'type');
            el.focus();

            // Clear existing value safely
            if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
                el.value = '';
            } else if (el.isContentEditable) {
                el.innerText = '';
            }

            for (const char of text) {
                const keyEventInit = { 
                    key: char, 
                    code: char === ' ' ? 'Space' : '', 
                    bubbles: true, 
                    cancelable: true 
                };
                
                el.dispatchEvent(new KeyboardEvent('keydown', keyEventInit));
                
                // Use insertText command if possible - it's the most compatible way for spaces/pasting
                const handled = document.execCommand('insertText', false, char);
                
                if (!handled) {
                    if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
                        el.value += char;
                    } else if (el.isContentEditable) {
                        el.innerText += char;
                    }
                }

                el.dispatchEvent(new InputEvent('input', { bubbles: true }));
                el.dispatchEvent(new KeyboardEvent('keyup', keyEventInit));
                
                await sleep(15);
            }

            el.dispatchEvent(new Event('change', { bubbles: true }));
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
            await showFeedback(el, 'type');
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

    const executeKeyPress = async (key) => {
        return wrapActionResult(async () => {
            const activeEl = document.activeElement || document.body;
            
            const eventInit = {
                key: key,
                code: key === 'Enter' ? 'Enter' : '',
                bubbles: true,
                cancelable: true,
                view: window
            };

            activeEl.dispatchEvent(new KeyboardEvent('keydown', eventInit));
            activeEl.dispatchEvent(new KeyboardEvent('keypress', eventInit));
            
            // If it's Enter and we are in a form/input, try to trigger native submit if default not prevented
            if (key === 'Enter') {
                if (activeEl.tagName === 'INPUT' || activeEl.tagName === 'TEXTAREA') {
                    const form = activeEl.closest('form');
                    if (form) {
                        form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
                        // Some sites need a manual submit call
                        // form.submit(); 
                    }
                }
            }

            activeEl.dispatchEvent(new KeyboardEvent('keyup', eventInit));
            return { success: true, error: null };
        });
    };

    /**
     * Public API
     */
    window.orbiActionExecutor = {
        executeClick,
        executeType,
        executeScroll,
        executeFocus,
        executeOpenUrl,
        executeKeyPress
    };


})();

