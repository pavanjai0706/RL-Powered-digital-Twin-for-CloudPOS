/**
 * Main dashboard functionality for RL Digital Twin
 * Fixed with error handling and safe data access
 */

// Global state with defaults
let dashboardState = {
    connected: false,
    running: false,
    currentStep: 0,
    currentEpisode: 0,
    metrics: null,
    history: [],
    chartsInitialized: false
};

// Safe element getter with fallback
function getElement(id, fallbackText = '') {
    const element = document.getElementById(id);
    if (!element) {
        console.warn(`Element ${id} not found`);
        // Create a dummy element to prevent errors
        return {
            textContent: fallbackText,
            style: {},
            className: '',
            innerHTML: '',
            appendChild: () => {},
            removeChild: () => {},
            insertBefore: () => {},
            children: []
        };
    }
    return element;
}

// Initialize dashboard
document.addEventListener('DOMContentLoaded', function() {
    console.log('Dashboard initializing...');
    
    // Initialize with delay to ensure DOM is ready
    setTimeout(() => {
        try {
            initializeDashboard();
            connectWebSocket();
            setupEventListeners();
            loadInitialData();
            
            // Initialize charts after a short delay
            setTimeout(() => {
                if (window.initializeCharts) {
                    window.initializeCharts();
                    dashboardState.chartsInitialized = true;
                }
            }, 500);
            
            console.log('✅ Dashboard initialized');
        } catch (error) {
            console.error('❌ Dashboard initialization failed:', error);
            showNotification('Dashboard initialization failed. Please refresh.', 'error');
        }
    }, 100);
});

function initializeDashboard() {
    // Create metrics grid
    const metricsGrid = getElement('metricsGrid');
    if (!metricsGrid.innerHTML.trim()) {
        const metrics = [
            { id: 'latency', label: 'Latency', unit: 's', color: '#3b82f6', icon: 'clock', defaultValue: '0.000' },
            { id: 'cost', label: 'Cost', unit: '$', color: '#10b981', icon: 'dollar-sign', defaultValue: '0.00' },
            { id: 'instances', label: 'Instances', unit: '', color: '#8b5cf6', icon: 'server', defaultValue: '0' },
            { id: 'queue', label: 'Queue', unit: '', color: '#f59e0b', icon: 'list', defaultValue: '0' },
            { id: 'throughput', label: 'Throughput', unit: 'txn/s', color: '#ec4899', icon: 'activity', defaultValue: '0' },
            { id: 'sla', label: 'SLA Compliance', unit: '%', color: '#14b8a6', icon: 'shield-check', defaultValue: '100' }
        ];

        metrics.forEach(metric => {
            const card = document.createElement('div');
            card.className = 'metric-card';
            card.innerHTML = `
                <div class="metric-header">
                    <div class="metric-label">
                        <i class="fas fa-${metric.icon}"></i>
                        ${metric.label}
                    </div>
                    <div class="metric-trend" id="${metric.id}Trend">
                        <i class="fas fa-minus"></i>
                        <span>0%</span>
                    </div>
                </div>
                <div class="metric-number" id="${metric.id}Value">${metric.defaultValue}${metric.unit}</div>
                <div class="metric-subtitle" id="${metric.id}Subtitle">Waiting for data...</div>
            `;
            metricsGrid.appendChild(card);
        });
    }

    // Initialize server rack
    const serverRack = getElement('serverRack');
    if (serverRack.children.length === 0) {
        for (let i = 1; i <= 10; i++) {
            const server = document.createElement('div');
            server.className = 'server inactive';
            server.id = `server${i}`;
            server.innerHTML = `
                <div class="server-load" id="serverLoad${i}"></div>
                <div class="server-label">Instance ${i}</div>
            `;
            serverRack.appendChild(server);
        }
    }
}

