/**
 * WebSocket handling for real-time updates
 */

class WebSocketManager {
    constructor() {
        this.socket = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 1000;
        this.listeners = new Map();
    }

    connect() {
        if (this.socket && this.socket.connected) {
            return;
        }

        this.socket = io({
            reconnection: true,
            reconnectionAttempts: this.maxReconnectAttempts,
            reconnectionDelay: this.reconnectDelay
        });

        this.setupEventListeners();
    }

    setupEventListeners() {
        this.socket.on('connect', () => {
            console.log('WebSocket connected');
            this.reconnectAttempts = 0;
            this.emit('connected', { timestamp: new Date().toISOString() });
        });

        this.socket.on('disconnect', (reason) => {
            console.log('WebSocket disconnected:', reason);
            this.emit('disconnected', { reason, timestamp: new Date().toISOString() });
            
            if (reason === 'io server disconnect') {
                // Server initiated disconnect, try to reconnect
                setTimeout(() => this.connect(), 1000);
            }
        });

        this.socket.on('simulation_update', (data) => {
            this.emit('simulation_update', data);
        });

        this.socket.on('aggregated_update', (data) => {
            this.emit('aggregated_update', data);
        });

        this.socket.on('control_response', (data) => {
            this.emit('control_response', data);
        });

        this.socket.on('error', (error) => {
            console.error('WebSocket error:', error);
            this.emit('error', error);
        });
    }

    emit(event, data) {
        if (this.listeners.has(event)) {
            this.listeners.get(event).forEach(callback => {
                try {
                    callback(data);
                } catch (error) {
                    console.error(`Error in ${event} listener:`, error);
                }
            });
        }
    }

    on(event, callback) {
        if (!this.listeners.has(event)) {
            this.listeners.set(event, []);
        }
        this.listeners.get(event).push(callback);
    }

    off(event, callback) {
        if (this.listeners.has(event)) {
            const callbacks = this.listeners.get(event);
            const index = callbacks.indexOf(callback);
            if (index > -1) {
                callbacks.splice(index, 1);
            }
        }
    }

    sendControl(action) {
        if (this.socket && this.socket.connected) {
            this.socket.emit('control', { action });
            return true;
        }
        return false;
    }

    disconnect() {
        if (this.socket) {
            this.socket.disconnect();
        }
    }

    isConnected() {
        return this.socket && this.socket.connected;
    }
}

// Create global WebSocket manager
const wsManager = new WebSocketManager();

// Export for use in other files
window.wsManager = wsManager;

// Initialize connection when page loads
document.addEventListener('DOMContentLoaded', () => {
    wsManager.connect();
    
    // Set up global listeners
    wsManager.on('connected', () => {
        console.log('Connected to dashboard server');
        if (window.updateStatus) {
            window.updateStatus(true, 'Connected');
        }
    });
    
    wsManager.on('disconnected', () => {
        console.log('Disconnected from dashboard server');
        if (window.updateStatus) {
            window.updateStatus(false, 'Disconnected');
        }
    });
    
    wsManager.on('simulation_update', (data) => {
        if (window.handleSimulationUpdate) {
            window.handleSimulationUpdate(data);
        }
    });
    
    wsManager.on('aggregated_update', (data) => {
        if (window.updateAggregatedMetrics) {
            window.updateAggregatedMetrics(data);
        }
        if (window.updateAggregatedCharts) {
            window.updateAggregatedCharts(data);
        }
    });
    
    wsManager.on('control_response', (data) => {
        console.log('Control response:', data);
    });
    
    wsManager.on('error', (error) => {
        console.error('WebSocket error:', error);
        if (window.showNotification) {
            window.showNotification(`Connection error: ${error.message}`, 'error');
        }
    });
});

// Re-export control functions for convenience
window.startSimulation = () => wsManager.sendControl('start');
window.stopSimulation = () => wsManager.sendControl('stop');
window.resetSimulation = () => wsManager.sendControl('reset');