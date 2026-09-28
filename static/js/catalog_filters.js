// static/js/catalog_filters.js - Interactive Category Filter Chips for Curated Volumes
document.addEventListener('DOMContentLoaded', () => {
  const filterButtons = document.querySelectorAll('.cat-filter-btn');
  const volumeCards = document.querySelectorAll('.volume-card');

  if (!filterButtons.length || !volumeCards.length) return;

  filterButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      const selectedTag = (btn.getAttribute('data-tag') || '').toLowerCase();

      // Update active button classes
      filterButtons.forEach(b => {
        b.classList.remove('bg-blue-600', 'text-white', 'shadow-sm', 'active-filter');
        b.classList.add('bg-slate-100', 'text-slate-700', 'dark:bg-slate-800', 'dark:text-slate-300');
      });
      btn.classList.add('bg-blue-600', 'text-white', 'shadow-sm', 'active-filter');
      btn.classList.remove('bg-slate-100', 'text-slate-700', 'dark:bg-slate-800', 'dark:text-slate-300');

      // Filter cards
      volumeCards.forEach(card => {
        const cardTags = (card.getAttribute('data-category-tags') || '').toLowerCase();
        if (selectedTag === 'all' || cardTags.includes(selectedTag)) {
          card.classList.remove('hidden');
        } else {
          card.classList.add('hidden');
        }
      });
    });
  });
});
