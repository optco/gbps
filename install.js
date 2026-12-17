/* "Install app" button for gbps.me. Load in <head> WITHOUT defer so the event is not missed. */
(function () {
  var promptEvent = null;
  var btn = null;

  function remove() {
    if (btn) { btn.remove(); btn = null; }
  }

  function show() {
    if (btn || !promptEvent || !document.body) return;
    btn = document.createElement('button');
    btn.type = 'button';
    btn.textContent = 'Install app';
    btn.style.cssText = 'position:fixed;left:50%;transform:translateX(-50%);' +
      'bottom:calc(52px + env(safe-area-inset-bottom, 0px));z-index:1100;' +
      'border-radius:999px;box-shadow:0 8px 24px rgba(0,0,0,.3);white-space:nowrap';
    btn.addEventListener('click', function () {
      var e = promptEvent;
      promptEvent = null;
      remove();
      if (e) e.prompt();
    });
    document.body.appendChild(btn);
  }

  window.addEventListener('beforeinstallprompt', function (e) {
    e.preventDefault();
    promptEvent = e;
    show();
  });
  document.addEventListener('DOMContentLoaded', show);
  window.addEventListener('appinstalled', function () { promptEvent = null; remove(); });
})();
