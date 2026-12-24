/**
 * Toast notification system for PracticeRelay
 */

const TOAST_DURATION = 4000;
const toastQueue = [];
let activeToasts = 0;
const MAX_TOASTS = 3;

/**
 * Show a toast notification
 * @param {string} type - Type: 'success', 'error', 'warning', 'info'
 * @param {string} message - Message to display
 * @param {Object} options - Additional options
 */
export function showToast(type, message, options = {}) {
  const { duration = TOAST_DURATION, action = null } = options;

  if (activeToasts >= MAX_TOASTS) {
    toastQueue.push({ type, message, options });
    return;
  }

  createToast(type, message, duration, action);
}

/**
 * Create and display a toast
 */
function createToast(type, message, duration, action) {
  const container = document.getElementById('toast-container');
  if (!container) return;

  activeToasts++;

  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.setAttribute('role', 'alert');
  toast.setAttribute('aria-live', 'polite');

  const icons = {
    success: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
      <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>
      <polyline points="22 4 12 14.01 9 11.01"/>
    </svg>`,
    error: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
      <circle cx="12" cy="12" r="10"/>
      <line x1="15" y1="9" x2="9" y2="15"/>
      <line x1="9" y1="9" x2="15" y2="15"/>
    </svg>`,
    warning: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
      <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>
      <line x1="12" y1="9" x2="12" y2="13"/>
      <line x1="12" y1="17" x2="12.01" y2="17"/>
    </svg>`,
    info: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
      <circle cx="12" cy="12" r="10"/>
      <line x1="12" y1="16" x2="12" y2="12"/>
      <line x1="12" y1="8" x2="12.01" y2="8"/>
    </svg>`
  };

  toast.innerHTML = `
    <div class="toast-icon">${icons[type] || icons.info}</div>
    <div class="toast-content">
      <span class="toast-message">${escapeHtml(message)}</span>
      ${action ? `<button class="toast-action">${action.label}</button>` : ''}
    </div>
    <button class="toast-close" aria-label="Dismiss notification">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <line x1="18" y1="6" x2="6" y2="18"/>
        <line x1="6" y1="6" x2="18" y2="18"/>
      </svg>
    </button>
  `;

  // Handle action click
  if (action) {
    toast.querySelector('.toast-action').addEventListener('click', () => {
      action.onClick?.();
      removeToast(toast);
    });
  }

  // Handle close click
  toast.querySelector('.toast-close').addEventListener('click', () => {
    removeToast(toast);
  });

  container.appendChild(toast);

  // Trigger animation
  requestAnimationFrame(() => {
    toast.classList.add('toast-show');
  });

  // Auto remove after duration
  if (duration > 0) {
    setTimeout(() => {
      removeToast(toast);
    }, duration);
  }
}

/**
 * Remove a toast
 */
function removeToast(toast) {
  if (!toast || toast.classList.contains('toast-removing')) return;

  toast.classList.add('toast-removing');
  toast.classList.remove('toast-show');

  setTimeout(() => {
    toast.remove();
    activeToasts--;

    // Process queue
    if (toastQueue.length > 0 && activeToasts < MAX_TOASTS) {
      const next = toastQueue.shift();
      createToast(next.type, next.message, next.options.duration || TOAST_DURATION, next.options.action);
    }
  }, 300);
}

/**
 * Clear all toasts
 */
export function clearToasts() {
  const container = document.getElementById('toast-container');
  if (!container) return;

  container.querySelectorAll('.toast').forEach(toast => {
    removeToast(toast);
  });
  toastQueue.length = 0;
}

/**
 * Escape HTML to prevent XSS
 */
function escapeHtml(text) {
  if (!text) return '';
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

export default { showToast, clearToasts };
