(() => {
  const key = 'devnotepads-theme';
  const system = window.matchMedia('(prefers-color-scheme: dark)');
  let preference = 'system';
  let screenshotDialog;
  let screenshotTrigger;
  try {
    const saved = localStorage.getItem(key);
    if (saved === 'light' || saved === 'dark') preference = saved;
  } catch {
    // System theme remains available when browser storage is disabled.
  }

  function applyTheme() {
    const theme = preference === 'system' ? (system.matches ? 'dark' : 'light') : preference;
    document.documentElement.dataset.theme = theme;

    for (const source of document.querySelectorAll('picture > source[media]')) {
      source.media = theme === 'dark' ? 'all' : 'not all';
      const link = source.closest('[data-screenshot]');
      if (link) {
        link.href = theme === 'dark' ? source.srcset : source.nextElementSibling.getAttribute('src');
      }
    }
    if (screenshotDialog?.open) updateScreenshot();
  }

  function updateScreenshot() {
    const image = screenshotDialog.querySelector('img');
    image.alt = screenshotTrigger.querySelector('img').alt;
    image.src = screenshotTrigger.href;
  }

  function setupScreenshots() {
    const links = document.querySelectorAll('[data-screenshot]');
    if (!links.length || !('showModal' in HTMLDialogElement.prototype)) return;

    screenshotDialog = document.createElement('dialog');
    screenshotDialog.className = 'screenshot-dialog';
    screenshotDialog.setAttribute('aria-labelledby', 'screenshot-title');
    screenshotDialog.innerHTML = `
      <div class="screenshot-dialog-content">
        <div class="screenshot-dialog-bar">
          <h2 id="screenshot-title">App screenshot</h2>
          <form method="dialog"><button type="submit" autofocus>Close</button></form>
        </div>
        <img alt="">
      </div>`;
    document.body.append(screenshotDialog);
    screenshotDialog.addEventListener('click', event => {
      if (event.target === screenshotDialog) screenshotDialog.close();
    });
    screenshotDialog.addEventListener('close', () => {
      screenshotTrigger.focus({ preventScroll: true });
    });

    for (const link of links) {
      link.setAttribute('aria-haspopup', 'dialog');
      link.addEventListener('click', event => {
        event.preventDefault();
        screenshotTrigger = link;
        updateScreenshot();
        screenshotDialog.showModal();
      });
    }
  }

  applyTheme();
  system.addEventListener('change', applyTheme);
  document.addEventListener('DOMContentLoaded', () => {
    const picker = document.querySelector('.theme-picker');
    const select = picker.querySelector('select');
    select.value = preference;
    select.addEventListener('change', () => {
      preference = select.value;
      try {
        if (preference === 'system') localStorage.removeItem(key);
        else localStorage.setItem(key, preference);
      } catch {
        // Keep the selection for the current page.
      }
      applyTheme();
    });
    picker.hidden = false;
    setupScreenshots();
    applyTheme();
  });
})();

document.addEventListener('DOMContentLoaded', () => {
  const diagram = document.querySelector('.mcp-connection-svg');
  const toggle = document.querySelector('.mcp-motion-toggle');
  if (!diagram || !toggle || typeof diagram.pauseAnimations !== 'function') return;

  const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
  let paused = false;
  function setMotion() {
    if (motion.matches || paused) diagram.pauseAnimations();
    else diagram.unpauseAnimations();
    toggle.hidden = motion.matches;
    toggle.textContent = paused ? 'Resume animation' : 'Pause animation';
  }
  motion.addEventListener('change', setMotion);
  toggle.addEventListener('click', () => {
    paused = !paused;
    setMotion();
  });
  setMotion();
});
