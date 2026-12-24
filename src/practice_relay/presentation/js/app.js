/**
 * Main application entry point for PracticeRelay SPA
 */

import { store } from './state.js';
import { parseHash, navigate, debounce } from './utils.js';
import { renderDashboard } from './dashboard.js';
import { renderAccounts } from './accounts.js';
import { renderAccountDetail } from './account-detail.js';
import { renderFollowups, updateFollowupBadge } from './followups.js';
import { renderActivity } from './activity.js';
import { showToast } from './notifications.js';
import { openInteractionModal, openFollowupModal } from './modals.js';

// Current route state
let currentPage = null;

/**
 * Initialize the application
 */
async function init() {
  await store.loadStatus();
  // Setup mobile navigation
  setupMobileNav();

  // Setup global search
  setupGlobalSearch();

  // Setup add interaction button
  setupAddInteraction();

  // Setup modal close handlers
  setupModalHandlers();

  // Initial route
  handleRoute();

  // Listen for browser back/forward navigation
  window.addEventListener('popstate', handleRoute);

  // Intercept clicks on internal links for SPA navigation
  document.addEventListener('click', (e) => {
    const link = e.target.closest('a[href]');
    if (link && link.href.startsWith(window.location.origin) && !link.href.includes('/api/')) {
      const path = link.getAttribute('href');
      // Only intercept internal non-hash links
      if (path && !path.startsWith('#') && !path.startsWith('mailto:') && !path.startsWith('http')) {
        e.preventDefault();
        navigate(path);
      }
    }
  });

  // Update follow-up badge and desk once the open items have loaded
  store.loadFollowups();

  // Subscribe to follow-up changes
  store.subscribe('followups', () => {
    updateFollowupBadge();
    updateFollowupDesk();
  });

  console.log('PracticeRelay initialized');
}

/**
 * Update follow-up desk card in sidebar
 */
function updateFollowupDesk() {
  const deskCount = document.getElementById('followup-desk-count');
  const followups = store.getState().followups || [];
  const pendingCount = followups.filter(f => !f.completed).length;

  if (deskCount) {
    deskCount.textContent = `${pendingCount} task${pendingCount !== 1 ? 's' : ''} pending`;
  }
}

/**
 * Handle route changes
 */
async function handleRoute() {
  const { page, id, params } = parseHash();
  const mainContent = document.getElementById('main-content');

  if (!mainContent) return;

  // Update active nav link
  updateActiveNavLink(page);

  // Show loading state
  mainContent.innerHTML = '<div class="loading"><div class="spinner"></div></div>';

  // Update page header
  updatePageHeader(page, id);

  // Sync global search with URL query
  syncGlobalSearch(params.get('q') || '');

  // Store current page
  currentPage = page;
  store.setState({ currentPage, currentAccountId: id || null });

  // Route to appropriate page
  try {
    switch (page) {
      case 'overview':
      case '':
        await renderDashboard(mainContent);
        break;

      case 'accounts':
        if (id) {
          await renderAccountDetail(mainContent, id);
        } else {
          const filters = {
            status: params.get('status') || '',
            q: params.get('q') || '',
            sort: params.get('sort') || 'silence'
          };
          await renderAccounts(mainContent, filters);
        }
        break;

      case 'followups':
        renderFollowups(mainContent);
        break;

      case 'activity':
        await renderActivity(mainContent);
        break;

      default:
        mainContent.innerHTML = `
          <div class="page">
            <div class="empty-state">
              <h3 class="empty-state-title">Page not found</h3>
              <p class="empty-state-description">The page you're looking for doesn't exist.</p>
              <a href="/" class="btn btn-primary">Go to Overview</a>
            </div>
          </div>
        `;
    }
  } catch (error) {
    console.error('Route error:', error);
    mainContent.innerHTML = `
      <div class="page">
        <div class="empty-state">
          <h3 class="empty-state-title">Something went wrong</h3>
          <p class="empty-state-description">${error.message || 'Please try again.'}</p>
          <button class="btn btn-primary" onclick="location.reload()">Reload</button>
        </div>
      </div>
    `;
  }

  // Close mobile nav on route change
  closeMobileNav();
}

/**
 * Update active navigation link
 */
