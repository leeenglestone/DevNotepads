(() => {
  const key = 'devnotepads-theme';
  const system = window.matchMedia('(prefers-color-scheme: dark)');
  let preference;
  let themeToggle;
  let screenshotDialog;
  let screenshotTrigger;
  let screenshotZoom;
  try {
    const saved = localStorage.getItem(key);
    if (saved === 'light' || saved === 'dark') preference = saved;
  } catch {
    // System theme remains available when browser storage is disabled.
  }

  function applyTheme() {
    const theme = preference ?? (system.matches ? 'dark' : 'light');
    document.documentElement.dataset.theme = theme;
    themeToggle?.setAttribute('aria-checked', String(theme === 'dark'));

    for (const source of document.querySelectorAll('picture > source[media]')) {
      source.media = theme === 'dark' ? 'all' : 'not all';
      const link = source.closest('[data-screenshot]');
      if (link) {
        const preview = source.nextElementSibling;
        link.href = theme === 'dark'
          ? source.dataset.fullSrc || source.srcset
          : preview.dataset.fullSrc || preview.getAttribute('src');
      }
    }
    if (screenshotDialog?.open) updateScreenshot();
  }

  function updateScreenshot() {
    const image = screenshotDialog.querySelector('img');
    image.alt = screenshotTrigger.querySelector('img').alt;
    image.src = screenshotTrigger.href;
  }

  function setScreenshotZoom(zoomed) {
    const viewport = screenshotDialog.querySelector('.screenshot-dialog-viewport');
    viewport.classList.toggle('actual-size', zoomed);
    viewport.scrollTo(0, 0);
    screenshotZoom.textContent = zoomed ? 'Fit to window' : 'Actual size';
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
          <div class="screenshot-dialog-actions">
            <button type="button" class="screenshot-zoom">Actual size</button>
            <form method="dialog"><button type="submit" autofocus>Close</button></form>
          </div>
        </div>
        <div class="screenshot-dialog-viewport" tabindex="0" role="region" aria-label="Screenshot image"><img alt=""></div>
      </div>`;
    document.body.append(screenshotDialog);
    screenshotZoom = screenshotDialog.querySelector('.screenshot-zoom');
    screenshotZoom.addEventListener('click', () => {
      setScreenshotZoom(!screenshotDialog.querySelector('.actual-size'));
    });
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
        setScreenshotZoom(false);
        updateScreenshot();
        screenshotDialog.showModal();
      });
    }
  }

  applyTheme();
  system.addEventListener('change', applyTheme);
  document.addEventListener('DOMContentLoaded', () => {
    themeToggle = document.querySelector('.theme-picker');
    themeToggle.addEventListener('click', () => {
      preference = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
      try { localStorage.setItem(key, preference); } catch {}
      applyTheme();
    });
    themeToggle.hidden = false;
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
