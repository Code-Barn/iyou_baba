// Single-source theme controller
(function() {
  function getTheme() {
    return localStorage.getItem('baba_theme') || 
      (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
  }

  function applyTheme(theme) {
    if (theme === 'dark') {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
    localStorage.setItem('baba_theme', theme);
    document.cookie = 'baba_theme=' + theme + '; path=/; max-age=31536000; SameSite=Lax';
  }

  // Pre-paint sync
  applyTheme(getTheme());

  document.addEventListener('DOMContentLoaded', function() {
    var toggleBtn = document.getElementById('theme-toggle');
    if (!toggleBtn) return;
    
    // Clean clone to drop any pre-existing duplicate listeners
    var newBtn = toggleBtn.cloneNode(true);
    toggleBtn.parentNode.replaceChild(newBtn, toggleBtn);

    newBtn.addEventListener('click', function(e) {
      e.preventDefault();
      var current = document.documentElement.classList.contains('dark') ? 'dark' : 'light';
      var target = current === 'dark' ? 'light' : 'dark';
      applyTheme(target);
    });

    var l2Btn = document.getElementById('l2-toggle-header-btn');
    if (l2Btn && !document.getElementById('app-l2-ribbon')) {
      l2Btn.style.display = 'none';
    }
  });
})();
