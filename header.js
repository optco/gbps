// Shared top navigation header for gbps.me (logo -> home, Speed, Map, Apps, Weather, day/night switch)
(function () {
    'use strict';

    var HEADER_ID = 'gbpsm3-header';
    var STYLE_ID = 'gbpsm3-header-styles';

    var currentScript = document.currentScript;
    var scriptSrc = currentScript && currentScript.src ? currentScript.src : '';

    var navItems = [
        { key: 'speed', path: '/speed', label: 'Speed', match: /^\/speed(\.html|\/)?$/i },
        { key: 'map', path: '/map', label: 'Map', match: /^\/map(\.html|\/)?$/i },
        { key: 'apps', path: '/', label: 'Apps', match: /^\/(index\.html)?$/i },
        { key: 'weather', path: '/weather.html', label: 'Weather', match: /^\/weather(\.html|\/)?$/i }
    ];

    var sunSvg = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>';
    var moonSvg = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';

    function resolveAsset(file) {
        if (scriptSrc) {
            try {
                return new URL(file, scriptSrc).href;
            } catch (e) {}
        }
        return '/' + file;
    }

    function resolveSiteUrl(path) {
        var host = (window.location.hostname || '').toLowerCase().replace(/^www\./, '');
        var isSibling = /(^|\.)(itesteye\.com|theattn\.com|shamsi\.co\.za|akhtar\.co\.za|amslergr\.id)$/.test(host);
        return isSibling ? 'https://gbps.me' + path : path;
    }

    function readSavedTheme() {
        try {
            var t = localStorage.getItem('themePref') || localStorage.getItem('gbps-theme');
            return (t === 'light' || t === 'dark') ? t : null;
        } catch (e) {
            return null;
        }
    }

    function isDark() {
        var t = document.documentElement.getAttribute('data-theme');
        if (t === 'dark') return true;
        if (t === 'light') return false;
        return !!(window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches);
    }

    function applySavedThemeNow() {
        var saved = readSavedTheme();
        if (saved === 'light' || saved === 'dark') {
            document.documentElement.setAttribute('data-theme', saved);
        }
    }

    function ensureFont() {
        if (document.querySelector('link[href*="Plus+Jakarta+Sans"]')) return;
        var link = document.createElement('link');
        link.rel = 'stylesheet';
        link.href = 'https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700&display=swap';
        link.setAttribute('data-gbpsm3-asset', 'jakarta');
        (document.head || document.documentElement).appendChild(link);
    }

    function buildCss(opts) {
        var maxWidth = opts.maxWidth || '1160px';
        var padRightMobile = opts.padRightMobile || '16px';

        return [
            '#' + HEADER_ID + ' {',
            '    --gbpsm3h-ink: var(--md-on-surface, var(--ink, #121826));',
            '    --gbpsm3h-muted: var(--md-on-surface-variant, var(--muted, #445066));',
            '    --gbpsm3h-primary: var(--md-primary, var(--accent, #1B5EBD));',
            '    --gbpsm3h-outline: var(--md-outline-variant, #C2CCDD);',
            '    --gbpsm3h-surface-hover: var(--md-surface-container-high, rgba(18, 24, 38, 0.06));',
            '    --gbpsm3h-font: var(--md-font-body, "Plus Jakarta Sans", system-ui, -apple-system, sans-serif);',
            '    grid-column: 1 / -1;',
            '    width: 100%;',
            '    max-width: ' + maxWidth + ';',
            '    margin: 0 auto;',
            '    padding: 0.9rem 20px 0.45rem;',
            '    display: flex;',
            '    align-items: center;',
            '    justify-content: space-between;',
            '    gap: 1.25rem;',
            '    background: transparent;',
            '    border: 0;',
            '    box-shadow: none;',
            '    box-sizing: border-box;',
            '    position: relative;',
            '    z-index: 40;',
            '    font-family: var(--gbpsm3h-font);',
            '    -webkit-font-smoothing: antialiased;',
            '}',
            '@media (prefers-color-scheme: dark) {',
            '    :root:not([data-theme="light"]) #' + HEADER_ID + ' {',
            '        --gbpsm3h-ink: var(--md-on-surface, var(--ink, #E6ECF7));',
            '        --gbpsm3h-muted: var(--md-on-surface-variant, var(--muted, #A8B6CE));',
            '        --gbpsm3h-primary: var(--md-primary, var(--accent, #9EC5FF));',
            '        --gbpsm3h-outline: var(--md-outline-variant, #34445F);',
            '        --gbpsm3h-surface-hover: var(--md-surface-container-high, rgba(230, 236, 247, 0.1));',
            '    }',
            '}',
            ':root[data-theme="dark"] #' + HEADER_ID + ' {',
            '    --gbpsm3h-ink: var(--md-on-surface, var(--ink, #E6ECF7));',
            '    --gbpsm3h-muted: var(--md-on-surface-variant, var(--muted, #A8B6CE));',
            '    --gbpsm3h-primary: var(--md-primary, var(--accent, #9EC5FF));',
            '    --gbpsm3h-outline: var(--md-outline-variant, #34445F);',
            '    --gbpsm3h-surface-hover: var(--md-surface-container-high, rgba(230, 236, 247, 0.1));',
            '}',
            '#' + HEADER_ID + ' *, #' + HEADER_ID + ' *::before, #' + HEADER_ID + ' *::after {',
            '    box-sizing: border-box;',
            '}',
            '#' + HEADER_ID + ' .gbpsm3h-logo {',
            '    display: inline-flex;',
            '    align-items: center;',
            '    flex-shrink: 0;',
            '    text-decoration: none;',
            '    border-radius: 10px;',
            '    padding: 4px 2px;',
            '    -webkit-tap-highlight-color: transparent;',
            '    transition: opacity 160ms ease;',
            '}',
            '#' + HEADER_ID + ' .gbpsm3h-logo:hover { opacity: 0.82; }',
            '#' + HEADER_ID + ' .gbpsm3h-logo:focus-visible {',
            '    outline: 2px solid var(--gbpsm3h-primary);',
            '    outline-offset: 3px;',
            '}',
            '#' + HEADER_ID + ' .gbpsm3h-logo img {',
            '    height: 26px;',
            '    width: auto;',
            '    display: block;',
            '}',
            '#' + HEADER_ID + ' .gbpsm3h-right {',
            '    display: flex;',
            '    align-items: center;',
            '    gap: 1.35rem;',
            '    flex-shrink: 0;',
            '}',
            '#' + HEADER_ID + ' .gbpsm3h-nav {',
            '    display: flex;',
            '    align-items: center;',
            '    gap: 1.25rem;',
            '    margin: 0;',
            '    padding: 0;',
            '}',
            '#' + HEADER_ID + ' .gbpsm3h-link {',
            '    position: relative;',
            '    display: inline-flex;',
            '    align-items: center;',
            '    min-height: 36px;',
            '    padding: 0 2px;',
            '    font-family: var(--gbpsm3h-font);',
            '    font-size: 0.9rem;',
            '    font-weight: 600;',
            '    letter-spacing: -0.01em;',
            '    color: var(--gbpsm3h-muted);',
            '    text-decoration: none;',
            '    white-space: nowrap;',
            '    flex-shrink: 0;',
            '    border-radius: 6px;',
            '    -webkit-tap-highlight-color: transparent;',
            '    transition: color 160ms ease;',
            '}',
            '#' + HEADER_ID + ' .gbpsm3h-link::after {',
            '    content: "";',
            '    position: absolute;',
            '    left: 0;',
            '    right: 0;',
            '    bottom: 6px;',
            '    height: 2px;',
            '    border-radius: 999px;',
            '    background: var(--gbpsm3h-primary);',
            '    transform: scaleX(0);',
            '    transform-origin: center;',
            '    transition: transform 180ms cubic-bezier(0.16, 1, 0.3, 1);',
            '}',
            '#' + HEADER_ID + ' .gbpsm3h-link:hover {',
            '    color: var(--gbpsm3h-ink);',
            '}',
            '#' + HEADER_ID + ' .gbpsm3h-link:hover::after,',
            '#' + HEADER_ID + ' .gbpsm3h-link[aria-current="page"]::after {',
            '    transform: scaleX(1);',
            '}',
            '#' + HEADER_ID + ' .gbpsm3h-link[aria-current="page"] {',
            '    color: var(--gbpsm3h-ink);',
            '}',
            '#' + HEADER_ID + ' .gbpsm3h-link:focus-visible {',
            '    outline: 2px solid var(--gbpsm3h-primary);',
            '    outline-offset: 2px;',
            '}',
            '#' + HEADER_ID + ' .gbpsm3h-theme {',
            '    width: 38px;',
            '    height: 38px;',
            '    flex-shrink: 0;',
            '    display: inline-flex;',
            '    align-items: center;',
            '    justify-content: center;',
            '    margin: 0;',
            '    padding: 0;',
            '    border: 1px solid color-mix(in srgb, var(--gbpsm3h-outline) 78%, transparent);',
            '    border-radius: 50%;',
            '    background: transparent;',
            '    color: var(--gbpsm3h-ink);',
            '    cursor: pointer;',
            '    -webkit-tap-highlight-color: transparent;',
            '    transition: background-color 160ms ease, border-color 160ms ease, color 160ms ease;',
            '}',
            '#' + HEADER_ID + ' .gbpsm3h-theme:hover {',
            '    background: var(--gbpsm3h-surface-hover);',
            '    border-color: var(--gbpsm3h-primary);',
            '    color: var(--gbpsm3h-primary);',
            '}',
            '#' + HEADER_ID + ' .gbpsm3h-theme:focus-visible {',
            '    outline: 2px solid var(--gbpsm3h-primary);',
            '    outline-offset: 2px;',
            '}',
            '#' + HEADER_ID + ' .gbpsm3h-theme svg { display: block; }',
            '@media (max-width: 600px) {',
            '    #' + HEADER_ID + ' {',
            '        padding: 0.78rem ' + padRightMobile + ' 0.35rem 14px;',
            '        gap: 0.55rem;',
            '    }',
            '    #' + HEADER_ID + ' .gbpsm3h-logo img { height: 20px; }',
            '    #' + HEADER_ID + ' .gbpsm3h-right { gap: 0.55rem; }',
            '    #' + HEADER_ID + ' .gbpsm3h-nav { gap: 0.6rem; }',
            '    #' + HEADER_ID + ' .gbpsm3h-link { font-size: 0.84rem; min-height: 40px; }',
            '    #' + HEADER_ID + ' .gbpsm3h-theme { width: 36px; height: 36px; }',
            '}',
            '@media (max-width: 440px) {',
            '    #' + HEADER_ID + ' {',
            '        padding: 0.72rem ' + padRightMobile + ' 0.35rem 12px;',
            '        gap: 0.4rem;',
            '    }',
            '    #' + HEADER_ID + ' .gbpsm3h-logo img { height: 15px; }',
            '    #' + HEADER_ID + ' .gbpsm3h-right { gap: 0.4rem; }',
            '    #' + HEADER_ID + ' .gbpsm3h-nav { gap: 0.45rem; }',
            '    #' + HEADER_ID + ' .gbpsm3h-link { font-size: 0.78rem; padding: 0 1px; }',
            '    #' + HEADER_ID + ' .gbpsm3h-theme { width: 32px; height: 32px; }',
            '}',
            '@media (prefers-reduced-motion: reduce) {',
            '    #' + HEADER_ID + ' .gbpsm3h-logo,',
            '    #' + HEADER_ID + ' .gbpsm3h-link,',
            '    #' + HEADER_ID + ' .gbpsm3h-link::after,',
            '    #' + HEADER_ID + ' .gbpsm3h-theme {',
            '        transition-duration: 0.01ms !important;',
            '    }',
            '}'
        ].join('\n');
    }

    function gbpsm3HeaderInit() {
        applySavedThemeNow();
        if (window.__gbpsM3HeaderInit || document.getElementById(HEADER_ID)) return;
        if (!document.body) return;
        window.__gbpsM3HeaderInit = true;

        ensureFont();

        var maxWidth = (currentScript && currentScript.getAttribute('data-max-width')) || '';
        var padRightMobile = (currentScript && currentScript.getAttribute('data-pad-right-mobile')) || '';

        if (!document.getElementById(STYLE_ID)) {
            var style = document.createElement('style');
            style.id = STYLE_ID;
            style.textContent = buildCss({
                maxWidth: maxWidth,
                padRightMobile: padRightMobile
            });
            (document.head || document.documentElement).appendChild(style);
        }

        var header = document.createElement('header');
        header.id = HEADER_ID;
        header.className = 'gbpsm3h-bar';

        // Left: logo only (links home to Apps)
        var logoLink = document.createElement('a');
        logoLink.className = 'gbpsm3h-logo';
        logoLink.href = resolveSiteUrl('/');
        logoLink.setAttribute('aria-label', 'gbps.me home (Apps)');
        logoLink.title = 'Apps (Home)';

        var logoImg = document.createElement('img');
        logoImg.src = resolveAsset('gbps.png');
        logoImg.alt = 'gbps.me';
        logoImg.width = 76;
        logoImg.height = 26;
        logoLink.appendChild(logoImg);

        // Right: Speed, Map, Apps, Weather + day/night switch
        var right = document.createElement('div');
        right.className = 'gbpsm3h-right';

        var nav = document.createElement('nav');
        nav.className = 'gbpsm3h-nav';
        nav.setAttribute('aria-label', 'Primary navigation');

        var pathname = window.location.pathname || '/';
        for (var i = 0; i < navItems.length; i++) {
            var item = navItems[i];
            var a = document.createElement('a');
            a.className = 'gbpsm3h-link';
            a.href = resolveSiteUrl(item.path);
            a.textContent = item.label;
            if (item.match.test(pathname)) {
                a.setAttribute('aria-current', 'page');
            }
            nav.appendChild(a);
        }

        var themeBtn = document.createElement('button');
        themeBtn.type = 'button';
        themeBtn.className = 'gbpsm3h-theme';
        themeBtn.id = 'gbpsm3h-theme-btn';

        function syncThemeButton() {
            var dark = isDark();
            themeBtn.innerHTML = dark ? sunSvg : moonSvg;
            var label = dark ? 'Switch to light mode' : 'Switch to dark mode';
            themeBtn.setAttribute('aria-label', label);
            themeBtn.title = label;
        }

        function setTheme(next, broadcast) {
            if (next === 'light' || next === 'dark') {
                document.documentElement.setAttribute('data-theme', next);
                try { localStorage.setItem('themePref', next); } catch (e) {}
            } else {
                document.documentElement.removeAttribute('data-theme');
                try { localStorage.removeItem('themePref'); } catch (e) {}
            }
            syncThemeButton();
            if (broadcast !== false) {
                try {
                    window.dispatchEvent(new CustomEvent('gbps:themechange', {
                        detail: { theme: next, isDark: isDark() }
                    }));
                } catch (e) {}
                if (typeof window.__onMapThemeChange === 'function') {
                    try { window.__onMapThemeChange(); } catch (e) {}
                }
            }
        }

        themeBtn.addEventListener('click', function () {
            setTheme(isDark() ? 'light' : 'dark', true);
        });

        if (window.matchMedia) {
            var mq = window.matchMedia('(prefers-color-scheme: dark)');
            var onSystemChange = function () {
                syncThemeButton();
                if (typeof window.__onMapThemeChange === 'function') {
                    try { window.__onMapThemeChange(); } catch (e) {}
                }
            };
            if (mq.addEventListener) mq.addEventListener('change', onSystemChange);
            else if (mq.addListener) mq.addListener(onSystemChange);
        }

        window.addEventListener('storage', function (ev) {
            if (ev.key === 'themePref' || ev.key === 'gbps-theme') {
                applySavedThemeNow();
                syncThemeButton();
                if (typeof window.__onMapThemeChange === 'function') {
                    try { window.__onMapThemeChange(); } catch (e) {}
                }
            }
        });

        syncThemeButton();

        right.appendChild(nav);
        right.appendChild(themeBtn);
        header.appendChild(logoLink);
        header.appendChild(right);

        // Mount cleanly right where the script runs (zero layout shift), or prepend to body
        if (currentScript && currentScript.parentNode && currentScript.parentNode !== document.head) {
            currentScript.parentNode.insertBefore(header, currentScript);
        } else {
            document.body.insertBefore(header, document.body.firstChild);
        }

        window.gbpsHeader = {
            setTheme: setTheme,
            isDark: isDark
        };
        window.__isMapDark = isDark;
    }

    applySavedThemeNow();
    if (document.body) {
        gbpsm3HeaderInit();
    } else if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', gbpsm3HeaderInit);
    } else {
        gbpsm3HeaderInit();
    }
})();
