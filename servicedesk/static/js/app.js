/**
 * Контур — Основной JavaScript модуль
 * Инициализация UI, сайдбар, флеш-сообщения, утилиты
 */

(function() {
    'use strict';

    // ─── DOM Elements ──────────────────────────────────────────────
    const sidebar = document.getElementById('sidebar');
    const main = document.getElementById('main');
    const sidebarToggle = document.getElementById('sidebarToggle');
    const mobileMenuBtn = document.getElementById('mobileMenuBtn');
    const flashContainer = document.getElementById('flashContainer');

    // ─── Sidebar ───────────────────────────────────────────────────
    function initSidebar() {
        if (!sidebar || !main) return;

        // Mobile menu toggle
        if (mobileMenuBtn) {
            mobileMenuBtn.addEventListener('click', toggleSidebar);
        }

        // Desktop sidebar collapse
        if (sidebarToggle) {
            sidebarToggle.addEventListener('click', collapseSidebar);
        }

        // Close sidebar on outside click (mobile)
        document.addEventListener('click', (e) => {
            if (window.innerWidth <= 768 &&
                sidebar.classList.contains('open') &&
                !sidebar.contains(e.target) &&
                !mobileMenuBtn?.contains(e.target)) {
                closeSidebar();
            }
        });

        // Close sidebar on escape
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && sidebar.classList.contains('open')) {
                closeSidebar();
            }
        });

        // Handle window resize
        window.addEventListener('resize', () => {
            if (window.innerWidth > 768) {
                sidebar.classList.remove('open');
                main.style.marginLeft = '';
            }
        });
    }

    function toggleSidebar() {
        sidebar.classList.toggle('open');
        document.body.style.overflow = sidebar.classList.contains('open') ? 'hidden' : '';
    }

    function closeSidebar() {
        sidebar.classList.remove('open');
        document.body.style.overflow = '';
    }

    function collapseSidebar() {
        if (window.innerWidth <= 768) return;
        document.body.classList.toggle('sidebar-collapsed');
        feather.replace();
    }

    // ─── Flash Messages ────────────────────────────────────────────
    function initFlashMessages() {
        if (!flashContainer) return;

        // Auto-dismiss after 5 seconds
        const flashes = flashContainer.querySelectorAll('.flash');
        flashes.forEach(flash => {
            setTimeout(() => dismissFlash(flash), 5000);

            const closeBtn = flash.querySelector('.flash-close');
            if (closeBtn) {
                closeBtn.addEventListener('click', () => dismissFlash(flash));
            }
        });
    }

    function dismissFlash(flash) {
        flash.style.animation = 'slideIn 0.3s ease reverse';
        setTimeout(() => flash.remove(), 300);
    }

    // ─── Form Enhancements ─────────────────────────────────────────
    function initForms() {
        // Auto-resize textareas
        document.querySelectorAll('textarea[auto-resize]').forEach(textarea => {
            textarea.addEventListener('input', () => {
                textarea.style.height = 'auto';
                textarea.style.height = textarea.scrollHeight + 'px';
            });
        });

        // Confirm on dangerous actions
        document.querySelectorAll('[data-confirm]').forEach(el => {
            el.addEventListener('click', (e) => {
                if (!confirm(el.dataset.confirm)) {
                    e.preventDefault();
                }
            });
        });

        // Loading state on submit
        document.querySelectorAll('form[data-loading]').forEach(form => {
            form.addEventListener('submit', () => {
                const submitBtn = form.querySelector('button[type="submit"]');
                if (submitBtn) {
                    submitBtn.disabled = true;
                    submitBtn.dataset.originalText = submitBtn.innerHTML;
                    submitBtn.innerHTML = '<i data-feather="loader" class="spin"></i> Загрузка...';
                    feather.replace();
                }
            });
        });
    }

    // ─── Table Enhancements ────────────────────────────────────────
    function initTables() {
        // Row click navigation
        document.querySelectorAll('table[data-row-link] tbody tr[data-href]').forEach(row => {
            row.style.cursor = 'pointer';
            row.addEventListener('click', (e) => {
                if (e.target.closest('a, button, .btn')) return;
                window.location.href = row.dataset.href;
            });
        });

        // Sortable tables
        document.querySelectorAll('table[data-sortable] th[data-sort]').forEach(th => {
            th.style.cursor = 'pointer';
            th.addEventListener('click', () => sortTable(th));
        });
    }

    function sortTable(th) {
        const table = th.closest('table');
        const tbody = table.querySelector('tbody');
        const rows = Array.from(tbody.querySelectorAll('tr'));
        const colIndex = Array.from(th.parentNode.children).indexOf(th);
        const isAsc = th.classList.toggle('sort-asc');

        rows.sort((a, b) => {
            const aText = a.children[colIndex]?.textContent.trim() || '';
            const bText = b.children[colIndex]?.textContent.trim() || '';
            return isAsc ? aText.localeCompare(bText, undefined, { numeric: true })
                         : bText.localeCompare(aText, undefined, { numeric: true });
        });

        rows.forEach(row => tbody.appendChild(row));

        // Update header indicators
        table.querySelectorAll('th[data-sort]').forEach(h => {
            h.classList.remove('sort-asc', 'sort-desc');
            if (h === th) h.classList.add(isAsc ? 'sort-asc' : 'sort-desc');
        });
    }

    // ─── Tooltips ──────────────────────────────────────────────────
    function initTooltips() {
        let tooltip = null;

        document.addEventListener('mouseover', (e) => {
            const target = e.target.closest('[data-tooltip]');
            if (!target) return;

            tooltip = document.createElement('div');
            tooltip.className = 'tooltip';
            tooltip.textContent = target.dataset.tooltip;
            document.body.appendChild(tooltip);

            const rect = target.getBoundingClientRect();
            tooltip.style.left = rect.left + rect.width / 2 - tooltip.offsetWidth / 2 + 'px';
            tooltip.style.top = rect.top - tooltip.offsetHeight - 8 + 'px';
            tooltip.style.opacity = '1';
        });

        document.addEventListener('mouseout', (e) => {
            if (tooltip && !e.target.closest('[data-tooltip]')) {
                tooltip.remove();
                tooltip = null;
            }
        });
    }

    // ─── Keyboard Shortcuts ────────────────────────────────────────
    function initKeyboardShortcuts() {
        document.addEventListener('keydown', (e) => {
            // Ctrl/Cmd + K -> Focus search
            if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
                e.preventDefault();
                const search = document.querySelector('input[name="search"], input[type="search"]');
                if (search) search.focus();
            }

            // Escape -> Close modals/dropdowns
            if (e.key === 'Escape') {
                document.querySelectorAll('.modal.open, .dropdown.open').forEach(el => {
                    el.classList.remove('open');
                });
            }
        });
    }

    // ─── API Helpers ───────────────────────────────────────────────
    window.KonturAPI = {
        async get(url, options = {}) {
            return request(url, { ...options, method: 'GET' });
        },

        async post(url, data, options = {}) {
            return request(url, {
                ...options,
                method: 'POST',
                headers: { 'Content-Type': 'application/json', ...options.headers },
                body: JSON.stringify(data)
            });
        },

        async put(url, data, options = {}) {
            return request(url, {
                ...options,
                method: 'PUT',
                headers: { 'Content-Type': 'application/json', ...options.headers },
                body: JSON.stringify(data)
            });
        },

        async delete(url, options = {}) {
            return request(url, { ...options, method: 'DELETE' });
        }
    };

    async function request(url, options) {
        const response = await fetch(url, {
            credentials: 'same-origin',
            ...options
        });

        if (!response.ok) {
            const error = await response.json().catch(() => ({}));
            throw new Error(error.message || `HTTP ${response.status}`);
        }

        const contentType = response.headers.get('content-type');
        if (contentType && contentType.includes('application/json')) {
            return response.json();
        }
        return response.text();
    }

    // ─── Utility Functions ─────────────────────────────────────────
    window.KonturUtils = {
        formatDate(date, options = {}) {
            const defaultOptions = {
                day: '2-digit',
                month: '2-digit',
                year: 'numeric',
                hour: '2-digit',
                minute: '2-digit',
                ...options
            };
            return new Date(date).toLocaleString('ru-RU', defaultOptions);
        },

        formatRelative(date) {
            const now = new Date();
            const then = new Date(date);
            const diff = now - then;

            const minutes = Math.floor(diff / 60000);
            const hours = Math.floor(diff / 3600000);
            const days = Math.floor(diff / 86400000);

            if (minutes < 1) return 'только что';
            if (minutes < 60) return `${minutes} мин. назад`;
            if (hours < 24) return `${hours} ч. назад`;
            if (days < 7) return `${days} дн. назад`;
            return this.formatDate(date, { hour: undefined, minute: undefined });
        },

        debounce(fn, delay) {
            let timeoutId;
            return (...args) => {
                clearTimeout(timeoutId);
                timeoutId = setTimeout(() => fn.apply(this, args), delay);
            };
        },

        escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        },

        showToast(message, type = 'info') {
            if (!flashContainer) return;

            const toast = document.createElement('div');
            toast.className = `flash flash-${type}`;
            toast.innerHTML = `
                <i data-feather="${type === 'success' ? 'check-circle' : type === 'danger' ? 'alert-circle' : type === 'warning' ? 'alert-triangle' : 'info'}"></i>
                <span>${this.escapeHtml(message)}</span>
                <button class="flash-close" aria-label="Закрыть">&times;</button>
            `;

            flashContainer.appendChild(toast);
            feather.replace();

            toast.querySelector('.flash-close').addEventListener('click', () => dismissFlash(toast));
            setTimeout(() => dismissFlash(toast), 5000);
        }
    };

    // ─── Initialization ────────────────────────────────────────────
    document.addEventListener('DOMContentLoaded', () => {
        initSidebar();
        initFlashMessages();
        initForms();
        initTables();
        initTooltips();
        initKeyboardShortcuts();
        feather.replace();

        // Re-init feather icons after dynamic content
        const observer = new MutationObserver(() => feather.replace());
        observer.observe(document.body, { childList: true, subtree: true });
    });

    // Export for manual init if needed
    window.KonturApp = {
        initSidebar,
        initFlashMessages,
        showToast: KonturUtils.showToast
    };
})();
