/**
 * Контур — Страница заявки: взаимодействие, автообновление
 */

(function() {
    'use strict';

    let autoRefreshInterval = null;
    const REFRESH_INTERVAL = 30000; // 30 секунд

    document.addEventListener('DOMContentLoaded', () => {
        initRequestView();
        startAutoRefresh();
    });

    function initRequestView() {
        // Status form submission
        const statusForm = document.querySelector('form[action*="/status"]');
        if (statusForm) {
            statusForm.addEventListener('submit', handleStatusChange);
        }

        // Assign form submission
        const assignForm = document.querySelector('form[action*="/assign"]');
        if (assignForm) {
            assignForm.addEventListener('submit', handleAssign);
        }

        // Comment form
        const commentForm = document.querySelector('.comment-form');
        if (commentForm) {
            commentForm.addEventListener('submit', handleComment);
        }

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            // Ctrl+Enter в комментарии -> отправить
            if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
                const textarea = document.querySelector('.comment-form textarea');
                if (textarea === document.activeElement) {
                    commentForm?.requestSubmit();
                }
            }
        });

        // Smooth scroll to new comment
        const hash = window.location.hash;
        if (hash && hash.startsWith('#comment-')) {
            const el = document.querySelector(hash);
            if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
    }

    async function handleStatusChange(e) {
        e.preventDefault();
        const form = e.target;
        const submitBtn = form.querySelector('button[type="submit"]');
        const formData = new FormData(form);

        setLoading(submitBtn, true);

        try {
            const response = await fetch(form.action, {
                method: 'POST',
                body: formData,
                credentials: 'same-origin'
            });

            if (response.redirected) {
                window.location.href = response.url;
            } else if (response.ok) {
                showToast('Статус обновлён', 'success');
                setTimeout(() => window.location.reload(), 500);
            } else {
                const error = await response.json().catch(() => ({}));
                showToast(error.message || 'Ошибка при обновлении статуса', 'danger');
            }
        } catch (err) {
            showToast('Ошибка сети', 'danger');
        } finally {
            setLoading(submitBtn, false);
        }
    }

    async function handleAssign(e) {
        e.preventDefault();
        const form = e.target;
        const submitBtn = form.querySelector('button[type="submit"]');
        const formData = new FormData(form);

        setLoading(submitBtn, true);

        try {
            const response = await fetch(form.action, {
                method: 'POST',
                body: formData,
                credentials: 'same-origin'
            });

            if (response.redirected) {
                window.location.href = response.url;
            } else if (response.ok) {
                showToast(formData.get('assignee_id') ? 'Исполнитель назначен' : 'Исполнитель снят', 'success');
                setTimeout(() => window.location.reload(), 500);
            } else {
                showToast('Ошибка при назначении', 'danger');
            }
        } catch (err) {
            showToast('Ошибка сети', 'danger');
        } finally {
            setLoading(submitBtn, false);
        }
    }

    async function handleComment(e) {
        e.preventDefault();
        const form = e.target;
        const submitBtn = form.querySelector('button[type="submit"]');
        const textarea = form.querySelector('textarea[name="content"]');
        const formData = new FormData(form);

        if (!textarea.value.trim()) return;

        setLoading(submitBtn, true);

        try {
            const response = await fetch(form.action, {
                method: 'POST',
                body: formData,
                credentials: 'same-origin'
            });

            if (response.redirected) {
                window.location.href = response.url;
            } else if (response.ok) {
                showToast('Комментарий добавлен', 'success');
                textarea.value = '';
                // Прокрутка к новому комментарию после перезагрузки
                setTimeout(() => window.location.reload(), 500);
            } else {
                showToast('Ошибка при добавлении комментария', 'danger');
            }
        } catch (err) {
            showToast('Ошибка сети', 'danger');
        } finally {
            setLoading(submitBtn, false);
        }
    }

    function startAutoRefresh() {
        // Обновляем только если мы на странице заявки и она не в терминальном статусе
        const statusBadge = document.querySelector('.request-header .badge');
        if (!statusBadge) return;

        const terminalStatuses = ['resolved', 'closed'];
        const currentStatus = statusBadge.classList.contains('badge-resolved') ? 'resolved' :
                              statusBadge.classList.contains('badge-closed') ? 'closed' : null;

        if (terminalStatuses.includes(currentStatus)) return;

        autoRefreshInterval = setInterval(checkForUpdates, REFRESH_INTERVAL);

        // Остановка при уходе со страницы
        window.addEventListener('beforeunload', () => {
            if (autoRefreshInterval) clearInterval(autoRefreshInterval);
        });

        // Остановка при скрытии вкладки
        document.addEventListener('visibilitychange', () => {
            if (document.hidden && autoRefreshInterval) {
                clearInterval(autoRefreshInterval);
                autoRefreshInterval = null;
            } else if (!document.hidden && !autoRefreshInterval) {
                startAutoRefresh();
            }
        });
    }

    async function checkForUpdates() {
        try {
            const response = await fetch(`/api/requests/${requestId}`, {
                credentials: 'same-origin'
            });

            if (!response.ok) return;

            const data = await response.json();

            // Проверяем изменения статуса
            const statusBadge = document.querySelector('.request-header .badge');
            if (statusBadge && data.status !== getCurrentStatus()) {
                showToast(`Статус изменён: ${statusLabels[data.status] || data.status}`, 'info');
                setTimeout(() => window.location.reload(), 1500);
                return;
            }

            // Проверяем новые комментарии
            const commentsList = document.getElementById('commentsList');
            if (commentsList && data.comments && data.comments.length > getCurrentCommentCount()) {
                showToast('Появились новые комментарии', 'info');
                // Можно сделать частичное обновление, но для простоты — полная перезагрузка
                setTimeout(() => window.location.reload(), 1500);
            }
        } catch (err) {
            // Игнорируем ошибки автообновления
            console.debug('Auto-refresh failed:', err);
        }
    }

    function getCurrentStatus() {
        const badge = document.querySelector('.request-header .badge');
        if (!badge) return null;

        if (badge.classList.contains('badge-new')) return 'new';
        if (badge.classList.contains('badge-in_progress')) return 'in_progress';
        if (badge.classList.contains('badge-waiting')) return 'waiting';
        if (badge.classList.contains('badge-resolved')) return 'resolved';
        if (badge.classList.contains('badge-closed')) return 'closed';
        return null;
    }

    function getCurrentCommentCount() {
        return document.querySelectorAll('.comments-list .comment').length;
    }

    function setLoading(btn, loading) {
        if (!btn) return;

        if (loading) {
            btn.disabled = true;
            btn.dataset.originalHtml = btn.innerHTML;
            btn.innerHTML = '<i data-feather="loader" class="spin"></i> Сохранение...';
            feather.replace();
        } else {
            btn.disabled = false;
            if (btn.dataset.originalHtml) {
                btn.innerHTML = btn.dataset.originalHtml;
                feather.replace();
            }
        }
    }

    function showToast(message, type = 'info') {
        if (window.KonturUtils && window.KonturUtils.showToast) {
            window.KonturUtils.showToast(message, type);
        } else {
            // Fallback
            alert(message);
        }
    }

    // Экспорт для тестов
    window.RequestView = {
        handleStatusChange,
        handleAssign,
        handleComment,
        checkForUpdates
    };
})();