function connectWebSocket() {
    // Check if Socket.IO is available
    if (typeof io === 'undefined') {
        console.error('Socket.IO not loaded. Check CDN or network.');
        showNotification('Real-time updates unavailable. Check connection.', 'warning');
        return;
    }
    
    try {
        dashboardState.socket = io({
            reconnection: true,
            reconnectionAttempts: 10,
            reconnectionDelay: 1000,
            timeout: 20000
        });
        
        dashboardState.socket.on('connect', () => {
            console.log('✅ WebSocket connected');
            dashboardState.connected = true;
            updateStatus(true, 'Connected');
            showNotification('Connected to server', 'success');
        });
        
        dashboardState.socket.on('disconnect', (reason) => {
            console.log('❌ WebSocket disconnected:', reason);
            dashboardState.connected = false;
            dashboardState.running = false;
            updateStatus(false, 'Disconnected');
            updateControlButtons(false);
        });
        
        dashboardState.socket.on('simulation_update', (data) => {
            handleSimulationUpdate(data);
        });
        
        dashboardState.socket.on('aggregated_update', (data) => {
            updateAggregatedMetrics(data);
        });
        
        dashboardState.socket.on('control_response', (data) => {
            console.log('Control response:', data);
        });
        
        dashboardState.socket.on('error', (error) => {
            console.error('WebSocket error:', error);
            showNotification(`Connection error: ${error.message || 'Unknown'}`, 'error');
        });
        
        dashboardState.socket.on('connect_error', (error) => {
            console.error('Connection error:', error);
            showNotification('Failed to connect to server', 'error');
        });
        
    } catch (error) {
        console.error('Failed to initialize WebSocket:', error);
        showNotification('WebSocket initialization failed', 'error');
    }
}

function setupEventListeners() {
    // Speed control slider
    const speedSlider = getElement('speedSlider');
    if (speedSlider.addEventListener) {
        speedSlider.addEventListener('input', function() {
            const speed = parseFloat(this.value);
            console.log(`Speed set to: ${speed}x`);
            // Store speed in state for later use
            dashboardState.simulationSpeed = speed;
        });
    }
    
    // Prevent default form submission
    document.addEventListener('submit', function(e) {
        if (e.target.tagName === 'FORM') {
            e.preventDefault();
        }
    });
}

function loadInitialData() {
    fetch('/api/status')
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            console.log('Initial data loaded:', data);
            
            if (data.running) {
                dashboardState.running = true;
                updateStatus(true, 'Running');
                updateControlButtons(true);
            }
            
            if (data.metrics && typeof data.metrics === 'object') {
                handleSimulationUpdate(data.metrics);
            }
        })
        .catch(error => {
            console.warn('Could not load initial data:', error.message);
            // Use default data for demo
            handleSimulationUpdate(getDefaultMetrics());
        });
}

function getDefaultMetrics() {
    return {
        step: 0,
        episode: 0,
        action: 1,
        reward: 0,
        instances: 2,
        queue: 0,
        latency: 0,
        step_cost: 0,
        sla_violations: 0,
        transactions_arrived: 0,
        processed: 0,
        timestamp: new Date().toLocaleTimeString()
    };
}

function handleSimulationUpdate(data) {
    // Validate and sanitize data
    const safeData = {
        step: Number(data.step) || 0,
        episode: Number(data.episode) || 0,
        action: Number(data.action) || 1,
        reward: Number(data.reward) || 0,
        instances: Number(data.instances) || 0,
        queue: Number(data.queue) || 0,
        latency: Number(data.latency) || 0,
        step_cost: Number(data.step_cost) || 0,
        sla_violations: Number(data.sla_violations) || 0,
        transactions_arrived: Number(data.transactions_arrived) || 0,
        processed: Number(data.processed) || 0,
        timestamp: data.timestamp || new Date().toLocaleTimeString()
    };
    
    // Update state
    dashboardState.currentStep = safeData.step;
    dashboardState.currentEpisode = safeData.episode;
    dashboardState.metrics = safeData;
    
    // Update UI
    updateMetrics(safeData);
    updateServerVisualization(safeData.instances);
    updateQueueVisualization(safeData.queue);
    updateActionHistory(safeData);
    updateStepCounter(safeData.step);
    
    // Update charts if available
    if (window.updateCharts && dashboardState.chartsInitialized) {
        window.updateCharts(safeData);
    }
    
    // Store in history (keep last 100 entries)
    dashboardState.history.push(safeData);
    if (dashboardState.history.length > 100) {
        dashboardState.history.shift();
    }
}

