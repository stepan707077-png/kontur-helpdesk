/**
 * Контур — Дашборд: графики Chart.js
 */

(function() {
    'use strict';

    let statusChart = null;
    let priorityChart = null;
    let categoryChart = null;

    document.addEventListener('DOMContentLoaded', () => {
        if (typeof statsData === 'undefined') return;
        initCharts();
    });

    function initCharts() {
        const commonOptions = {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        usePointStyle: true,
                        padding: 16,
                        font: { size: 12, family: 'Inter' },
                        color: getComputedStyle(document.documentElement).getPropertyValue('--color-text-secondary').trim()
                    }
                },
                tooltip: {
                    backgroundColor: getComputedStyle(document.documentElement).getPropertyValue('--color-bg-card').trim(),
                    titleColor: getComputedStyle(document.documentElement).getPropertyValue('--color-text').trim(),
                    bodyColor: getComputedStyle(document.documentElement).getPropertyValue('--color-text-secondary').trim(),
                    borderColor: getComputedStyle(document.documentElement).getPropertyValue('--color-border').trim(),
                    borderWidth: 1,
                    padding: 12,
                    cornerRadius: 8,
                    displayColors: true
                }
            }
        };

        // Status Chart (Doughnut)
        const statusCtx = document.getElementById('statusChart');
        if (statusCtx) {
            const statusData = statsData.by_status || {};
            const statusLabelsMap = statusLabels || {};

            const labels = Object.keys(statusData).map(k => statusLabelsMap[k] || k);
            const values = Object.values(statusData);
            const colors = Object.keys(statusData).map(k => getStatusColor(k));

            statusChart = new Chart(statusCtx, {
                type: 'doughnut',
                data: {
                    labels,
                    datasets: [{
                        data: values,
                        backgroundColor: colors,
                        borderWidth: 0,
                        hoverOffset: 8
                    }]
                },
                options: {
                    ...commonOptions,
                    cutout: '70%',
                    plugins: {
                        ...commonOptions.plugins,
                        legend: {
                            ...commonOptions.plugins.legend,
                            position: 'right'
                        }
                    }
                }
            });
        }

        // Priority Chart (Bar)
        const priorityCtx = document.getElementById('priorityChart');
        if (priorityCtx) {
            const priorityData = statsData.by_priority || {};
            const priorityLabelsMap = priorityLabels || {};

            const priorityOrder = ['critical', 'high', 'medium', 'low'];
            const labels = priorityOrder.map(k => priorityLabelsMap[k] || k);
            const values = priorityOrder.map(k => priorityData[k] || 0);
            const colors = priorityOrder.map(k => getPriorityColor(k));

            priorityChart = new Chart(priorityCtx, {
                type: 'bar',
                data: {
                    labels,
                    datasets: [{
                        label: 'Количество заявок',
                        data: values,
                        backgroundColor: colors,
                        borderRadius: 6,
                        maxBarThickness: 40
                    }]
                },
                options: {
                    ...commonOptions,
                    indexAxis: 'y',
                    plugins: {
                        ...commonOptions.plugins,
                        legend: { display: false }
                    },
                    scales: {
                        x: {
                            grid: { color: getComputedStyle(document.documentElement).getPropertyValue('--color-border').trim() },
                            ticks: { color: getComputedStyle(document.documentElement).getPropertyValue('--color-text-secondary').trim(), font: { size: 11 } },
                            beginAtZero: true
                        },
                        y: {
                            grid: { display: false },
                            ticks: { color: getComputedStyle(document.documentElement).getPropertyValue('--color-text-secondary').trim(), font: { size: 11 } }
                        }
                    }
                }
            });
        }

        // Category Chart (Horizontal Bar)
        const categoryCtx = document.getElementById('categoryChart');
        if (categoryCtx) {
            const categoryData = statsData.by_category || {};

            // Sort by value descending, take top 8
            const sorted = Object.entries(categoryData)
                .sort((a, b) => b[1] - a[1])
                .slice(0, 8);

            const labels = sorted.map(([k]) => k);
            const values = sorted.map(([, v]) => v);
            const colors = labels.map((_, i) => `hsl(${220 + i * 25}, 60%, 55%)`);

            categoryChart = new Chart(categoryCtx, {
                type: 'bar',
                data: {
                    labels,
                    datasets: [{
                        label: 'Заявок',
                        data: values,
                        backgroundColor: colors,
                        borderRadius: 6,
                        maxBarThickness: 36
                    }]
                },
                options: {
                    ...commonOptions,
                    indexAxis: 'y',
                    plugins: {
                        ...commonOptions.plugins,
                        legend: { display: false }
                    },
                    scales: {
                        x: {
                            grid: { color: getComputedStyle(document.documentElement).getPropertyValue('--color-border').trim() },
                            ticks: { color: getComputedStyle(document.documentElement).getPropertyValue('--color-text-secondary').trim(), font: { size: 11 } },
                            beginAtZero: true
                        },
                        y: {
                            grid: { display: false },
                            ticks: { color: getComputedStyle(document.documentElement).getPropertyValue('--color-text-secondary').trim(), font: { size: 11 } }
                        }
                    }
                }
            });
        }
    }

    function getStatusColor(status) {
        const colors = {
            new: '#06b6d4',
            in_progress: '#2563eb',
            waiting: '#f59e0b',
            resolved: '#16a34a',
            closed: '#94a3b8'
        };
        return colors[status] || '#64748b';
    }

    function getPriorityColor(priority) {
        const colors = {
            critical: '#dc2626',
            high: '#f59e0b',
            medium: '#06b6d4',
            low: '#94a3b8'
        };
        return colors[priority] || '#64748b';
    }

    // Theme change handler
    const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
    mediaQuery.addEventListener('change', () => {
        if (statusChart) statusChart.destroy();
        if (priorityChart) priorityChart.destroy();
        if (categoryChart) categoryChart.destroy();
        initCharts();
    });
})();
