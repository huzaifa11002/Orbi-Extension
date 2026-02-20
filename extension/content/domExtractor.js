/**
 * Orbi DOM Compression System
 * extracts only essential interactive elements to minimize token usage.
 */
function orbiCompressDOM() {
    const interactiveSelectors = [
        'button', 'a[href]', 'input', 'textarea', 'select',
        '[role="button"]', '[role="link"]', '[role="textbox"]',
        '[contenteditable="true"]'
    ].join(',');

    const elements = Array.from(document.querySelectorAll(interactiveSelectors))
        .filter(el => {
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 &&
                style.visibility !== 'hidden' &&
                style.display !== 'none' &&
                style.opacity !== '0';
        })
        .slice(0, 100); // CRITICAL REQUIREMENT 11: Max 100 elements

    const compressed = {
        url: window.location.href,
        title: document.title,
        elements: elements.map((el, index) => {
            // Generate unique selector
            let selector = '';
            if (el.id) {
                selector = `#${CSS.escape(el.id)}`;
            } else if (el.getAttribute('aria-label')) {
                selector = `[aria-label="${CSS.escape(el.getAttribute('aria-label'))}"]`;
            } else if (el.name) {
                selector = `[name="${CSS.escape(el.name)}"]`;
            } else if (el.placeholder) {
                selector = `[placeholder="${CSS.escape(el.placeholder)}"]`;
            } else if (el.tagName.toLowerCase() === 'a' && el.getAttribute('href')) {
                const href = el.getAttribute('href');
                selector = `a[href="${CSS.escape(href)}"]`;
            }

            // Verify uniqueness or add tag
            if (selector) {
                if (document.querySelectorAll(selector).length > 1) {
                    selector = el.tagName.toLowerCase() + selector;
                }
            }

            if (!selector || document.querySelectorAll(selector).length > 1) {
                // Simplistic unique selector generation fallback
                const tag = el.tagName.toLowerCase();
                const nth = Array.from(el.parentNode.children).indexOf(el) + 1;
                selector = `${tag}:nth-child(${nth})`;

                // If still not unique, walk up parents
                let parent = el.parentElement;
                let depth = 0;
                while (parent && document.querySelectorAll(selector).length > 1 && depth < 3) {
                    const pTag = parent.tagName.toLowerCase();
                    const pNth = Array.from(parent.parentNode.children).indexOf(parent) + 1;
                    selector = `${pTag}:nth-child(${pNth}) > ${selector}`;
                    parent = parent.parentElement;
                    depth++;
                }
            }

            return {
                id: `node-${index}`,
                text: (el.innerText || el.value || el.placeholder || "").trim().substring(0, 50),
                role: el.tagName.toLowerCase(),
                selector: selector
            };
        })
    };

    return compressed;
}

// Global hook for extension to call
window.orbiExtractDOM = orbiCompressDOM;