function updateMetrics(data) {
    // Safely extract values with defaults
    const latency = Number(data.latency) || 0;
    const step_cost = Number(data.step_cost) || 0;
    const instances = Number(data.instances) || 0;
    const queue = Number(data.queue) || 0;
    const sla_violations = Number(data.sla_violations) || 0;
    const processed = Number(data.processed) || 0;
    
    // Update metric displays
    getElement('latencyValue').textContent = latency.toFixed(3) + 's';
    getElement('costValue').textContent = '$' + step_cost.toFixed(2);
    getElement('instancesValue').textContent = instances;
    getElement('queueValue').textContent = queue;
    getElement('throughputValue').textContent = processed;
    
    const slaPercentage = Math.max(0, 100 - (sla_violations * 100));
    getElement('slaValue').textContent = slaPercentage.toFixed(0) + '%';
    
    // Update status indicators
    getElement('latencySubtitle').textContent = 
        latency < 2.0 ? 'Within SLA' : 'SLA Violation!';
    getElement('slaSubtitle').textContent = 
        sla_violations > 0 ? 'Violation detected' : 'Compliant';
}

function updateServerVisualization(activeInstances) {
    const instances = Math.max(0, Math.min(10, Math.floor(activeInstances)));
    
    for (let i = 1; i <= 10; i++) {
        const server = getElement(`server${i}`);
        const serverLoad = getElement(`serverLoad${i}`);
        
        if (i <= instances) {
            server.className = 'server active';
            // Simulate load (20-80% for demo)
            const load = 20 + Math.random() * 60;
            serverLoad.style.height = `${load}%`;
        } else {
            server.className = 'server inactive';
            serverLoad.style.height = '0%';
        }
    }
}

function updateQueueVisualization(queueLength) {
    const maxQueue = 100;
    const percentage = Math.min((queueLength / maxQueue) * 100, 100);
    
    const queueBar = getElement('queueBar');
    const queueLabel = getElement('queueLabel');
    
    queueBar.style.width = `${percentage}%`;
    queueLabel.textContent = queueLength;
    
    // Update color based on queue level
    if (percentage > 80) {
        queueBar.style.background = 'linear-gradient(90deg, #ef4444, #dc2626)';
    } else if (percentage > 50) {
        queueBar.style.background = 'linear-gradient(90deg, #f59e0b, #eab308)';
    } else {
        queueBar.style.background = 'linear-gradient(90deg, #10b981, #0da271)';
    }
}

function updateActionHistory(data) {
    const actionHistory = getElement('actionHistory');
    const actionNames = ['Scale Down', 'No Action', 'Scale Up'];
    const actionIcons = ['minus', 'pause', 'plus'];
    
    const actionItem = document.createElement('div');
    actionItem.className = 'action-item';
    actionItem.innerHTML = `
        <div class="action-icon ${actionIcons[data.action] || 'pause'}">
            <i class="fas fa-${actionIcons[data.action] || 'pause'}"></i>
        </div>
        <div class="action-info">
            <div class="action-description">
                <strong>${actionNames[data.action] || 'Unknown Action'}</strong> - 
                ${data.transactions_arrived || 0} transactions arrived
            </div>
            <div class="action-time">${data.timestamp || 'Just now'} | Step ${data.step || 0}</div>
        </div>
        <div class="action-metrics">
            <span class="metric-badge">Latency: ${(data.latency || 0).toFixed(2)}s</span>
            <span class="metric-badge">Cost: $${(data.step_cost || 0).toFixed(2)}</span>
        </div>
    `;
    
    // Add to top
    if (actionHistory.insertBefore) {
        actionHistory.insertBefore(actionItem, actionHistory.firstChild);
    }
    
    // Limit history to 20 items
    if (actionHistory.children && actionHistory.children.length > 20) {
        actionHistory.removeChild(actionHistory.lastChild);
    }
}

