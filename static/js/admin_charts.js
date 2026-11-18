// ==========================================================================
// REPORTE CIUDADANO - GRÁFICAS DEL PANEL ADMINISTRATIVO (CHART.JS)
// ==========================================================================

function initAdminCharts(statsData) {
    if (!statsData) return;

    // 1. Gráfica de Estados (Doughnut)
    const ctxStatus = document.getElementById('chartStatus');
    if (ctxStatus) {
        new Chart(ctxStatus, {
            type: 'doughnut',
            data: {
                labels: ['Pendientes', 'En proceso', 'Resueltos'],
                datasets: [{
                    data: [
                        statsData.pendientes || 0,
                        statsData.en_proceso || 0,
                        statsData.resueltos || 0
                    ],
                    backgroundColor: [
                        '#F59E0B', // Amarillo / Ámbar (Pendiente)
                        '#0284C7', // Azul institucional (En proceso)
                        '#10B981'  // Verde (Resuelto)
                    ],
                    borderWidth: 2,
                    borderColor: '#FFFFFF'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            font: { family: "'Segoe UI', sans-serif", weight: '600' },
                            padding: 15
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function (context) {
                                const total = (statsData.pendientes || 0) + (statsData.en_proceso || 0) + (statsData.resueltos || 0);
                                const val = context.raw || 0;
                                const pct = total > 0 ? ((val / total) * 100).toFixed(1) : 0;
                                return ` ${context.label}: ${val} (${pct}%)`;
                            }
                        }
                    }
                },
                cutout: '68%'
            }
        });
    }

    // 2. Gráfica de Reportes por Categoría (Barra)
    const ctxCategory = document.getElementById('chartCategories');
    if (ctxCategory && statsData.por_categoria) {
        const catLabels = statsData.por_categoria.map(c => c.nombre);
        const catValues = statsData.por_categoria.map(c => c.cantidad);

        new Chart(ctxCategory, {
            type: 'bar',
            data: {
                labels: catLabels,
                datasets: [{
                    label: 'Reportes registrados',
                    data: catValues,
                    backgroundColor: '#1E3E62',
                    hoverBackgroundColor: '#0284C7',
                    borderRadius: 6,
                    borderSkipped: false
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            precision: 0,
                            font: { family: "'Segoe UI', sans-serif" }
                        },
                        grid: { color: '#E2E8F0' }
                    },
                    x: {
                        ticks: {
                            font: { family: "'Segoe UI', sans-serif" }
                        },
                        grid: { display: false }
                    }
                }
            }
        });
    }
}

