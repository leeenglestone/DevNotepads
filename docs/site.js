(() => {
  const key = 'devnotepads-theme';
  const system = window.matchMedia('(prefers-color-scheme: dark)');
  let preference = 'system';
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
      const link = source.closest('.screenshot-link');
      if (link) {
        link.href = theme === 'dark' ? source.srcset : source.nextElementSibling.getAttribute('src');
      }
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
    applyTheme();
  });
})();
