// this is load.js file
(function () {
    'use strict';
    if (window.__gbpsM3LoaderInit) return;
    window.__gbpsM3LoaderInit = true;

    // 1. Resolve footer.js relative to this script's own URL so preview/local
    //    and every external host load the matching footer.js without hardcoding.
    var fallbackFooterUrl = 'https://gbps.me/footer.js';
    var footerUrl = fallbackFooterUrl;
    var currentScript = document.currentScript;

    if (currentScript && currentScript.src) {
        try {
            footerUrl = new URL('footer.js', currentScript.src).href;
        } catch (err) {
            footerUrl = fallbackFooterUrl;
        }
    }

    var alreadyLoaded =
        !!document.querySelector('script[data-gbpsm3-role="footer"]') ||
        !!document.querySelector('script[src="' + footerUrl + '"]') ||
        !!document.querySelector('script[src$="/footer.js"]') ||
        !!document.querySelector('script[src="footer.js"]');

    if (!alreadyLoaded && !document.getElementById('gbpsm3-bar')) {
        var script = document.createElement('script');
        script.src = footerUrl;
        script.async = true;
        script.setAttribute('data-gbpsm3-role', 'footer');
        (document.head || document.documentElement).appendChild(script);
    }

    // 2. Preserve legacy ambient blob coordinates for external pages that reference them.
    try {
        var root = document.documentElement;
        if (root && root.style && typeof root.style.setProperty === 'function') {
            var randomPercent = function (min, max) {
                return (Math.random() * (max - min) + min).toFixed(2) + '%';
            };
            root.style.setProperty('--b1-top', randomPercent(0, 60));
            root.style.setProperty('--b1-left', randomPercent(0, 60));
            root.style.setProperty('--b2-top', randomPercent(0, 60));
            root.style.setProperty('--b2-left', randomPercent(0, 60));
            root.style.setProperty('--b3-top', randomPercent(0, 60));
            root.style.setProperty('--b3-left', randomPercent(0, 60));
        }
    } catch (err) {}
})();
