// this is footer.js file
(function () {
    'use strict';

    var BAR_ID = 'gbpsm3-bar';
    var MENU_ID = 'gbpsm3-menu';
    var STYLE_ID = 'gbpsm3-styles';

    function gbpsm3ReducedMotion() {
        try {
            return !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
        } catch (err) {
            return false;
        }
    }

    function gbpsm3EnsureLink(selector, href, tagAttr) {
        if (document.querySelector(selector)) return;
        var link = document.createElement('link');
        link.rel = 'stylesheet';
        link.href = href;
        if (tagAttr) link.setAttribute('data-gbpsm3-asset', tagAttr);
        (document.head || document.documentElement).appendChild(link);
    }

    function gbpsm3SpawnRipple(host, event) {
        if (!host || gbpsm3ReducedMotion()) return;
        if (event && typeof event.button === 'number' && event.button !== 0) return;

        var rect = host.getBoundingClientRect();
        if (!rect.width || !rect.height) return;

        var size = Math.max(rect.width, rect.height) * 2.1;
        var x = event && typeof event.clientX === 'number' && event.clientX > 0
            ? event.clientX - rect.left
            : rect.width / 2;
        var y = event && typeof event.clientY === 'number' && event.clientY > 0
            ? event.clientY - rect.top
            : rect.height / 2;

        var ripple = document.createElement('span');
        ripple.className = 'gbpsm3-ripple';
        ripple.style.width = size + 'px';
        ripple.style.height = size + 'px';
        ripple.style.left = (x - size / 2) + 'px';
        ripple.style.top = (y - size / 2) + 'px';
        host.appendChild(ripple);

        window.setTimeout(function () {
            if (ripple.parentNode) ripple.parentNode.removeChild(ripple);
        }, 560);
    }

    function gbpsm3BuildCss() {
        return [
            /* --- Scoped M3 Expressive tokens (bridges host --md-* when present) --- */
            '#' + BAR_ID + ', #' + MENU_ID + ' {',
            '    --gbpsm3-bar-h: 44px;',
            '    --gbpsm3-font-body: var(--md-font-body, "Plus Jakarta Sans", system-ui, -apple-system, sans-serif);',
            '    --gbpsm3-font-mono: var(--md-font-mono, "JetBrains Mono", ui-monospace, Menlo, Consolas, monospace);',
            '    --gbpsm3-spring-spatial: var(--md-spring-spatial, cubic-bezier(0.34, 1.48, 0.48, 1));',
            '    --gbpsm3-spring-fast: var(--md-spring-fast, cubic-bezier(0.24, 1.36, 0.42, 1));',
            '    --gbpsm3-ease-fx: var(--md-spring-effects, cubic-bezier(0.2, 0, 0, 1));',
            '    --gbpsm3-primary: var(--md-primary, #1B5EBD);',
            '    --gbpsm3-on-primary: var(--md-on-primary, #FFFFFF);',
            '    --gbpsm3-primary-container: var(--md-primary-container, #D6E4FF);',
            '    --gbpsm3-on-primary-container: var(--md-on-primary-container, #001B46);',
            '    --gbpsm3-secondary-container: var(--md-secondary-container, #D8E4F8);',
            '    --gbpsm3-on-secondary-container: var(--md-on-secondary-container, #11223B);',
            '    --gbpsm3-surface: var(--md-surface-container-low, #F0F4FC);',
            '    --gbpsm3-surface-high: var(--md-surface-container-high, #E2E8F4);',
            '    --gbpsm3-surface-highest: var(--md-surface-container-highest, #DAE1EF);',
            '    --gbpsm3-on-surface: var(--md-on-surface, #121826);',
            '    --gbpsm3-on-surface-var: var(--md-on-surface-variant, #445066);',
            '    --gbpsm3-outline-var: var(--md-outline-variant, #C2CCDD);',
            '    --gbpsm3-bar-shadow: 0 -6px 24px -14px rgba(18, 24, 38, 0.22);',
            '    --gbpsm3-menu-shadow: 0 22px 48px -18px rgba(18, 24, 38, 0.30), 0 6px 16px -6px rgba(18, 24, 38, 0.12);',
            '    box-sizing: border-box;',
            '    font-family: var(--gbpsm3-font-body);',
            '    -webkit-font-smoothing: antialiased;',
            '}',
            '@media (prefers-color-scheme: dark) {',
            '    :root:not([data-theme="light"]) #' + BAR_ID + ',',
            '    :root:not([data-theme="light"]) #' + MENU_ID + ' {',
            '        --gbpsm3-primary: var(--md-primary, #9EC5FF);',
            '        --gbpsm3-on-primary: var(--md-on-primary, #002E69);',
            '        --gbpsm3-primary-container: var(--md-primary-container, #12448F);',
            '        --gbpsm3-on-primary-container: var(--md-on-primary-container, #D6E4FF);',
            '        --gbpsm3-secondary-container: var(--md-secondary-container, #2A3C58);',
            '        --gbpsm3-on-secondary-container: var(--md-on-secondary-container, #D4E3FA);',
            '        --gbpsm3-surface: var(--md-surface-container-low, #131B2A);',
            '        --gbpsm3-surface-high: var(--md-surface-container-high, #1E293D);',
            '        --gbpsm3-surface-highest: var(--md-surface-container-highest, #26334B);',
            '        --gbpsm3-on-surface: var(--md-on-surface, #E6ECF7);',
            '        --gbpsm3-on-surface-var: var(--md-on-surface-variant, #A8B6CE);',
            '        --gbpsm3-outline-var: var(--md-outline-variant, #34445F);',
            '        --gbpsm3-bar-shadow: 0 -8px 28px -12px rgba(0, 0, 0, 0.65);',
            '        --gbpsm3-menu-shadow: 0 24px 56px -14px rgba(0, 0, 0, 0.72), 0 8px 18px -6px rgba(0, 0, 0, 0.45);',
            '    }',
            '}',
            ':root[data-theme="dark"] #' + BAR_ID + ',',
            ':root[data-theme="dark"] #' + MENU_ID + ' {',
            '    --gbpsm3-primary: var(--md-primary, #9EC5FF);',
            '    --gbpsm3-on-primary: var(--md-on-primary, #002E69);',
            '    --gbpsm3-primary-container: var(--md-primary-container, #12448F);',
            '    --gbpsm3-on-primary-container: var(--md-on-primary-container, #D6E4FF);',
            '    --gbpsm3-secondary-container: var(--md-secondary-container, #2A3C58);',
            '    --gbpsm3-on-secondary-container: var(--md-on-secondary-container, #D4E3FA);',
            '    --gbpsm3-surface: var(--md-surface-container-low, #131B2A);',
            '    --gbpsm3-surface-high: var(--md-surface-container-high, #1E293D);',
            '    --gbpsm3-surface-highest: var(--md-surface-container-highest, #26334B);',
            '    --gbpsm3-on-surface: var(--md-on-surface, #E6ECF7);',
            '    --gbpsm3-on-surface-var: var(--md-on-surface-variant, #A8B6CE);',
            '    --gbpsm3-outline-var: var(--md-outline-variant, #34445F);',
            '    --gbpsm3-bar-shadow: 0 -8px 28px -12px rgba(0, 0, 0, 0.65);',
            '    --gbpsm3-menu-shadow: 0 24px 56px -14px rgba(0, 0, 0, 0.72), 0 8px 18px -6px rgba(0, 0, 0, 0.45);',
            '}',
            '#' + BAR_ID + ' *, #' + BAR_ID + ' *::before, #' + BAR_ID + ' *::after,',
            '#' + MENU_ID + ' *, #' + MENU_ID + ' *::before, #' + MENU_ID + ' *::after {',
            '    box-sizing: border-box;',
            '}',

            /* --- Bottom Navigation Bar --- */
            '#' + BAR_ID + ' {',
            '    position: fixed;',
            '    bottom: 0;',
            '    left: 0;',
            '    right: 0;',
            '    z-index: 99999;',
            '    height: calc(var(--gbpsm3-bar-h) + env(safe-area-inset-bottom, 0px));',
            '    padding: 0 12px env(safe-area-inset-bottom, 0px);',
            '    display: flex;',
            '    align-items: center;',
            '    gap: 10px;',
            '    margin: 0;',
            '    background: var(--gbpsm3-surface);',
            '    background: color-mix(in srgb, var(--gbpsm3-surface) 92%, transparent);',
            '    -webkit-backdrop-filter: blur(18px) saturate(1.25);',
            '    backdrop-filter: blur(18px) saturate(1.25);',
            '    border: 0;',
            '    border-top: 1px solid color-mix(in srgb, var(--gbpsm3-outline-var) 72%, transparent);',
            '    box-shadow: var(--gbpsm3-bar-shadow);',
            '    color: var(--gbpsm3-on-surface);',
            '    transform: translateY(105%);',
            '    transition: transform 440ms var(--gbpsm3-spring-spatial), background-color 280ms var(--gbpsm3-ease-fx), border-color 280ms var(--gbpsm3-ease-fx);',
            '}',
            '#' + BAR_ID + '.gbpsm3-show {',
            '    transform: translateY(0);',
            '}',

            /* --- Morphing Squircle Toggle Button --- */
            '#gbpsm3-toggle {',
            '    position: relative;',
            '    overflow: hidden;',
            '    flex: 0 0 32px;',
            '    width: 32px;',
            '    height: 32px;',
            '    margin: 0;',
            '    padding: 0;',
            '    border: 0;',
            '    border-radius: 11px;',
            '    background: var(--gbpsm3-primary);',
            '    color: var(--gbpsm3-on-primary);',
            '    display: inline-flex;',
            '    align-items: center;',
            '    justify-content: center;',
            '    cursor: pointer;',
            '    line-height: 1;',
            '    box-shadow: 0 6px 14px -8px color-mix(in srgb, var(--gbpsm3-primary) 70%, transparent);',
            '    -webkit-tap-highlight-color: transparent;',
            '    transition: border-radius 280ms var(--gbpsm3-spring-spatial), transform 220ms var(--gbpsm3-spring-fast), background-color 200ms var(--gbpsm3-ease-fx), color 200ms var(--gbpsm3-ease-fx), box-shadow 220ms var(--gbpsm3-ease-fx);',
            '}',
            '@media (hover: hover) {',
            '    #gbpsm3-toggle:hover {',
            '        border-radius: 50%;',
            '        transform: scale(1.06);',
            '    }',
            '}',
            '#gbpsm3-toggle:active {',
            '    transform: scale(0.90);',
            '    border-radius: 14px;',
            '}',
            '#gbpsm3-toggle[aria-expanded="true"] {',
            '    border-radius: 50%;',
            '    background: var(--gbpsm3-on-surface);',
            '    color: var(--gbpsm3-surface);',
            '    box-shadow: 0 8px 18px -8px rgba(18, 24, 38, 0.36);',
            '}',
            '#gbpsm3-toggle:focus-visible {',
            '    outline: 2.5px solid var(--gbpsm3-primary);',
            '    outline-offset: 2px;',
            '}',

            /* Pure CSS 3-line -> X morph icon (instant render, zero FOIT) */
            '.gbpsm3-burger {',
            '    position: relative;',
            '    z-index: 1;',
            '    width: 15px;',
            '    height: 11px;',
            '    display: block;',
            '    pointer-events: none;',
            '}',
            '.gbpsm3-burger-line {',
            '    position: absolute;',
            '    left: 0;',
            '    right: 0;',
            '    height: 1.8px;',
            '    border-radius: 999px;',
            '    background: currentColor;',
            '    transform-origin: center;',
            '    transition: transform 280ms var(--gbpsm3-spring-spatial), opacity 160ms ease, width 220ms var(--gbpsm3-spring-fast), top 220ms var(--gbpsm3-spring-fast);',
            '}',
            '.gbpsm3-burger-line:nth-child(1) { top: 0; }',
            '.gbpsm3-burger-line:nth-child(2) { top: 4.6px; width: 11px; }',
            '.gbpsm3-burger-line:nth-child(3) { top: 9.2px; }',
            '#gbpsm3-toggle[aria-expanded="true"] .gbpsm3-burger-line:nth-child(1) {',
            '    top: 4.6px;',
            '    transform: rotate(45deg);',
            '}',
            '#gbpsm3-toggle[aria-expanded="true"] .gbpsm3-burger-line:nth-child(2) {',
            '    opacity: 0;',
            '    transform: scaleX(0.2);',
            '}',
            '#gbpsm3-toggle[aria-expanded="true"] .gbpsm3-burger-line:nth-child(3) {',
            '    top: 4.6px;',
            '    transform: rotate(-45deg);',
            '}',

            /* --- Page Title & Right Metadata --- */
            '#gbpsm3-title-link {',
            '    flex: 1 1 auto;',
            '    min-width: 0;',
            '    display: flex;',
            '    align-items: center;',
            '    margin: 0;',
            '    padding: 4px 2px;',
            '    color: var(--gbpsm3-on-surface);',
            '    text-decoration: none;',
            '    border-radius: 8px;',
            '    transition: color 180ms var(--gbpsm3-ease-fx);',
            '}',
            '@media (hover: hover) {',
            '    #gbpsm3-title-link:hover {',
            '        color: var(--gbpsm3-primary);',
            '    }',
            '}',
            '#gbpsm3-title-link:focus-visible,',
            '#gbpsm3-copyright:focus-visible {',
            '    outline: 2px solid var(--gbpsm3-primary);',
            '    outline-offset: 2px;',
            '    border-radius: 6px;',
            '}',
            '#gbpsm3-page-title {',
            '    font-family: var(--gbpsm3-font-body);',
            '    font-size: 13px;',
            '    font-weight: 700;',
            '    line-height: 1.2;',
            '    letter-spacing: -0.015em;',
            '    white-space: nowrap;',
            '    overflow: hidden;',
            '    text-overflow: ellipsis;',
            '}',
            '#gbpsm3-right {',
            '    flex: 0 0 auto;',
            '    display: flex;',
            '    align-items: center;',
            '    gap: 8px;',
            '    white-space: nowrap;',
            '    color: var(--gbpsm3-on-surface-var);',
            '    font-size: 11px;',
            '    line-height: 1;',
            '}',
            '#gbpsm3-copyright {',
            '    color: inherit;',
            '    text-decoration: none;',
            '    font-family: var(--gbpsm3-font-body);',
            '    font-weight: 600;',
            '    letter-spacing: -0.01em;',
            '    transition: color 180ms var(--gbpsm3-ease-fx);',
            '}',
            '@media (hover: hover) {',
            '    #gbpsm3-copyright:hover {',
            '        color: var(--gbpsm3-primary);',
            '    }',
            '}',
            '#gbpsm3-visits {',
            '    font-family: var(--gbpsm3-font-mono);',
            '    font-size: 10.5px;',
            '    font-weight: 500;',
            '    font-variant-numeric: tabular-nums;',
            '    opacity: 0.85;',
            '}',
            '#gbpsm3-visits:not(:empty)::before {',
            '    content: "\\00B7";',
            '    margin-right: 8px;',
            '    opacity: 0.55;',
            '}',
            '@media (max-width: 440px) {',
            '    #gbpsm3-copyright { display: none; }',
            '    #gbpsm3-visits:not(:empty)::before { display: none; }',
            '}',

            /* --- Slide-up Expressive Menu Sheet --- */
            '#' + MENU_ID + ' {',
            '    position: fixed;',
            '    bottom: calc(var(--gbpsm3-bar-h) + 12px + env(safe-area-inset-bottom, 0px));',
            '    left: 12px;',
            '    z-index: 99998;',
            '    width: min(312px, calc(100vw - 24px));',
            '    max-height: calc(100vh - var(--gbpsm3-bar-h) - 40px - env(safe-area-inset-bottom, 0px));',
            '    max-height: calc(100dvh - var(--gbpsm3-bar-h) - 40px - env(safe-area-inset-bottom, 0px));',
            '    overflow-y: auto;',
            '    overscroll-behavior: contain;',
            '    scrollbar-width: thin;',
            '    scrollbar-color: var(--gbpsm3-outline-var) transparent;',
            '    margin: 0;',
            '    padding: 8px;',
            '    background: var(--gbpsm3-surface-high);',
            '    border: 1px solid color-mix(in srgb, var(--gbpsm3-outline-var) 75%, transparent);',
            '    border-radius: 26px;',
            '    box-shadow: var(--gbpsm3-menu-shadow);',
            '    transform-origin: bottom left;',
            '    opacity: 0;',
            '    visibility: hidden;',
            '    pointer-events: none;',
            '    transform: translateY(14px) scale(0.92);',
            '    transition: opacity 180ms var(--gbpsm3-ease-fx), transform 340ms var(--gbpsm3-spring-spatial), visibility 0s linear 200ms;',
            '}',
            '#' + MENU_ID + '.gbpsm3-open {',
            '    opacity: 1;',
            '    visibility: visible;',
            '    pointer-events: auto;',
            '    transform: translateY(0) scale(1);',
            '    transition: opacity 180ms var(--gbpsm3-ease-fx), transform 380ms var(--gbpsm3-spring-spatial), visibility 0s linear 0s;',
            '}',
            '#gbpsm3-list {',
            '    display: flex;',
            '    flex-direction: column;',
            '    gap: 2px;',
            '    margin: 0;',
            '    padding: 0;',
            '    list-style: none;',
            '}',
            '.gbpsm3-item {',
            '    position: relative;',
            '    overflow: hidden;',
            '    display: flex;',
            '    align-items: center;',
            '    gap: 12px;',
            '    min-height: 44px;',
            '    margin: 0;',
            '    padding: 5px 12px 5px 5px;',
            '    border: 0;',
            '    border-radius: 16px;',
            '    color: var(--gbpsm3-on-surface);',
            '    background: transparent;',
            '    text-decoration: none;',
            '    font-family: var(--gbpsm3-font-body);',
            '    font-size: 13.5px;',
            '    font-weight: 600;',
            '    line-height: 1.25;',
            '    letter-spacing: -0.01em;',
            '    -webkit-tap-highlight-color: transparent;',
            '    opacity: 0;',
            '    transform: translateY(8px);',
            '    transition: background-color 180ms var(--gbpsm3-ease-fx), color 180ms var(--gbpsm3-ease-fx), border-radius 240ms var(--gbpsm3-spring-fast), transform 260ms var(--gbpsm3-spring-fast), opacity 220ms var(--gbpsm3-ease-fx);',
            '}',
            '#' + MENU_ID + '.gbpsm3-open .gbpsm3-item {',
            '    opacity: 1;',
            '    transform: translateY(0);',
            '}',
            '.gbpsm3-ico {',
            '    position: relative;',
            '    z-index: 1;',
            '    flex: 0 0 34px;',
            '    width: 34px;',
            '    height: 34px;',
            '    border-radius: 11px;',
            '    display: inline-flex;',
            '    align-items: center;',
            '    justify-content: center;',
            '    background: var(--gbpsm3-secondary-container);',
            '    color: var(--gbpsm3-on-secondary-container);',
            '    font-size: 13.5px;',
            '    transition: background-color 200ms var(--gbpsm3-ease-fx), color 200ms var(--gbpsm3-ease-fx), border-radius 260ms var(--gbpsm3-spring-spatial), transform 240ms var(--gbpsm3-spring-fast);',
            '}',
            '.gbpsm3-label {',
            '    position: relative;',
            '    z-index: 1;',
            '    flex: 1 1 auto;',
            '    min-width: 0;',
            '    overflow: hidden;',
            '    text-overflow: ellipsis;',
            '    white-space: nowrap;',
            '}',
            '@media (hover: hover) {',
            '    .gbpsm3-item:hover {',
            '        background: var(--gbpsm3-primary-container);',
            '        color: var(--gbpsm3-on-primary-container);',
            '        border-radius: 999px;',
            '        transform: translateX(3px);',
            '    }',
            '    .gbpsm3-item:hover .gbpsm3-ico {',
            '        background: var(--gbpsm3-primary);',
            '        color: var(--gbpsm3-on-primary);',
            '        border-radius: 50%;',
            '        transform: scale(1.04);',
            '    }',
            '}',
            '.gbpsm3-item:active {',
            '    background: color-mix(in srgb, var(--gbpsm3-primary-container) 82%, var(--gbpsm3-primary));',
            '    color: var(--gbpsm3-on-primary-container);',
            '    border-radius: 12px;',
            '    transform: scale(0.975);',
            '}',
            '.gbpsm3-item:focus-visible {',
            '    outline: 2.5px solid var(--gbpsm3-primary);',
            '    outline-offset: -2px;',
            '    background: var(--gbpsm3-surface-highest);',
            '}',

            /* --- Scoped M3 Ripple --- */
            '.gbpsm3-ripple {',
            '    position: absolute;',
            '    border-radius: 50%;',
            '    background: currentColor;',
            '    opacity: 0.16;',
            '    transform: scale(0);',
            '    pointer-events: none;',
            '    z-index: 0;',
            '    animation: gbpsm3RippleFx 540ms cubic-bezier(0.2, 0, 0, 1) forwards;',
            '}',
            '@keyframes gbpsm3RippleFx {',
            '    from { transform: scale(0); opacity: 0.22; }',
            '    to { transform: scale(1); opacity: 0; }',
            '}',

            /* --- Reduced Motion --- */
            '@media (prefers-reduced-motion: reduce) {',
            '    #' + BAR_ID + ', #' + MENU_ID + ', #gbpsm3-toggle, .gbpsm3-burger-line, .gbpsm3-item, .gbpsm3-ico {',
            '        transition-duration: 0.01ms !important;',
            '        animation-duration: 0.01ms !important;',
            '    }',
            '    .gbpsm3-item { opacity: 1; transform: none; }',
            '    .gbpsm3-ripple { display: none; }',
            '}'
        ].join('\n');
    }

    var gbpsm3Items = [
        { href: 'https://itesteye.com/about', icon: 'fa fa-user', label: 'About Me' },
        { href: 'https://gbps.me/download', icon: 'fa-solid fa-download', label: 'Download Apps' },
        { href: 'https://gbps.me/', icon: 'fa-solid fa-cloud-moon', label: 'Weather & Prayer' },
        { href: 'https://gbps.me/poster', icon: 'fas fa-image', label: 'Poster Maker' },
        { href: 'https://shamsi.co.za/ad', icon: 'fas fa-rectangle-ad', label: 'Create Ad' },
        { href: 'https://itesteye.com', icon: 'fa fa-random', label: 'Optometry' },
        { href: 'https://gbps.me/chromia.html', icon: 'fas fa-swatchbook', label: 'Golden Ratio Palette' },
        { href: 'https://gbps.me/invoice', icon: 'fas fa-file-invoice-dollar', label: 'Invoice Maker' },
        {
            href: 'https://itesteye.com/letter',
            icon: 'fas fa-file-pen',
            label: 'Letter Maker',
            title: 'A valid sick note must be issued and signed by a medical practitioner registered with the HPCSA'
        },
        { href: 'https://gbps.me/profit.html', icon: 'fas fa-chart-line', label: 'Profit Calculator' },
        { href: 'https://theattn.com', icon: 'fa-solid fa-newspaper', label: 'News' },
        { href: 'https://shamsi.co.za', icon: 'fas fa-house-chimney', label: 'Properties' },
        { href: 'https://gbps.me/more', icon: 'fas fa-gauge-high', label: 'Tools Home' }
    ];

    function gbpsm3Init() {
        if (window.__gbpsM3FooterInit || document.getElementById(BAR_ID)) return;
        if (!document.body) return;
        window.__gbpsM3FooterInit = true;

        // Auto-load Font Awesome & M3 Expressive fonts only if absent on host page
        gbpsm3EnsureLink(
            'link[href*="font-awesome"]',
            'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css',
            'fa'
        );
        gbpsm3EnsureLink(
            'link[href*="Plus+Jakarta+Sans"]',
            'https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700&display=swap',
            'jakarta'
        );
        gbpsm3EnsureLink(
            'link[href*="JetBrains+Mono"]',
            'https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500&display=swap',
            'jbmono'
        );

        if (!document.getElementById(STYLE_ID)) {
            var style = document.createElement('style');
            style.id = STYLE_ID;
            style.textContent = gbpsm3BuildCss();
            (document.head || document.documentElement).appendChild(style);
        }

        var rawTitle = document.title || (document.querySelector('title') ? document.querySelector('title').textContent : '');
        var cleanTitle = rawTitle.trim();
        var pageTitle = cleanTitle || window.location.pathname.split('/').pop().replace('.html', '') || 'Home';

        document.body.style.paddingBottom = 'calc(44px + env(safe-area-inset-bottom, 0px))';

        // Build Bottom Bar with safe DOM methods (textContent for dynamic values)
        var bar = document.createElement('div');
        bar.id = BAR_ID;
        bar.setAttribute('role', 'region');
        bar.setAttribute('aria-label', 'Site navigation bar');

        var toggleBtn = document.createElement('button');
        toggleBtn.id = 'gbpsm3-toggle';
        toggleBtn.type = 'button';
        toggleBtn.setAttribute('aria-label', 'Toggle menu');
        toggleBtn.setAttribute('aria-expanded', 'false');
        toggleBtn.setAttribute('aria-controls', MENU_ID);

        var burger = document.createElement('span');
        burger.className = 'gbpsm3-burger';
        burger.setAttribute('aria-hidden', 'true');
        for (var b = 0; b < 3; b++) {
            var line = document.createElement('span');
            line.className = 'gbpsm3-burger-line';
            burger.appendChild(line);
        }
        toggleBtn.appendChild(burger);

        var titleLink = document.createElement('a');
        titleLink.id = 'gbpsm3-title-link';
        titleLink.href = '/';
        titleLink.title = 'Go to Home';

        var titleSpan = document.createElement('span');
        titleSpan.id = 'gbpsm3-page-title';
        titleSpan.textContent = pageTitle;
        titleLink.appendChild(titleSpan);

        var rightWrap = document.createElement('div');
        rightWrap.id = 'gbpsm3-right';

        var siteName = location.hostname.replace(/^www\./, '');
        var copyrightEl = document.createElement('a');
        copyrightEl.id = 'gbpsm3-copyright';
        copyrightEl.href = '/';
        copyrightEl.textContent = '© ' + new Date().getFullYear() + ' ' + siteName;
        copyrightEl.title = siteName + ' Home';

        var visitsEl = document.createElement('span');
        visitsEl.id = 'gbpsm3-visits';

        rightWrap.appendChild(copyrightEl);
        rightWrap.appendChild(visitsEl);

        bar.appendChild(toggleBtn);
        bar.appendChild(titleLink);
        bar.appendChild(rightWrap);
        document.body.appendChild(bar);

        // Build Slide-up Expressive Menu
        var menu = document.createElement('nav');
        menu.id = MENU_ID;
        menu.setAttribute('aria-label', 'Tools and sites');
        menu.setAttribute('aria-hidden', 'true');

        var list = document.createElement('div');
        list.id = 'gbpsm3-list';

        var itemEls = [];
        for (var i = 0; i < gbpsm3Items.length; i++) {
            var item = gbpsm3Items[i];
            var link = document.createElement('a');
            link.className = 'gbpsm3-item';
            link.href = item.href;
            link.target = '_self';
            link.rel = 'noopener noreferrer';
            if (item.title) link.title = item.title;

            var icoWrap = document.createElement('span');
            icoWrap.className = 'gbpsm3-ico';
            icoWrap.setAttribute('aria-hidden', 'true');

            var ico = document.createElement('i');
            ico.className = item.icon;
            ico.setAttribute('aria-hidden', 'true');
            icoWrap.appendChild(ico);

            var label = document.createElement('span');
            label.className = 'gbpsm3-label';
            label.textContent = item.label;

            link.appendChild(icoWrap);
            link.appendChild(label);
            list.appendChild(link);
            itemEls.push(link);
        }

        menu.appendChild(list);
        document.body.appendChild(menu);

        function applyStagger(isOpen) {
            var reduce = gbpsm3ReducedMotion();
            for (var idx = 0; idx < itemEls.length; idx++) {
                if (reduce || !isOpen) {
                    itemEls[idx].style.transitionDelay = '0ms';
                } else {
                    itemEls[idx].style.transitionDelay = Math.min(idx * 18, 220) + 'ms';
                }
            }
        }

        function closeMenu(returnFocus) {
            if (!menu.classList.contains('gbpsm3-open')) return;
            applyStagger(false);
            menu.classList.remove('gbpsm3-open');
            menu.setAttribute('aria-hidden', 'true');
            toggleBtn.setAttribute('aria-expanded', 'false');
            if (returnFocus) toggleBtn.focus();
        }

        function toggleMenu(e) {
            if (e) e.stopPropagation();
            var isOpen = menu.classList.toggle('gbpsm3-open');
            applyStagger(isOpen);
            menu.setAttribute('aria-hidden', isOpen ? 'false' : 'true');
            toggleBtn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
        }

        toggleBtn.addEventListener('pointerdown', function (e) {
            gbpsm3SpawnRipple(toggleBtn, e);
        });
        toggleBtn.addEventListener('click', toggleMenu);

        document.addEventListener('click', function (e) {
            if (!menu.contains(e.target) && !toggleBtn.contains(e.target)) {
                closeMenu(false);
            }
        });
        document.addEventListener('keydown', function (e) {
            if (e.key === 'Escape') {
                var focusInside = menu.contains(document.activeElement);
                closeMenu(focusInside);
            }
        });

        for (var j = 0; j < itemEls.length; j++) {
            (function (el) {
                el.addEventListener('pointerdown', function (e) {
                    gbpsm3SpawnRipple(el, e);
                });
                el.addEventListener('click', function () {
                    if (el.getAttribute('target') !== '_blank') closeMenu(false);
                });
            })(itemEls[j]);
        }

        // Preserve exact allowed-domain visit counter behavior
        var allowedDomains = /(^|\.)itesteye\.com$|(^|\.)gbps\.me$|(^|\.)theattn\.com$|(^|\.)akhtar\.co\.za$|(^|\.)shamsi\.co\.za$|(^|\.)amslergr\.id$/;
        if (allowedDomains.test(location.hostname)) {
            var counterUrl = 'https://counter.tan360.workers.dev/';
            var page = location.pathname;
            var isNew = false;
            try {
                var key = 'pv:' + page;
                if (!sessionStorage.getItem(key)) {
                    sessionStorage.setItem(key, '1');
                    isNew = true;
                }
            } catch (err) {}
            fetch(counterUrl + '?p=' + encodeURIComponent(page), { method: isNew ? 'POST' : 'GET' })
                .then(function (r) { return r.json(); })
                .then(function (d) {
                    if (d && typeof d.n === 'number') {
                        visitsEl.textContent = d.n.toLocaleString('en-ZA') + ' visits';
                    }
                })
                .catch(function () {});
        }

        window.requestAnimationFrame(function () {
            window.requestAnimationFrame(function () {
                bar.classList.add('gbpsm3-show');
            });
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', gbpsm3Init);
    } else {
        gbpsm3Init();
    }
})();
