/**
 * StudentPlus Notification & Alert Engine
 * Reusable client-side logic for fetching notifications, managing unread badge counters,
 * dropdown toggling, and mark-as-read operations across all dashboards.
 */

window.StudentPlusNotifications = (function () {
    let unreadCount = 0;
    let notifications = [];

    async function fetchNotifications() {
        try {
            const res = await fetch('/api/notifications', { credentials: 'include' });
            if (!res.ok) return;
            const data = await res.json();
            notifications = data.notifications || [];
            unreadCount = data.unread_count || 0;
            renderBadge();
            renderDropdown();
        } catch (e) {
            console.warn('[NOTIFICATIONS] Failed to fetch:', e);
        }
    }

    function renderBadge() {
        const badge = document.getElementById('notifBadge');
        if (!badge) return;

        if (unreadCount > 0) {
            badge.textContent = unreadCount > 99 ? '99+' : unreadCount;
            badge.classList.remove('hidden');
        } else {
            badge.textContent = '0';
            badge.classList.add('hidden');
        }
    }

    function renderDropdown() {
        const list = document.getElementById('notifList');
        if (!list) return;

        if (notifications.length === 0) {
            list.innerHTML = '<li class="notif-empty">✨ No new notifications</li>';
            return;
        }

        list.innerHTML = notifications.map(n => {
            const isUnread = !n.is_read;
            const typeEmoji = n.type === 'warning' ? '⚠️' : (n.type === 'success' ? '🎉' : 'ℹ️');
            return `
                <li class="notif-item ${isUnread ? 'unread' : ''}" onclick="StudentPlusNotifications.markRead(${n.id})">
                    <div class="notif-item-title">
                        <span>${typeEmoji} ${window.escapeHtml ? window.escapeHtml(n.title) : n.title}</span>
                        ${isUnread ? '<span style="font-size:0.65rem; color:var(--accent-blue); font-weight:700;">NEW</span>' : ''}
                    </div>
                    <div class="notif-item-desc">${window.escapeHtml ? window.escapeHtml(n.message) : n.message}</div>
                    <div class="notif-item-time">${formatTime(n.created_at)}</div>
                </li>
            `;
        }).join('');
    }

    function formatTime(dateStr) {
        if (!dateStr) return '';
        try {
            const d = new Date(dateStr.replace(' ', 'T'));
            return d.toLocaleDateString() + ' ' + d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        } catch (e) {
            return dateStr;
        }
    }

    async function markRead(nid) {
        try {
            await fetch(`/api/notifications/${nid}/read`, {
                method: 'POST',
                credentials: 'include'
            });
            const item = notifications.find(n => n.id === nid);
            if (item && !item.is_read) {
                item.is_read = 1;
                unreadCount = Math.max(0, unreadCount - 1);
                renderBadge();
                renderDropdown();
            }
        } catch (e) {
            console.error(e);
        }
    }

    async function markAllRead() {
        try {
            await fetch('/api/notifications/read-all', {
                method: 'POST',
                credentials: 'include'
            });
            notifications.forEach(n => n.is_read = 1);
            unreadCount = 0;
            renderBadge();
            renderDropdown();
        } catch (e) {
            console.error(e);
        }
    }

    function toggleDropdown() {
        const dd = document.getElementById('notifDropdown');
        if (!dd) return;
        const isShow = dd.classList.contains('show');
        if (isShow) {
            dd.classList.remove('show');
        } else {
            dd.classList.add('show');
            fetchNotifications();
        }
    }

    // Close when clicked outside
    document.addEventListener('click', (e) => {
        const wrapper = document.querySelector('.notif-wrapper');
        const dd = document.getElementById('notifDropdown');
        if (dd && wrapper && !wrapper.contains(e.target)) {
            dd.classList.remove('show');
        }
    });

    // Initialize on DOM ready
    document.addEventListener('DOMContentLoaded', () => {
        fetchNotifications();
        // Poll every 30 seconds for new alerts
        setInterval(fetchNotifications, 30000);
    });

    return {
        fetch: fetchNotifications,
        toggle: toggleDropdown,
        markRead: markRead,
        markAllRead: markAllRead
    };
})();