function updateAggregatedMetrics(data) {
    if (!data || typeof data !== 'object') return;
    
    // Update trend indicators with sample data
    const metrics = ['latency', 'cost', 'instances', 'queue', 'throughput', 'sla'];
    metrics.forEach(metric => {
        const trendElement = getElement(`${metric}Trend`);
        if (trendElement && data[`avg_${metric}`] !== undefined) {
            // Simulate random trend for demo
            const trend = Math.random() > 0.5 ? 'up' : 'down';
            const change = (Math.random() * 5).toFixed(1);
            
            trendElement.innerHTML = `
                <i class="fas fa-arrow-${trend}"></i>
                <span>${change}%</span>
            `;
            trendElement.className = `metric-trend change-${trend === 'up' ? 'negative' : 'positive'}`;
        }
    });
    
    // Update aggregated charts
    if (window.updateAggregatedCharts) {
        window.updateAggregatedCharts(data);
    }
}

function updateStatus(connected, text) {
    const statusDot = getElement('statusDot');
    const statusText = getElement('statusText');
    
    if (connected) {
        statusDot.className = 'status-dot running';
        statusText.textContent = text || 'Connected';
    } else {
        statusDot.className = 'status-dot';
        statusText.textContent = text || 'Disconnected';
    }
}

function updateStepCounter(step) {
    getElement('stepCounter').textContent = `Step: ${step}`;
}

function updateControlButtons(running) {
    const startBtn = getElement('startBtn');
    const stopBtn = getElement('stopBtn');
    const stepBtn = getElement('stepBtn');
    
    startBtn.disabled = running;
    stopBtn.disabled = !running;
    stepBtn.disabled = running;
}

// Control functions
function startSimulation() {
    if (dashboardState.socket && dashboardState.connected) {
        dashboardState.socket.emit('control', { action: 'start' });
        dashboardState.running = true;
        updateControlButtons(true);
        updateStatus(true, 'Running');
        showNotification('Simulation started', 'success');
    } else {
        showNotification('Not connected to server', 'error');
    }
}

function stopSimulation() {
    if (dashboardState.socket && dashboardState.connected) {
        dashboardState.socket.emit('control', { action: 'stop' });
        dashboardState.running = false;
        updateControlButtons(false);
        updateStatus(true, 'Stopped');
        showNotification('Simulation stopped', 'warning');
    }
}

function resetSimulation() {
    if (dashboardState.socket && dashboardState.connected) {
        dashboardState.socket.emit('control', { action: 'reset' });
        dashboardState.running = false;
        dashboardState.history = [];
        dashboardState.currentStep = 0;
        updateControlButtons(false);
        updateStepCounter(0);
        showNotification('Simulation reset', 'info');
        
        // Reset charts
        if (window.destroyCharts) {
            window.destroyCharts();
        }
        if (window.initializeCharts) {
            setTimeout(window.initializeCharts, 100);
        }
    }
}

function stepSimulation() {
    if (!dashboardState.running) {
        fetch('/api/control', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ action: 'step' })
        })
        .then(response => {
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            return response.json();
        })
        .then(data => {
            if (data.metrics) {
                handleSimulationUpdate(data.metrics);
            }
        })
        .catch(error => {
            console.error('Step simulation error:', error);
            showNotification('Step failed: ' + error.message, 'error');
        });
    }
}

function showNotification(message, type = 'info') {
    // Remove existing notifications
    const existingNotifications = document.querySelectorAll('.notification');
    existingNotifications.forEach(notification => {
        if (notification.parentNode) {
            notification.parentNode.removeChild(notification);
        }
    });
    
    // Create new notification
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.innerHTML = `
        <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'}"></i>
        <span>${message}</span>
    `;
    
    document.body.appendChild(notification);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (notification.parentNode) {
            notification.parentNode.removeChild(notification);
        }
    }, 5000);
}

// Export for use in other files
window.dashboardState = dashboardState;
window.startSimulation = startSimulation;
window.stopSimulation = stopSimulation;
window.resetSimulation = resetSimulation;
window.stepSimulation = stepSimulation;
window.showNotification = showNotification;