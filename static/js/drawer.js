// static/js/drawer.js - Sovereign Drawer Subscription Controller
(function() {
  function getCookie(name) {
    var cookieValue = null;
    if (document.cookie && document.cookie !== '') {
      var cookies = document.cookie.split(';');
      for (var i = 0; i < cookies.length; i++) {
        var cookie = cookies[i].trim();
        if (cookie.substring(0, name.length + 1) === (name + '=')) {
          cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
          break;
        }
      }
    }
    return cookieValue;
  }

  function updateButtonState(btn, subscribed) {
    btn.setAttribute('data-subscribed', subscribed ? 'true' : 'false');
    var icon = btn.querySelector('.drawer-icon');
    var label = btn.querySelector('.drawer-label');
    var isDetailHero = btn.classList.contains('shadow-sm');

    if (subscribed) {
      if (icon) icon.textContent = '✓';
      if (label) label.textContent = isDetailHero ? 'Subscribed in Drawer' : 'In Drawer';
      btn.className = btn.className
        .replace(/bg-blue-600|hover:bg-blue-700|text-white|bg-slate-100|hover:bg-slate-200|text-slate-700|border-slate-300|dark:bg-slate-800\/80|dark:text-slate-300|dark:border-slate-700/g, '')
        .trim();
      btn.classList.add(
        'bg-emerald-50', 'text-emerald-700', 'border', 'border-emerald-300',
        'dark:bg-emerald-950/50', 'dark:text-emerald-300', 'dark:border-emerald-800/60'
      );
    } else {
      if (icon) icon.textContent = isDetailHero ? '📥' : '+';
      if (label) label.textContent = isDetailHero ? 'Subscribe to Drawer' : 'Add to Drawer';
      btn.className = btn.className
        .replace(/bg-emerald-50|text-emerald-700|border-emerald-300|dark:bg-emerald-950\/50|dark:text-emerald-300|dark:border-emerald-800\/60/g, '')
        .trim();
      if (isDetailHero) {
        btn.classList.add('bg-blue-600', 'hover:bg-blue-700', 'text-white', 'border', 'border-blue-500');
      } else {
        btn.classList.add(
          'bg-slate-100', 'hover:bg-slate-200', 'text-slate-700', 'border', 'border-slate-300',
          'dark:bg-slate-800/80', 'dark:hover:bg-slate-800', 'dark:text-slate-300', 'dark:border-slate-700'
        );
      }
    }
  }

  document.addEventListener('DOMContentLoaded', function() {
    var buttons = document.querySelectorAll('.drawer-toggle-btn');
    buttons.forEach(function(btn) {
      btn.addEventListener('click', function(e) {
        e.preventDefault();
        var url = btn.getAttribute('data-toggle-url');
        var packId = btn.getAttribute('data-pack-id');
        var slug = btn.getAttribute('data-slug');
        var csrftoken = getCookie('baba_csrftoken') || getCookie('csrftoken');

        btn.disabled = true;
        btn.style.opacity = '0.6';

        fetch(url, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrftoken,
          },
          body: JSON.stringify({
            pack_id: packId || undefined,
            slug: slug
          })
        })
        .then(function(res) {
          if (!res.ok) throw new Error('Subscription request failed: ' + res.status);
          return res.json();
        })
        .then(function(data) {
          if (data.success) {
            // Update all buttons targeting this pack on the current view
            var targetButtons = document.querySelectorAll('.drawer-toggle-btn[data-pack-id="' + packId + '"]');
            targetButtons.forEach(function(b) {
              updateButtonState(b, data.subscribed);
            });
          }
        })
        .catch(function(err) {
          console.error('[Drawer] Subscription error:', err);
        })
        .finally(function() {
          btn.disabled = false;
          btn.style.opacity = '1';
        });
      });
    });
  });
})();
