/**
 * Simple state management for PracticeRelay
 * Uses a pub/sub pattern for reactive updates
 */

import { api } from './api.js';

class Store {
  constructor() {
    this.state = {
      // Current page/route
      currentPage: 'overview',
      currentAccountId: null,

      // Data
      today: null,
      accounts: [],
      currentAccount: null,
      currentBrief: null,
      currentInsight: null,

      // Follow-ups (open items from the API)
      followups: [],
      appToday: null,
      status: null,

      // UI state
      isLoading: false,
      error: null,
      searchQuery: '',

      // Filters
      accountStatusFilter: '',
      accountSortBy: 'silence'
    };

    this.listeners = new Map();
  }

  /**
   * Get current state
   */
  getState() {
    return { ...this.state };
  }

  /**
   * Update state and notify listeners
   */
  setState(updates) {
    const prevState = { ...this.state };
    this.state = { ...this.state, ...updates };

    // Notify listeners for changed keys
    for (const key of Object.keys(updates)) {
      if (this.listeners.has(key)) {
        for (const callback of this.listeners.get(key)) {
          callback(this.state[key], prevState[key]);
        }
      }
    }

    // Always notify global listeners
    if (this.listeners.has('*')) {
      for (const callback of this.listeners.get('*')) {
        callback(this.state, prevState);
      }
    }
  }

  /**
   * Subscribe to state changes
   */
  subscribe(key, callback) {
    if (!this.listeners.has(key)) {
      this.listeners.set(key, new Set());
    }
    this.listeners.get(key).add(callback);

    // Return unsubscribe function
    return () => {
      this.listeners.get(key).delete(callback);
    };
  }

  /**
   * Load runtime status. The app reasons about a configurable "today", so the UI must
   * use it instead of the browser clock (otherwise new entries look like future dates).
   */
  async loadStatus() {
    try {
      const st = await api.getStatus();
      this.setState({ appToday: st.today, status: st });
    } catch (e) {
      console.warn('Failed to load status:', e);
    }
  }

  /**
   * The app's "today" as a Date and as YYYY-MM-DD
   */
  getToday() {
    return this.state.appToday ? new Date(this.state.appToday + 'T00:00:00') : new Date();
  }

  getTodayISO() {
    return this.state.appToday || new Date().toISOString().split('T')[0];
  }

  /**
   * Load follow-ups (open-item signals) from the API
   */
  async loadFollowups() {
    try {
      const items = await api.getFollowups();
      this.setState({
        followups: items.map(i => ({
          id: i.id,
          title: i.description,
          notes: i.account_name,
          accountId: i.account_id,
          dueDate: i.due_date,
          completed: i.status === 'done',
          source: i.origin === 'ai' ? 'ai' : 'manual',
          createdAt: i.due_date || ''
        }))
      });
    } catch (e) {
      console.warn('Failed to load follow-ups:', e);
    }
  }

  /**
   * Add a follow-up to an account (creates an open item the owner owes)
   */
  async addFollowup({ accountId, title, dueDate }) {
    await api.addSignal(accountId, {
      kind: 'open_item',
      side: 'us',
      description: title,
      due_date: dueDate || null
    });
    await this.loadFollowups();
  }

  /**
   * Mark a follow-up done / open again
   */
  async setFollowupCompleted(id, completed) {
    await api.updateSignalStatus(id, completed ? 'done' : 'accepted');
    await this.loadFollowups();
  }

  /**
   * Remove a follow-up (rejects the signal; the audit trail stays)
   */
  async deleteFollowup(id) {
    await api.updateSignalStatus(id, 'rejected');
    await this.loadFollowups();
  }

  /**
   * Get follow-ups grouped by status
   */
  getGroupedFollowups() {
    const todayStr = this.getTodayISO();

    const groups = {
      overdue: [],
      today: [],
      upcoming: [],
      completed: []
    };

    for (const followup of this.state.followups) {
      if (followup.completed) {
        groups.completed.push(followup);
      } else if (!followup.dueDate) {
        groups.upcoming.push(followup);
      } else if (followup.dueDate < todayStr) {
        groups.overdue.push(followup);
      } else if (followup.dueDate === todayStr) {
        groups.today.push(followup);
      } else {
        groups.upcoming.push(followup);
      }
    }

    // Sort each group
    groups.overdue.sort((a, b) => a.dueDate?.localeCompare(b.dueDate) || 0);
    groups.today.sort((a, b) => a.createdAt.localeCompare(b.createdAt));
    groups.upcoming.sort((a, b) => a.dueDate?.localeCompare(b.dueDate) || 0);
    groups.completed.sort((a, b) => b.completedAt?.localeCompare(a.completedAt) || 0);

    return groups;
  }

  /**
   * Get counts for dashboard
   */
  getCounts() {
    const { today, accounts, followups } = this.state;

    if (!today && !accounts.length) {
      return {
        total: 0,
        prospects: 0,
        customers: 0,
        needsAttention: 0
      };
    }

    // If we have today data, use it
    if (today) {
      const allAccounts = [
        ...(today.needs_action || []),
        ...(today.on_hold || []),
        ...(today.all_good || []),
        ...(today.handled || [])
      ];

      return {
        total: allAccounts.length,
        prospects: allAccounts.filter(a => a.status === 'prospect').length,
        customers: allAccounts.filter(a => a.status === 'customer').length,
        needsAttention: today.needs_action?.length || 0
      };
    }

    // Fallback to accounts list
    return {
      total: accounts.length,
      prospects: accounts.filter(a => a.status === 'prospect').length,
      customers: accounts.filter(a => a.status === 'customer').length,
      needsAttention: 0
    };
  }

  /**
   * Get pending follow-up count for badge
   */
  getPendingFollowupCount() {
    const groups = this.getGroupedFollowups();
    return groups.overdue.length + groups.today.length;
  }
}

// Export singleton instance
export const store = new Store();
export default store;
