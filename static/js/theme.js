/**
 * SkillSwap Neobrutalist Theme Switcher (Zero-Flash + LocalStorage Persistence)
 */
(function() {
    function getStoredTheme() {
        return localStorage.getItem('skillswap-theme') || 
            (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
    }

    function updateThemeUI(theme) {
        var toggleIcon = document.getElementById('themeToggleIcon');
        var toggleBtn = document.getElementById('themeToggleBtn');
        if (!toggleIcon || !toggleBtn) return;

        if (theme === 'dark') {
            toggleIcon.className = 'bi bi-sun-fill text-warning';
            toggleBtn.setAttribute('aria-label', 'Switch to light mode');
            toggleBtn.setAttribute('title', 'Switch to light mode');
        } else {
            toggleIcon.className = 'bi bi-moon-stars-fill';
            toggleBtn.setAttribute('aria-label', 'Switch to dark mode');
            toggleBtn.setAttribute('title', 'Switch to dark mode');
        }
    }

    function initTheme() {
        var currentTheme = document.documentElement.getAttribute('data-theme') || getStoredTheme();
        document.documentElement.setAttribute('data-theme', currentTheme);
        updateThemeUI(currentTheme);

        var toggleBtn = document.getElementById('themeToggleBtn');
        if (toggleBtn) {
            toggleBtn.addEventListener('click', function(e) {
                e.preventDefault();
                var activeTheme = document.documentElement.getAttribute('data-theme') || 'light';
                var nextTheme = activeTheme === 'dark' ? 'light' : 'dark';
                document.documentElement.setAttribute('data-theme', nextTheme);
                localStorage.setItem('skillswap-theme', nextTheme);
                updateThemeUI(nextTheme);
            });
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initTheme);
    } else {
        initTheme();
    }
})();
