/**
 * Chart.js visualization for RL Digital Twin
 * Fixed with proper initialization and error handling
 */

let charts = {
    performance: null,
    cost: null,
    action: null,
    latencyHistory: [],
    initialized: false
};

// Check if Chart.js is available
function isChartJsAvailable() {
    return typeof Chart !== 'undefined';
}

function initializeCharts() {
    if (!isChartJsAvailable()) {
        console.error('Chart.js not loaded. Please check CDN or include Chart.js');
        setTimeout(initializeCharts, 1000); // Retry in 1 second
        return;
    }
    
    if (charts.initialized) {
        console.log('Charts already initialized');
        return;
    }
    
    console.log('Initializing charts...');
    
    try {
        // Performance Chart (Line Chart)
        const performanceCanvas = document.getElementById('performanceChart');
        if (performanceCanvas) {
            // Destroy existing chart if any
            if (charts.performance instanceof Chart) {
                charts.performance.destroy();
            }
            
            charts.performance = new Chart(performanceCanvas, {
                type: 'line',
                data: {
                    labels: Array.from({length: 20}, (_, i) => `Step ${i + 1}`),
                    datasets: [
                        {
                            label: 'Latency (seconds)',
                            data: Array(20).fill(0),
                            borderColor: '#3b82f6',
                            backgroundColor: 'rgba(59, 130, 246, 0.1)',
                            borderWidth: 2,
                            fill: true,
                            tension: 0.3,
                            pointRadius: 2
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    animation: {
                        duration: 300
                    },
                    plugins: {
                        legend: {
                            display: true,
                            position: 'top'
                        },
                        tooltip: {
                            mode: 'index',
                            intersect: false
                        }
                    },
                    scales: {
                        x: {
                            display: true,
                            title: {
                                display: true,
                                text: 'Time Steps'
                            }
                        },
                        y: {
                            display: true,
                            title: {
                                display: true,
                                text: 'Latency (s)'
                            },
                            beginAtZero: true,
                            suggestedMax: 2.0
                        }
                    }
                }
            });
        }
        
        // Cost Chart (Bar Chart)
        const costCanvas = document.getElementById('costChart');
        if (costCanvas) {
            if (charts.cost instanceof Chart) {
                charts.cost.destroy();
            }
            
            charts.cost = new Chart(costCanvas, {
                type: 'bar',
                data: {
                    labels: ['Step Cost'],
                    datasets: [{
                        label: 'Cost ($)',
                        data: [0],
                        backgroundColor: 'rgba(16, 185, 129, 0.7)',
                        borderColor: '#10b981',
                        borderWidth: 1
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    animation: {
                        duration: 300
                    },
                    plugins: {
                        legend: {
                            display: false
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            title: {
                                display: true,
                                text: 'Cost ($)'
                            }
                        }
                    }
                }
            });
        }
        
        // Action Distribution Chart (Doughnut)
        const actionCanvas = document.getElementById('actionChart');
        if (actionCanvas) {
            if (charts.action instanceof Chart) {
                charts.action.destroy();
            }
            
            charts.action = new Chart(actionCanvas, {
                type: 'doughnut',
                data: {
                    labels: ['Scale Down', 'No Action', 'Scale Up'],
                    datasets: [{
                        data: [1, 1, 1], // Start with equal distribution
                        backgroundColor: [
                            'rgba(239, 68, 68, 0.8)',
                            'rgba(245, 158, 11, 0.8)',
                            'rgba(16, 185, 129, 0.8)'
                        ],
                        borderWidth: 2,
                        hoverOffset: 4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            position: 'right'
                        }
                    },
                    cutout: '60%'
                }
            });
        }
        
        charts.initialized = true;
        console.log('✅ Charts initialized successfully');
        
    } catch (error) {
        console.error('❌ Error initializing charts:', error);
        charts.initialized = false;
    }
}

function updateCharts(data) {
    if (!charts.initialized || !data || typeof data !== 'object') {
        return;
    }
    
    try {
        // Update performance chart with latency data
        if (charts.performance && typeof data.latency === 'number') {
            // Add new latency data
            charts.latencyHistory.push(data.latency);
            
            // Keep only last 50 data points
            if (charts.latencyHistory.length > 50) {
                charts.latencyHistory = charts.latencyHistory.slice(-50);
            }
            
            // Update chart
            charts.performance.data.datasets[0].data = [...charts.latencyHistory];
            charts.performance.data.labels = Array.from(
                {length: charts.latencyHistory.length}, 
                (_, i) => `Step ${i + 1}`
            );
            
            // Update if we have more than 1 data point
            if (charts.latencyHistory.length > 1) {
                charts.performance.update('none');
            }
        }
        
        // Update cost chart
        if (charts.cost && typeof data.step_cost === 'number') {
            // Keep last 5 cost values for a small history
            const currentData = charts.cost.data.datasets[0].data;
            const newData = [...currentData, data.step_cost].slice(-5);
            
            charts.cost.data.datasets[0].data = newData;
            charts.cost.data.labels = Array.from(
                {length: newData.length}, 
                (_, i) => `Step ${i + 1}`
            );
            charts.cost.update();
        }
        
        // Update action distribution (based on last 20 actions)
        if (charts.action && window.dashboardState && window.dashboardState.history) {
            const history = window.dashboardState.history.slice(-20);
            const actionCounts = [0, 0, 0]; // [scale_down, no_action, scale_up]
            
            history.forEach(item => {
                if (typeof item.action === 'number' && item.action >= 0 && item.action <= 2) {
                    actionCounts[item.action]++;
                }
            });
            
            // Ensure we always have some data
            const total = actionCounts.reduce((a, b) => a + b, 0);
            if (total === 0) {
                actionCounts[1] = 1; // Default to "No Action"
            }
            
            charts.action.data.datasets[0].data = actionCounts;
            charts.action.update();
        }
        
    } catch (error) {
        console.error('Error updating charts:', error);
    }
}

function updateAggregatedCharts(aggregatedData) {
    if (!charts.initialized || !aggregatedData || typeof aggregatedData !== 'object') {
        return;
    }
    
    try {
        // Update cost comparison if available
        if (charts.cost && typeof aggregatedData.total_cost === 'number') {
            // For demo: compare with baseline (20% higher)
            const baselineCost = aggregatedData.total_cost * 1.2;
            charts.cost.data.datasets = [
                {
                    label: 'RL Agent',
                    data: [aggregatedData.total_cost],
                    backgroundColor: 'rgba(59, 130, 246, 0.7)'
                },
                {
                    label: 'Baseline',
                    data: [baselineCost],
                    backgroundColor: 'rgba(239, 68, 68, 0.7)'
                }
            ];
            charts.cost.data.labels = ['Total Cost'];
            charts.cost.update();
        }
        
        // Update action distribution from aggregated data
        if (charts.action && aggregatedData.action_distribution) {
            const dist = aggregatedData.action_distribution;
            charts.action.data.datasets[0].data = [
                dist.scale_down || 0,
                dist.no_action || 0,
                dist.scale_up || 0
            ];
            charts.action.update();
        }
        
    } catch (error) {
        console.error('Error updating aggregated charts:', error);
    }
}

function destroyCharts() {
    try {
        if (charts.performance instanceof Chart) {
            charts.performance.destroy();
            charts.performance = null;
        }
        if (charts.cost instanceof Chart) {
            charts.cost.destroy();
            charts.cost = null;
        }
        if (charts.action instanceof Chart) {
            charts.action.destroy();
            charts.action = null;
        }
        charts.latencyHistory = [];
        charts.initialized = false;
        console.log('Charts destroyed');
    } catch (error) {
        console.error('Error destroying charts:', error);
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Wait a bit to ensure Chart.js is loaded
    setTimeout(() => {
        if (isChartJsAvailable()) {
            initializeCharts();
        } else {
            console.warn('Chart.js not loaded yet, retrying...');
            setTimeout(initializeCharts, 500);
        }
    }, 100);
});

// Handle page visibility changes
document.addEventListener('visibilitychange', function() {
    if (!document.hidden && !charts.initialized) {
        setTimeout(initializeCharts, 100);
    }
});

// Export functions for global access
window.updateCharts = updateCharts;
window.updateAggregatedCharts = updateAggregatedCharts;
window.initializeCharts = initializeCharts;
window.destroyCharts = destroyCharts;
window.charts = charts; // For debugging