function updateActiveNavLink(page) {
  document.querySelectorAll('.nav-link').forEach(link => {
    const linkPage = link.dataset.page;
    if (linkPage === page || (page === '' && linkPage === 'overview')) {
      link.classList.add('active');
    } else {
      link.classList.remove('active');
    }
  });
}

/**
 * Update page header (title and subtitle)
 */
function updatePageHeader(page, id) {
  const titleEl = document.getElementById('page-title');
  const subtitleEl = document.getElementById('page-subtitle');
  if (!titleEl || !subtitleEl) return;

  const pageInfo = {
    '': { title: 'Overview', subtitle: 'Your relationship snapshot' },
    'overview': { title: 'Overview', subtitle: 'Your relationship snapshot' },
    'accounts': { title: 'Accounts', subtitle: 'Manage your relationships' },
    'followups': { title: 'Follow-ups', subtitle: 'Stay on top of your tasks' },
    'activity': { title: 'Activity', subtitle: 'Recent interactions' }
  };

  if (page === 'accounts' && id) {
    const account = store.getState().currentAccount;
    const name = account?.name || 'Loading...';
    titleEl.textContent = name;
    subtitleEl.textContent = 'Account details';
  } else {
    const info = pageInfo[page] || { title: page, subtitle: '' };
    titleEl.textContent = info.title;
    subtitleEl.textContent = info.subtitle;
  }
}

/**
 * Setup mobile navigation
 */
function setupMobileNav() {
  const toggle = document.getElementById('mobile-nav-toggle');
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebar-overlay');

  toggle?.addEventListener('click', () => {
    sidebar?.classList.toggle('open');
    overlay?.classList.toggle('show');
    document.body.classList.toggle('nav-open');
  });

  overlay?.addEventListener('click', closeMobileNav);
}

/**
 * Close mobile navigation
 */
function closeMobileNav() {
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebar-overlay');
  sidebar?.classList.remove('open');
  overlay?.classList.remove('show');
  document.body.classList.remove('nav-open');
}

/**
 * Sync global search input with a query value
 */
function syncGlobalSearch(query) {
  const globalSearch = document.getElementById('global-search');
  if (globalSearch && globalSearch.value !== query) {
    globalSearch.value = query;
  }
}

/**
 * Setup global search
 */
function setupGlobalSearch() {
  const searchInput = document.getElementById('global-search');

  const performSearch = debounce(async (query) => {
    // Navigate if query is long enough, or clear if empty
    if (query.length >= 2) {
      navigate(`/accounts?q=${encodeURIComponent(query)}`);
    } else if (query.length === 0) {
      // If on accounts page, clear the search
      const { page } = parseHash();
      if (page === 'accounts') {
        navigate('/accounts');
      }
    }
  }, 300);

  searchInput?.addEventListener('input', (e) => {
    performSearch(e.target.value);
  });

  searchInput?.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      const query = e.target.value.trim();
      navigate(`/accounts${query ? '?q=' + encodeURIComponent(query) : ''}`);
    }
  });
}

/**
 * Setup add interaction button
 */
function setupAddInteraction() {
  const btn = document.getElementById('add-interaction-btn');

  btn?.addEventListener('click', () => {
    const { currentAccountId, currentPage } = store.getState();

    if (currentAccountId && currentPage === 'accounts') {
      // We're on an account detail page, open modal directly
      openInteractionModal(currentAccountId);
    } else {
      // Navigate to accounts page to select an account
      showToast('info', 'Select an account to log an interaction');
      navigate('/accounts');
    }
  });
}

/**
 * Setup modal close handlers
 */
function setupModalHandlers() {
  const backdrop = document.getElementById('modal-backdrop');
  const closeBtn = document.getElementById('modal-close');

  const closeModal = () => {
    backdrop?.classList.remove('show');
  };

  closeBtn?.addEventListener('click', closeModal);

  backdrop?.addEventListener('click', (e) => {
    if (e.target === backdrop) {
      closeModal();
    }
  });

  // Close on escape key
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && backdrop?.classList.contains('show')) {
      closeModal();
    }
  });
}

// Initialize when DOM is ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', init);
} else {
  init();
}

// Export for debugging
window.practiceRelay = {
  store,
  navigate,
  showToast
};
