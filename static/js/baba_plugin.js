/**
 * baba_plugin.js — Sovereign Sticker Drawer Egress Plugin for iyou_draw & mesh satellites.
 * Universal, embeddable sticker drawer with tab switching, search, category filters,
 * animated previews, motion controls, and onSelectSticker callback dispatch.
 */

(function (root, factory) {
  if (typeof define === 'function' && define.amd) {
    define([], factory);
  } else if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.BabaStickerDrawer = factory();
  }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  // Inject plugin-specific scoped styles if not already injected
  function injectStyles() {
    if (document.getElementById('baba-drawer-plugin-styles')) return;
    const style = document.createElement('style');
    style.id = 'baba-drawer-plugin-styles';
    style.textContent = `
      .baba-drawer-root {
        font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        display: flex;
        flex-direction: column;
        height: 100%;
        background-color: var(--baba-drawer-bg, #0F172A);
        color: var(--baba-drawer-text, #F8FAFC);
        border-radius: 16px;
        overflow: hidden;
        border: 1px solid rgba(148, 163, 184, 0.2);
        box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.3);
      }
      .baba-drawer-header {
        padding: 12px 16px;
        border-bottom: 1px solid rgba(148, 163, 184, 0.15);
        display: flex;
        flex-direction: column;
        gap: 10px;
        background: rgba(30, 41, 59, 0.6);
        backdrop-filter: blur(8px);
      }
      .baba-drawer-tabs {
        display: flex;
        align-items: center;
        gap: 6px;
        overflow-x: auto;
      }
      .baba-drawer-tab-btn {
        padding: 6px 12px;
        font-size: 11px;
        font-weight: 600;
        border-radius: 8px;
        border: 1px solid rgba(148, 163, 184, 0.2);
        background: rgba(15, 23, 42, 0.5);
        color: #94A3B8;
        cursor: pointer;
        transition: all 0.15s ease;
        white-space: nowrap;
      }
      .baba-drawer-tab-btn:hover {
        background: rgba(59, 130, 246, 0.15);
        color: #38BDF8;
        border-color: rgba(56, 189, 248, 0.4);
      }
      .baba-drawer-tab-btn.active {
        background: #3B82F6;
        color: #FFFFFF;
        border-color: #3B82F6;
        box-shadow: 0 2px 8px rgba(59, 130, 246, 0.4);
      }
      .baba-drawer-toolbar {
        display: flex;
        align-items: center;
        gap: 8px;
      }
      .baba-drawer-search-input {
        flex: 1;
        padding: 6px 12px;
        font-size: 12px;
        border-radius: 8px;
        border: 1px solid rgba(148, 163, 184, 0.2);
        background: rgba(15, 23, 42, 0.8);
        color: #F8FAFC;
        outline: none;
        transition: border-color 0.15s ease;
      }
      .baba-drawer-search-input:focus {
        border-color: #3B82F6;
      }
      .baba-drawer-filter-btn {
        padding: 6px 10px;
        font-size: 11px;
        font-weight: 600;
        border-radius: 8px;
        border: 1px solid rgba(148, 163, 184, 0.2);
        background: rgba(15, 23, 42, 0.5);
        color: #94A3B8;
        cursor: pointer;
        display: flex;
        align-items: center;
        gap: 4px;
        transition: all 0.15s ease;
      }
      .baba-drawer-filter-btn.active {
        background: rgba(59, 130, 246, 0.2);
        color: #60A5FA;
        border-color: #3B82F6;
      }
      .baba-drawer-categories {
        display: flex;
        align-items: center;
        gap: 6px;
        overflow-x: auto;
        padding: 4px 0;
      }
      .baba-category-pill {
        padding: 3px 8px;
        font-size: 10px;
        border-radius: 6px;
        border: 1px solid rgba(148, 163, 184, 0.15);
        background: rgba(15, 23, 42, 0.4);
        color: #CBD5E1;
        cursor: pointer;
        transition: all 0.15s ease;
        white-space: nowrap;
      }
      .baba-category-pill.active {
        background: rgba(59, 130, 246, 0.25);
        color: #38BDF8;
        border-color: rgba(56, 189, 248, 0.5);
      }
      .baba-drawer-body {
        flex: 1;
        overflow-y: auto;
        padding: 12px;
      }
      .baba-drawer-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(72px, 1fr));
        gap: 10px;
      }
      .baba-plugin-card {
        aspect-ratio: 1;
        border-radius: 12px;
        background: rgba(30, 41, 59, 0.7);
        border: 1px solid rgba(148, 163, 184, 0.2);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 6px;
        cursor: pointer;
        position: relative;
        transition: transform 0.15s ease, border-color 0.15s ease, background-color 0.15s ease;
      }
      .baba-plugin-card:hover {
        transform: translateY(-2px) scale(1.04);
        border-color: #3B82F6;
        background: rgba(30, 41, 59, 0.95);
      }
      .baba-plugin-card:active {
        transform: scale(0.96);
      }
      .baba-plugin-card .preview-box {
        width: 48px;
        height: 48px;
        display: flex;
        align-items: center;
        justify-content: center;
      }
      .baba-plugin-card .preview-box img,
      .baba-plugin-card .preview-box svg {
        max-width: 100%;
        max-height: 100%;
        object-contain: contain;
      }
      .baba-plugin-card .sticker-title {
        font-size: 9px;
        color: #94A3B8;
        text-align: center;
        width: 100%;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
        margin-top: 2px;
      }
      .baba-plugin-card .gif-badge {
        position: absolute;
        top: 3px;
        right: 3px;
        font-size: 7px;
        font-weight: 700;
        background: #3B82F6;
        color: #FFFFFF;
        padding: 1px 3px;
        border-radius: 3px;
        line-height: 1;
      }
      .baba-drawer-empty {
        padding: 32px 16px;
        text-align: center;
        color: #64748B;
        font-size: 12px;
      }
      .baba-drawer-loading {
        padding: 32px 16px;
        text-align: center;
        color: #38BDF8;
        font-size: 12px;
      }
      /* Motion paused styles */
      .baba-drawer-root.baba-motion-paused img[src*=".gif"],
      .baba-drawer-root.baba-motion-paused img[src*=".webp"] {
        filter: grayscale(35%) opacity(0.85);
      }
    `;
    document.head.appendChild(style);
  }

  class BabaStickerDrawer {
    constructor(options = {}) {
      this.container = typeof options.container === 'string'
        ? document.querySelector(options.container)
        : options.container;

      if (!this.container) {
        throw new Error('[BabaStickerDrawer] Valid container selector or DOM element required.');
      }

      this.apiBase = (options.apiBase || window.location.origin).replace(/\/+$/, '');
      this.userDid = options.userDid || '';
      this.onSelectSticker = typeof options.onSelectSticker === 'function'
        ? options.onSelectSticker
        : (sticker) => console.log('[BabaStickerDrawer] Sticker selected:', sticker);

      this.currentTab = 'canonical'; // 'canonical', 'user_drawer', 'search'
      this.currentCategory = 'all';
      this.animatedOnly = false;
      this.motionPaused = false;
      this.searchQuery = '';
      this.searchDebounceTimer = null;

      // Data caches
      this.canonicalPack = null;
      this.userPacks = [];
      this.searchResults = [];
      this.isLoading = false;

      injectStyles();
      this.init();
    }

    async init() {
      // Check saved motion preferences
      const savedMotion = localStorage.getItem('baba_motion_paused');
      if (savedMotion !== null) {
        this.motionPaused = savedMotion === 'true';
      } else if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
        this.motionPaused = true;
      }

      this.render();
      await this.loadCanonicalPack();
      if (this.userDid) {
        this.loadUserDrawer();
      }
    }

    async loadCanonicalPack() {
      this.isLoading = true;
      this.updateStickerGrid();
      try {
        const resp = await fetch(`${this.apiBase}/api/v1/packs/canonical/`);
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        this.canonicalPack = await resp.json();
      } catch (err) {
        console.error('[BabaStickerDrawer] Error fetching canonical pack:', err);
        this.canonicalPack = { stickers: [], categories: [] };
      } finally {
        this.isLoading = false;
        this.updateCategoriesBar();
        this.updateStickerGrid();
      }
    }

    async loadUserDrawer() {
      if (!this.userDid) return;
      try {
        const resp = await fetch(`${this.apiBase}/api/v1/users/${encodeURIComponent(this.userDid)}/drawer/`);
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const data = await resp.json();
        this.userPacks = data.packs || [];
      } catch (err) {
        console.error('[BabaStickerDrawer] Error fetching user drawer:', err);
      }
    }

    async executeSearch() {
      this.isLoading = true;
      this.updateStickerGrid();
      try {
        let url = `${this.apiBase}/api/v1/stickers/search/?q=${encodeURIComponent(this.searchQuery)}`;
        if (this.animatedOnly) {
          url += '&animated=true';
        }
        if (this.currentCategory !== 'all') {
          url += `&category=${encodeURIComponent(this.currentCategory)}`;
        }
        const resp = await fetch(url);
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const data = await resp.json();
        this.searchResults = data.results || [];
      } catch (err) {
        console.error('[BabaStickerDrawer] Search failed:', err);
        this.searchResults = [];
      } finally {
        this.isLoading = false;
        this.updateStickerGrid();
      }
    }

    render() {
      this.container.innerHTML = `
        <div class="baba-drawer-root ${this.motionPaused ? 'baba-motion-paused' : ''}">
          <div class="baba-drawer-header">
            <!-- Tabs -->
            <div class="baba-drawer-tabs">
              <button type="button" class="baba-drawer-tab-btn active" data-tab="canonical">
                ⭐ Essentials
              </button>
              ${this.userDid ? `
                <button type="button" class="baba-drawer-tab-btn" data-tab="user_drawer">
                  🗂 My Drawer
                </button>
              ` : ''}
              <button type="button" class="baba-drawer-tab-btn" data-tab="search">
                🔍 Search
              </button>
            </div>

            <!-- Toolbar: Search input, animated filter, motion pause -->
            <div class="baba-drawer-toolbar">
              <input type="text"
                     class="baba-drawer-search-input"
                     placeholder="Search stickers by title or tag..."
                     value="${this.searchQuery}">
              
              <button type="button"
                      class="baba-drawer-filter-btn btn-animated-filter ${this.animatedOnly ? 'active' : ''}"
                      title="Toggle GIF/Animated only">
                <span>GIF</span>
              </button>

              <button type="button"
                      class="baba-drawer-filter-btn btn-motion-toggle ${this.motionPaused ? 'active' : ''}"
                      title="${this.motionPaused ? 'Resume animations' : 'Pause animations'}">
                <span>${this.motionPaused ? '▶' : '⏸'}</span>
              </button>
            </div>

            <!-- Category Pills Bar -->
            <div class="baba-drawer-categories" id="baba-categories-container">
              <span class="baba-category-pill active" data-category="all">All</span>
            </div>
          </div>

          <!-- Sticker Display Body -->
          <div class="baba-drawer-body">
            <div class="baba-drawer-grid" id="baba-grid-container"></div>
          </div>
        </div>
      `;

      this.bindEvents();
    }

    bindEvents() {
      const rootEl = this.container.querySelector('.baba-drawer-root');

      // Tab switching
      const tabBtns = rootEl.querySelectorAll('.baba-drawer-tab-btn');
      tabBtns.forEach((btn) => {
        btn.addEventListener('click', () => {
          tabBtns.forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          this.currentTab = btn.getAttribute('data-tab');
          this.currentCategory = 'all';
          this.updateCategoriesBar();
          if (this.currentTab === 'search') {
            this.executeSearch();
          } else {
            this.updateStickerGrid();
          }
        });
      });

      // Search input with debounce
      const searchInput = rootEl.querySelector('.baba-drawer-search-input');
      searchInput.addEventListener('input', (e) => {
        this.searchQuery = e.target.value.trim();
        clearTimeout(this.searchDebounceTimer);
        this.searchDebounceTimer = setTimeout(() => {
          if (this.searchQuery) {
            // Automatically switch to search tab if typing
            this.currentTab = 'search';
            tabBtns.forEach(b => b.classList.toggle('active', b.getAttribute('data-tab') === 'search'));
            this.executeSearch();
          } else if (this.currentTab === 'search') {
            this.executeSearch();
          } else {
            this.updateStickerGrid();
          }
        }, 250);
      });

      // Animated-only toggle
      const animBtn = rootEl.querySelector('.btn-animated-filter');
      animBtn.addEventListener('click', () => {
        this.animatedOnly = !this.animatedOnly;
        animBtn.classList.toggle('active', this.animatedOnly);
        if (this.currentTab === 'search' || this.searchQuery) {
          this.executeSearch();
        } else {
          this.updateStickerGrid();
        }
      });

      // Motion pause toggle
      const motionBtn = rootEl.querySelector('.btn-motion-toggle');
      motionBtn.addEventListener('click', () => {
        this.motionPaused = !this.motionPaused;
        rootEl.classList.toggle('baba-motion-paused', this.motionPaused);
        motionBtn.classList.toggle('active', this.motionPaused);
        motionBtn.innerHTML = `<span>${this.motionPaused ? '▶' : '⏸'}</span>`;
        motionBtn.setAttribute('title', this.motionPaused ? 'Resume animations' : 'Pause animations');
        localStorage.setItem('baba_motion_paused', this.motionPaused ? 'true' : 'false');
      });
    }

    updateCategoriesBar() {
      const catContainer = this.container.querySelector('#baba-categories-container');
      if (!catContainer) return;

      let categories = new Set();

      if (this.currentTab === 'canonical' && this.canonicalPack) {
        (this.canonicalPack.categories || []).forEach(c => categories.add(c));
      } else if (this.currentTab === 'user_drawer') {
        this.userPacks.forEach(pack => {
          (pack.categories || []).forEach(c => categories.add(c));
        });
      }

      catContainer.innerHTML = `
        <span class="baba-category-pill ${this.currentCategory === 'all' ? 'active' : ''}" data-category="all">All</span>
        ${Array.from(categories).map(cat => `
          <span class="baba-category-pill ${this.currentCategory === cat ? 'active' : ''}" data-category="${cat}">
            ${cat}
          </span>
        `).join('')}
      `;

      // Bind category click handlers
      catContainer.querySelectorAll('.baba-category-pill').forEach(pill => {
        pill.addEventListener('click', () => {
          catContainer.querySelectorAll('.baba-category-pill').forEach(p => p.classList.remove('active'));
          pill.classList.add('active');
          this.currentCategory = pill.getAttribute('data-category');
          if (this.currentTab === 'search') {
            this.executeSearch();
          } else {
            this.updateStickerGrid();
          }
        });
      });
    }

    updateStickerGrid() {
      const grid = this.container.querySelector('#baba-grid-container');
      if (!grid) return;

      if (this.isLoading) {
        grid.innerHTML = '<div class="baba-drawer-loading col-span-full">Loading stickers from vault...</div>';
        return;
      }

      let stickers = [];

      if (this.currentTab === 'canonical') {
        stickers = this.canonicalPack ? (this.canonicalPack.stickers || []) : [];
      } else if (this.currentTab === 'user_drawer') {
        stickers = [];
        this.userPacks.forEach(p => {
          (p.stickers || []).forEach(s => stickers.push(s));
        });
      } else if (this.currentTab === 'search') {
        stickers = this.searchResults;
      }

      // Filter by category
      if (this.currentCategory !== 'all' && this.currentTab !== 'search') {
        stickers = stickers.filter(s => (s.category || '').toLowerCase() === this.currentCategory.toLowerCase());
      }

      // Filter by animation state if selected
      if (this.animatedOnly && this.currentTab !== 'search') {
        stickers = stickers.filter(s => !!s.is_animated);
      }

      // Filter by inline search if not in search tab
      if (this.searchQuery && this.currentTab !== 'search') {
        const q = this.searchQuery.toLowerCase();
        stickers = stickers.filter(s =>
          (s.title || '').toLowerCase().includes(q) ||
          (s.category || '').toLowerCase().includes(q)
        );
      }

      if (stickers.length === 0) {
        grid.innerHTML = '<div class="baba-drawer-empty col-span-full">No stickers found</div>';
        return;
      }

      grid.innerHTML = stickers.map(s => {
        const isGif = !!s.is_animated;
        const fpsLabel = s.fps ? `${Math.round(s.fps)} FPS` : 'GIF';
        return `
          <div class="baba-plugin-card" data-sticker-id="${s.id}" title="${s.title}">
            ${isGif ? `<span class="gif-badge">${fpsLabel}</span>` : ''}
            <div class="preview-box">
              ${s.fallback_svg_data
                ? s.fallback_svg_data
                : `<img src="${s.blossom_url || s.url || s.src}" alt="${s.title}" loading="lazy">`
              }
            </div>
            <span class="sticker-title">${s.title}</span>
          </div>
        `;
      }).join('');

      // Bind selection handlers
      grid.querySelectorAll('.baba-plugin-card').forEach(card => {
        card.addEventListener('click', () => {
          const stickerId = card.getAttribute('data-sticker-id');
          const stickerObj = stickers.find(s => String(s.id) === stickerId);
          if (stickerObj) {
            // Visual feedback pulse
            card.style.transform = 'scale(0.92)';
            setTimeout(() => { card.style.transform = ''; }, 150);

            // Construct standard ecosystem payload
            const payload = {
              id: stickerObj.id,
              title: stickerObj.title,
              name: stickerObj.title,
              sha256: stickerObj.sha256,
              src: stickerObj.blossom_url || stickerObj.url || stickerObj.src,
              blossom_url: stickerObj.blossom_url || stickerObj.url || stickerObj.src,
              fallback_svg_data: stickerObj.fallback_svg_data || stickerObj.fallback_svg || '',
              mime_type: stickerObj.mime_type || 'image/png',
              is_animated: !!stickerObj.is_animated,
              frame_count: stickerObj.frame_count || 1,
              fps: stickerObj.fps || 0.0,
              width: stickerObj.width || 128,
              height: stickerObj.height || 128,
            };

            this.onSelectSticker(payload);
          }
        });
      });
    }

    destroy() {
      if (this.container) {
        this.container.innerHTML = '';
      }
    }
  }

  return BabaStickerDrawer;
});
