/**
 * desk.js — Curation desk, clipboard helpers, and drawer subscription client for iyou_baba.
 */

(function () {
  'use strict';

  // Toast Notification System
  function showToast(message, type = 'info') {
    let toastContainer = document.getElementById('baba-toast-container');
    if (!toastContainer) {
      toastContainer = document.createElement('div');
      toastContainer.id = 'baba-toast-container';
      toastContainer.className = 'fixed bottom-5 right-5 z-[99999] flex flex-col gap-2 max-w-sm pointer-events-none';
      document.body.appendChild(toastContainer);
    }

    const toast = document.createElement('div');
    const bgColors = {
      success: 'bg-emerald-600 text-white border-emerald-500',
      error: 'bg-rose-600 text-white border-rose-500',
      info: 'bg-blue-600 text-white border-blue-500',
    };
    const chosenClass = bgColors[type] || bgColors.info;

    toast.className = `px-4 py-3 rounded-xl shadow-2xl border text-sm font-medium flex items-center gap-2 transform transition-all duration-300 translate-y-4 opacity-0 pointer-events-auto ${chosenClass}`;
    toast.innerHTML = `
      <span>${type === 'success' ? '✓' : type === 'error' ? '✕' : 'ℹ'}</span>
      <span class="flex-1">${message}</span>
    `;

    toastContainer.appendChild(toast);

    requestAnimationFrame(() => {
      toast.classList.remove('translate-y-4', 'opacity-0');
    });

    setTimeout(() => {
      toast.classList.add('translate-y-4', 'opacity-0');
      setTimeout(() => toast.remove(), 300);
    }, 3500);
  }

  // Copy URL to Clipboard helper
  function copyToClipboard(text, successMsg = 'Copied to clipboard!') {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(() => {
        showToast(successMsg, 'success');
      }).catch(() => {
        fallbackCopy(text, successMsg);
      });
    } else {
      fallbackCopy(text, successMsg);
    }
  }

  function fallbackCopy(text, successMsg) {
    const el = document.createElement('textarea');
    el.value = text;
    el.setAttribute('readonly', '');
    el.style.position = 'absolute';
    el.style.left = '-9999px';
    document.body.appendChild(el);
    el.select();
    try {
      document.execCommand('copy');
      showToast(successMsg, 'success');
    } catch (e) {
      showToast('Failed to copy', 'error');
    }
    document.body.removeChild(el);
  }

  // Set as Canonical Default Pack
  async function curateSetDefault(packSlug, buttonEl) {
    if (!packSlug) return;
    if (buttonEl) buttonEl.disabled = true;

    try {
      const resp = await fetch(`/api/v1/packs/${encodeURIComponent(packSlug)}/curate_default/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Requested-With': 'XMLHttpRequest',
        },
      });
      const data = await resp.json();

      if (resp.ok && data.success) {
        showToast(`Pack "${data.title}" is now the Sovereign Canonical Default!`, 'success');
        setTimeout(() => window.location.reload(), 800);
      } else {
        showToast(data.error || 'Failed to curate canonical default pack', 'error');
        if (buttonEl) buttonEl.disabled = false;
      }
    } catch (err) {
      showToast(`Network error: ${err.message}`, 'error');
      if (buttonEl) buttonEl.disabled = false;
    }
  }

  // Toggle Drawer Subscription
  async function toggleDrawerSubscription(userDid, packSlug, buttonEl) {
    if (!userDid || !packSlug) return;
    if (buttonEl) buttonEl.disabled = true;

    try {
      const resp = await fetch(`/api/v1/users/${encodeURIComponent(userDid)}/drawer/toggle/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Requested-With': 'XMLHttpRequest',
        },
        body: JSON.stringify({ pack_slug: packSlug }),
      });
      const data = await resp.json();

      if (resp.ok) {
        const isActive = data.is_active_in_drawer;
        showToast(isActive ? 'Subscribed to drawer!' : 'Removed from drawer', 'info');
        if (buttonEl) {
          buttonEl.disabled = false;
          if (isActive) {
            buttonEl.classList.remove('bg-slate-100', 'text-slate-700', 'dark:bg-slate-800', 'dark:text-slate-300');
            buttonEl.classList.add('bg-blue-600', 'text-white');
            buttonEl.innerText = '✓ In Drawer';
          } else {
            buttonEl.classList.remove('bg-blue-600', 'text-white');
            buttonEl.classList.add('bg-slate-100', 'text-slate-700', 'dark:bg-slate-800', 'dark:text-slate-300');
            buttonEl.innerText = '+ Add to Drawer';
          }
        }
      } else {
        showToast(data.error || 'Failed to update subscription', 'error');
        if (buttonEl) buttonEl.disabled = false;
      }
    } catch (err) {
      showToast(`Error: ${err.message}`, 'error');
      if (buttonEl) buttonEl.disabled = false;
    }
  }

  // Category Filter for Sticker Grids
  function filterStickersByCategory(category, activeBtn) {
    const items = document.querySelectorAll('.sticker-item-card');
    const buttons = document.querySelectorAll('.category-filter-btn');

    buttons.forEach(btn => {
      btn.classList.remove('bg-blue-600', 'text-white', 'border-blue-600');
      btn.classList.add('bg-white', 'text-slate-700', 'border-slate-200', 'dark:bg-slate-800', 'dark:text-slate-300', 'dark:border-slate-700');
    });

    if (activeBtn) {
      activeBtn.classList.remove('bg-white', 'text-slate-700', 'border-slate-200', 'dark:bg-slate-800', 'dark:text-slate-300', 'dark:border-slate-700');
      activeBtn.classList.add('bg-blue-600', 'text-white', 'border-blue-600');
    }

    items.forEach(card => {
      const cardCategory = card.getAttribute('data-category');
      if (category === 'all' || cardCategory === category) {
        card.style.display = '';
      } else {
        card.style.display = 'none';
      }
    });
  }

  // Motion Hygiene & Animation Controls
  function initMotionControls() {
    let savedPref = localStorage.getItem('baba_motion_paused');
    let isPaused = false;
    if (savedPref !== null) {
      isPaused = savedPref === 'true';
    } else {
      isPaused = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    }
    setMotionPaused(isPaused, false);
  }

  function setMotionPaused(paused, notify = true) {
    window.babaMotionPaused = !!paused;
    localStorage.setItem('baba_motion_paused', window.babaMotionPaused ? 'true' : 'false');

    if (window.babaMotionPaused) {
      document.body.classList.add('baba-motion-paused');
    } else {
      document.body.classList.remove('baba-motion-paused');
    }

    // Update toggle buttons text & icons
    const toggleBtns = document.querySelectorAll('.baba-motion-toggle-btn');
    toggleBtns.forEach((btn) => {
      if (window.babaMotionPaused) {
        btn.innerHTML = '<span>▶</span><span>Play Motion</span>';
        btn.setAttribute('title', 'Resume animations');
      } else {
        btn.innerHTML = '<span>⏸</span><span>Pause Motion</span>';
        btn.setAttribute('title', 'Pause animations');
      }
    });

    if (notify) {
      showToast(window.babaMotionPaused ? 'Motion & animations paused' : 'Animations active', 'info');
    }
  }

  function toggleMotion() {
    setMotionPaused(!window.babaMotionPaused, true);
  }

  // Pack Item Reordering (Foundry Sequencer)
  async function movePackItem(packSlug, stickerId, direction) {
    const container = document.getElementById('pack-sequencer-grid');
    if (!container) return;

    const cards = Array.from(container.querySelectorAll('.pack-sequencer-card'));
    const currentIndex = cards.findIndex(c => c.getAttribute('data-sticker-id') === stickerId);
    if (currentIndex === -1) return;

    const targetIndex = direction === 'left' ? currentIndex - 1 : currentIndex + 1;
    if (targetIndex < 0 || targetIndex >= cards.length) return;

    // Swap in DOM
    const currentCard = cards[currentIndex];
    const targetCard = cards[targetIndex];

    if (direction === 'left') {
      container.insertBefore(currentCard, targetCard);
    } else {
      container.insertBefore(targetCard, currentCard);
    }

    // Rebuild order manifest
    const newCards = Array.from(container.querySelectorAll('.pack-sequencer-card'));
    const orderPayload = newCards.map((c, idx) => {
      // Update badge display in DOM
      const badge = c.querySelector('.order-index-badge');
      if (badge) badge.textContent = `#${idx + 1}`;
      return {
        sticker_id: c.getAttribute('data-sticker-id'),
        order: idx + 1,
      };
    });

    try {
      const resp = await fetch(`/api/v1/packs/${encodeURIComponent(packSlug)}/reorder/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Requested-With': 'XMLHttpRequest',
        },
        body: JSON.stringify({ order: orderPayload }),
      });
      const data = await resp.json();
      if (resp.ok && data.success) {
        showToast('Sequencing saved', 'success');
      } else {
        showToast(data.error || 'Failed to save reorder', 'error');
      }
    } catch (err) {
      showToast(`Reorder failed: ${err.message}`, 'error');
    }
  }

  // Remove Sticker from Pack
  async function removePackSticker(packSlug, stickerId) {
    if (!confirm('Remove this sticker from the pack? (The sticker asset will remain in the vault)')) {
      return;
    }

    try {
      const resp = await fetch(`/api/v1/packs/${encodeURIComponent(packSlug)}/remove-sticker/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Requested-With': 'XMLHttpRequest',
        },
        body: JSON.stringify({ sticker_id: stickerId }),
      });
      const data = await resp.json();
      if (resp.ok && data.success) {
        showToast('Sticker removed from pack', 'info');
        const card = document.querySelector(`.pack-sequencer-card[data-sticker-id="${stickerId}"]`);
        if (card) card.remove();
        // Re-index remaining cards
        const container = document.getElementById('pack-sequencer-grid');
        if (container) {
          const cards = Array.from(container.querySelectorAll('.pack-sequencer-card'));
          cards.forEach((c, idx) => {
            const badge = c.querySelector('.order-index-badge');
            if (badge) badge.textContent = `#${idx + 1}`;
          });
        }
      } else {
        showToast(data.error || 'Failed to remove sticker', 'error');
      }
    } catch (err) {
      showToast(`Removal failed: ${err.message}`, 'error');
    }
  }

  // Expose to global window
  window.babaDesk = {
    showToast,
    copyToClipboard,
    curateSetDefault,
    toggleDrawerSubscription,
    filterStickersByCategory,
    toggleMotion,
    setMotionPaused,
    movePackItem,
    removePackSticker,
  };

  document.addEventListener('DOMContentLoaded', () => {
    initMotionControls();
  });
})();
