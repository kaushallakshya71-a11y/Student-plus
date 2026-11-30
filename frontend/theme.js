/**
 * EAWS Universal Theme Engine
 * Manages Light / Dark mode toggling, persistent storage, and Chart.js theme reactivity.
 * Default theme: LIGHT mode.
 */

(function () {
    const STORAGE_KEY = 'eaws_theme_pref';

    // Get current theme from storage or default to 'light'
    function getStoredTheme() {
        return localStorage.getItem(STORAGE_KEY) || 'light';
    }

    // Apply theme to <html> element
    function applyTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        localStorage.setItem(STORAGE_KEY, theme);

        // Update any theme toggle buttons on the page
        document.querySelectorAll('.theme-toggle-btn').forEach(btn => {
            const isDark = theme === 'dark';
            btn.innerHTML = isDark
                ? '<span class="theme-icon">☀️</span><span class="theme-label">Light Mode</span>'
                : '<span class="theme-icon">🌙</span><span class="theme-label">Dark Mode</span>';
            btn.setAttribute('title', isDark ? 'Switch to Light Mode' : 'Switch to Dark Mode');
            btn.setAttribute('aria-label', isDark ? 'Switch to Light Mode' : 'Switch to Dark Mode');
        });

        // Trigger custom event so Chart.js can adapt colors
        window.dispatchEvent(new CustomEvent('eaws-theme-changed', { detail: { theme } }));
    }

    // Initialize theme immediately to prevent flashing
    const currentTheme = getStoredTheme();
    applyTheme(currentTheme);

    // Expose global HTML sanitizer to prevent Cross-Site Scripting (XSS)
    window.escapeHtml = function (str) {
        if (str === null || str === undefined) return '';
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#039;');
    };

    // Expose global toggle function
    window.toggleEAWSTheme = function () {
        const current = document.documentElement.getAttribute('data-theme') || 'light';
        const next = current === 'dark' ? 'light' : 'dark';
        applyTheme(next);
    };


    // Auto-bind toggle buttons on DOM ready
    document.addEventListener('DOMContentLoaded', () => {
        applyTheme(getStoredTheme());
        document.querySelectorAll('.theme-toggle-btn').forEach(btn => {
            btn.addEventListener('click', window.toggleEAWSTheme);
        });
    });
})();
