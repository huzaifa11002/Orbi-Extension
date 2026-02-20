/**
 * Orbi DOM Extractor
 * Optimized for AI agent interaction.
 * Extracts structured, semantic, and actionable representation of the current webpage.
 */

(function() {
    'use strict';

    /**
     * Page Metadata Extraction
     */
    const extractPageMetadata = () => {
        return {
            title: document.title,
            url: window.location.href,
            viewport: {
                width: window.innerWidth,
                height: window.innerHeight,
                scrollX: window.scrollX,
                scrollY: window.scrollY
            }
        };
    };

    /**
     * Visibility Check
     */
    const isVisible = (element) => {
        if (!element) return false;
        
        const style = window.getComputedStyle(element);
        if (style.display === 'none' || 
            style.visibility === 'hidden' || 
            style.opacity === '0') {
            return false;
        }

        const rect = element.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0;
    };

    /**
     * Viewport Check
     */
    const isInViewport = (element) => {
        const rect = element.getBoundingClientRect();
        return (
            rect.bottom > 0 &&
            rect.right > 0 &&
            rect.top < window.innerHeight &&
            rect.left < window.innerWidth
        );
    };

    /**
     * Clickable Detection
     */
    const isClickable = (element) => {
        const tagName = element.tagName.toLowerCase();
        const role = element.getAttribute('role');
        const style = window.getComputedStyle(element);
        
        return (
            tagName === 'button' ||
            tagName === 'a' ||
            element.hasAttribute('onclick') ||
            role === 'button' ||
            role === 'link' ||
            style.cursor === 'pointer' ||
            element.hasAttribute('tabindex')
        );
    };

    /**
     * Input Detection
     */
    const isInput = (element) => {
        const tagName = element.tagName.toLowerCase();
        return (
            tagName === 'input' ||
            tagName === 'textarea' ||
            tagName === 'select' ||
            element.getAttribute('role') === 'textbox' ||
            element.isContentEditable
        );
    };

    /**
     * Selector Generation
     * Priority: ID > Name > Unique Class > Attribute > XPath
     */
    const generateSelector = (element) => {
        if (element.id) {
            return `#${CSS.escape(element.id)}`;
        }

        const tagName = element.tagName.toLowerCase();
        
        if (element.name) {
            return `${tagName}[name="${CSS.escape(element.name)}"]`;
        }

        if (element.className && typeof element.className === 'string') {
            const classes = element.className.trim().split(/\s+/).filter(c => c.length > 0);
            for (const cls of classes) {
                try {
                    const selector = `${tagName}.${CSS.escape(cls)}`;
                    if (document.querySelectorAll(selector).length === 1) {
                        return selector;
                    }
                } catch (e) {
                    continue;
                }
            }
        }

        const dataAttributes = ['data-testid', 'data-id', 'data-qa', 'aria-label'];
        for (const attr of dataAttributes) {
            const val = element.getAttribute(attr);
            if (val) {
                const selector = `${tagName}[${attr}="${CSS.escape(val)}"]`;
                if (document.querySelectorAll(selector).length === 1) {
                    return selector;
                }
            }
        }

        return null;
    };

    /**
     * XPath Generation (Stable and Deterministic)
     */
    const generateXPath = (element) => {
        if (element.id) {
            return `//*[@id="${element.id}"]`;
        }
        
        const parts = [];
        while (element && element.nodeType === Node.ELEMENT_NODE) {
            let index = 0;
            let sibling = element.previousSibling;
            while (sibling) {
                if (sibling.nodeType === Node.ELEMENT_NODE && sibling.tagName === element.tagName) {
                    index++;
                }
                sibling = sibling.previousSibling;
            }
            
            const tagName = element.tagName.toLowerCase();
            const pathPart = index > 0 ? `${tagName}[${index + 1}]` : tagName;
            parts.unshift(pathPart);
            element = element.parentNode;
        }
        return parts.length ? '/' + parts.join('/') : null;
    };

    /**
     * Element Extraction
     */
    const extractElements = () => {
        const selector = 'button, a, input, textarea, select, form, label, [role="button"], [role="link"], [role="textbox"], [onclick], [tabindex], h1, h2, h3, nav';
        const rawElements = document.querySelectorAll(selector);
        const extracted = [];

        const seen = new Set();

        for (const el of rawElements) {
            if (!isVisible(el)) continue;
            if (seen.has(el)) continue;
            seen.add(el);

            const rect = el.getBoundingClientRect();
            
            extracted.push({
                tag: el.tagName.toLowerCase(),
                type: el.type || el.getAttribute('type') || null,
                text: (el.innerText || el.value || '').trim().substring(0, 200),
                placeholder: el.placeholder || el.getAttribute('placeholder') || null,
                aria_label: el.getAttribute('aria-label') || null,
                role: el.getAttribute('role') || null,
                
                selector: generateSelector(el) || generateXPath(el),
                xpath: generateXPath(el),
                
                clickable: isClickable(el),
                input: isInput(el),
                
                visible: true,
                enabled: !el.disabled,
                inViewport: isInViewport(el),
                
                rect: {
                    x: Math.round(rect.left + window.scrollX),
                    y: Math.round(rect.top + window.scrollY),
                    width: Math.round(rect.width),
                    height: Math.round(rect.height)
                }
            });
        }
        
        // Prioritize inputs and buttons, then visible in viewport
        return extracted.sort((a, b) => {
            if (a.input && !b.input) return -1;
            if (!a.input && b.input) return 1;
            if (a.clickable && !b.clickable) return -1;
            if (!a.clickable && b.clickable) return 1;
            if (a.inViewport && !b.inViewport) return -1;
            if (!a.inViewport && b.inViewport) return 1;
            return 0;
        });
    };


    /**
     * Main Extraction Function
     */
    const extractDOM = () => {
        const startTime = performance.now();
        try {
            const result = {
                page: extractPageMetadata(),
                elements: extractElements()
            };
            
            const endTime = performance.now();
            console.debug(`[Orbi] DOM Extraction took ${Math.round(endTime - startTime)}ms`);
            
            return result;
        } catch (error) {
            console.error('[Orbi] DOM Extraction Failed:', error);
            return {
                page: extractPageMetadata(),
                elements: []
            };
        }
    };

    // Export to window
    window.orbiExtractDOM = extractDOM;

})();
