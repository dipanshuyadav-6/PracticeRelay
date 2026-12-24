/**
 * Utility functions for PracticeRelay
 */

/**
 * Format a date for display
 */
export function formatDate(dateStr, options = {}) {
  if (!dateStr) return '—';

  const date = new Date(dateStr);
  const { relative = false, includeYear = false } = options;

  if (relative) {
    const now = new Date();
    const diffDays = Math.floor((now - date) / (1000 * 60 * 60 * 24));

    if (diffDays === 0) return 'Today';
    if (diffDays === 1) return 'Yesterday';
    if (diffDays < 7) return `${diffDays} days ago`;
  }

  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const day = date.getDate();
  const month = months[date.getMonth()];
  const year = date.getFullYear();

  return includeYear ? `${day} ${month} ${year}` : `${day} ${month}`;
}

/**
 * Calculate days since a date
 */
export function daysSince(dateStr, fromDate = null) {
  if (!dateStr) return null;
  const from = fromDate ? new Date(fromDate) : new Date();
  const date = new Date(dateStr);
  return Math.floor((from - date) / (1000 * 60 * 60 * 24));
}

/**
 * Get initials from a name
 */
export function getInitials(name) {
  if (!name) return '?';
  return name
    .split(' ')
    .map(word => word[0])
    .join('')
    .toUpperCase()
    .slice(0, 2);
}

/**
 * Get a consistent color class based on a string (for avatars)
 */
export function getAvatarColor(str) {
  if (!str) return 'avatar-1';
  let hash = 0;
  for (let i = 0; i < str.length; i++) {
    hash = str.charCodeAt(i) + ((hash << 5) - hash);
  }
  const colorNum = Math.abs(hash % 6) + 1;
  return `avatar-${colorNum}`;
}

/**
 * Truncate text with ellipsis
 */
export function truncate(text, maxLength = 100) {
  if (!text || text.length <= maxLength) return text;
  return text.substring(0, maxLength).trim() + '...';
}

/**
 * Escape HTML to prevent XSS
 */
export function escapeHtml(text) {
  if (!text) return '';
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

/**
 * Debounce function
 */
export function debounce(func, wait) {
  let timeout;
  return function executedFunction(...args) {
    const later = () => {
      clearTimeout(timeout);
      func(...args);
    };
    clearTimeout(timeout);
    timeout = setTimeout(later, wait);
  };
}

/**
 * Generate a unique ID
 */
export function generateId() {
  return 'id_' + Math.random().toString(36).substr(2, 9);
}

/**
 * Parse URL path for routing (HTML5 History API)
 */
export function parseHash() {
  const fullPath = window.location.pathname;
  const queryString = window.location.search.slice(1);
  const params = new URLSearchParams(queryString || '');

  // Remove leading slash and split
  const path = fullPath.startsWith('/') ? fullPath.slice(1) : fullPath;
  const segments = path.split('/').filter(Boolean);

  return {
    path: '/' + path,
    segments,
    params,
    page: segments[0] || 'overview',
    id: segments[1] || null
  };
}

/**
 * Navigate to a route (HTML5 History API)
 */
export function navigate(path) {
  // Ensure path starts with /
  const fullPath = path.startsWith('/') ? path : '/' + path;
  window.history.pushState({}, '', fullPath);
  // Dispatch a custom event so the router can respond
  window.dispatchEvent(new PopStateEvent('popstate'));
}

/**
 * Calculate percentage
 */
export function percentage(value, total) {
  if (!total) return 0;
  return Math.round((value / total) * 100);
}

/**
 * Group items by a key
 */
export function groupBy(items, key) {
  return items.reduce((groups, item) => {
    const value = typeof key === 'function' ? key(item) : item[key];
    (groups[value] = groups[value] || []).push(item);
    return groups;
  }, {});
}

/**
 * Sort items by multiple criteria
 */
export function sortBy(items, ...criteria) {
  return [...items].sort((a, b) => {
    for (const criterion of criteria) {
      const { key, desc = false } = typeof criterion === 'string'
        ? { key: criterion }
        : criterion;

      const aVal = typeof key === 'function' ? key(a) : a[key];
      const bVal = typeof key === 'function' ? key(b) : b[key];

      if (aVal < bVal) return desc ? 1 : -1;
      if (aVal > bVal) return desc ? -1 : 1;
    }
    return 0;
  });
}

/**
 * Create an SVG icon element
 */
export function createIcon(name, size = 20) {
  const icons = {
    email: '<path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/><polyline points="22,6 12,13 2,6"/>',
    call: '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>',
    meeting: '<rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>',
    note: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/>',
    user: '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
    clock: '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    check: '<polyline points="20 6 9 17 4 12"/>',
    x: '<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>',
    plus: '<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>',
    'chevron-right': '<polyline points="9 18 15 12 9 6"/>',
    'alert-circle': '<circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>',
    sparkles: '<path d="m12 3-1.9 5.8a2 2 0 0 1-1.287 1.288L3 12l5.8 1.9a2 2 0 0 1 1.288 1.287L12 21l1.9-5.8a2 2 0 0 1 1.287-1.288L21 12l-5.8-1.9a2 2 0 0 1-1.288-1.287Z"/>',
    pause: '<rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/>'
  };

  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('width', size);
  svg.setAttribute('height', size);
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('fill', 'none');
  svg.setAttribute('stroke', 'currentColor');
  svg.setAttribute('stroke-width', '2');
  svg.setAttribute('stroke-linecap', 'round');
  svg.setAttribute('stroke-linejoin', 'round');
  svg.innerHTML = icons[name] || icons['alert-circle'];

  return svg;
}
