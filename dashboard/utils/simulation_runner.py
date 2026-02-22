"""
Simulation runner for the dashboard
"""
import time
import threading
from datetime import datetime
import numpy as np

class SimulationRunner:
    """Manages simulation execution for the dashboard"""
    
    def __init__(self, flask_app, socketio):
        self.app = flask_app
        self.socketio = socketio
        self.running = False
        self.current_step = 0
        self.current_episode = 0
        self.metrics_history = []
        self.simulation_thread = None
        
    def start(self):
        """Start simulation"""
        if not self.running:
            self.running = True
            self.simulation_thread = threading.Thread(target=self._run_simulation, daemon=True)
            self.simulation_thread.start()
            return True
        return False
    
    def stop(self):
        """Stop simulation"""
        self.running = False
        if self.simulation_thread:
            self.simulation_thread.join(timeout=1.0)
        return True
    
    def reset(self):
        """Reset simulation"""
        self.stop()
        self.current_step = 0
        self.current_episode = 0
        self.metrics_history = []
        return True
    
    def get_status(self):
        """Get current simulation status"""
        return {
            'running': self.running,
            'current_step': self.current_step,
            'current_episode': self.current_episode,
            'history_length': len(self.metrics_history)
        }
    
    def _run_simulation(self):
        """Main simulation loop"""
        while self.running:
            try:
                # Generate simulated metrics
                metrics = self._generate_metrics()
                
                # Store in history
                self.metrics_history.append(metrics)
                if len(self.metrics_history) > 1000:
                    self.metrics_history = self.metrics_history[-1000:]
                
                # Emit via WebSocket
                with self.app.app_context():
                    self.socketio.emit('simulation_update', metrics)
                
                # Emit aggregated metrics periodically
                if self.current_step % 10 == 0:
                    aggregated = self._generate_aggregated_metrics()
                    with self.app.app_context():
                        self.socketio.emit('aggregated_update', aggregated)
                
                self.current_step += 1
                
                # Check episode completion
                if self.current_step >= 100:  # Config.MAX_STEPS_PER_EPISODE
                    self.current_step = 0
                    self.current_episode += 1
                
                time.sleep(0.5)  # Control simulation speed
                
            except Exception as e:
                print(f"Simulation error: {e}")
                self.running = False
    
    def _generate_metrics(self):
        """Generate realistic simulation metrics"""
        # Simulate traffic patterns
        time_of_day = self.current_step % 100
        daily_factor = 1.0 + 0.3 * np.sin(2 * np.pi * time_of_day / 100)
        
        # Simulate burst traffic
        burst = 1.0
        if self.current_step % 50 < 10:
            burst = 4.0  # Traffic spike
        
        # Generate metrics
        transactions_arrived = int(np.random.poisson(5 * daily_factor * burst))
        active_instances = min(max(2 + int(np.sin(self.current_step / 20) * 2), 1), 10)
        
        # Calculate latency based on queue and instances
        queue = max(0, np.random.normal(20, 10))
        capacity = active_instances * 10
        if capacity > 0:
            utilization = min(transactions_arrived / capacity, 1.0)
            latency = 0.1 + utilization * 1.9  # 0.1s to 2.0s
        else:
            latency = 2.5
        
        # Check SLA violation
        sla_violation = 1 if latency > 2.0 else 0
        
        # Calculate cost
        instance_cost = active_instances * 0.01
        transaction_cost = transactions_arrived * 0.001
        sla_cost = sla_violation * 0.1
        step_cost = instance_cost + transaction_cost + sla_cost
        
        # Determine RL agent action (simulate intelligent behavior)
        action = 1  # Default: no action
        if queue > 20 and active_instances < 10:
            action = 2  # Scale up
        elif queue < 5 and active_instances > 1:
            action = 0  # Scale down
        
        # Determine baseline action (simpler rules)
        baseline_action = 1
        if queue > 30:
            baseline_action = 2
        elif queue < 10:
            baseline_action = 0
        
        return {
            'step': self.current_step,
            'episode': self.current_episode,
            'action': action,
            'baseline_action': baseline_action,
            'reward': -latency * 0.2 - step_cost * 0.5 - sla_violation * 5.0,
            'instances': active_instances,
            'queue': int(queue),
            'latency': round(latency, 3),
            'step_cost': round(step_cost, 3),
            'sla_violations': sla_violation,
            'transactions_arrived': transactions_arrived,
            'processed': min(transactions_arrived, capacity),
            'timestamp': datetime.now().strftime("%H:%M:%S.%f")[:-3]
        }
    
    def _generate_aggregated_metrics(self):
        """Generate aggregated performance metrics"""
        if len(self.metrics_history) < 10:
            return {}
        
        recent = self.metrics_history[-100:]
        
        return {
            'avg_latency': round(np.mean([m['latency'] for m in recent]), 3),
            'total_cost': round(np.sum([m['step_cost'] for m in recent]), 2),
            'sla_violation_rate': round(np.sum([m['sla_violations'] for m in recent]) / len(recent), 3),
            'avg_instances': round(np.mean([m['instances'] for m in recent]), 1),
            'avg_queue': round(np.mean([m['queue'] for m in recent]), 1),
            'throughput': round(np.mean([m['processed'] for m in recent]), 1),
            'action_distribution': {
                'scale_down': len([m for m in recent if m['action'] == 0]),
                'no_action': len([m for m in recent if m['action'] == 1]),
                'scale_up': len([m for m in recent if m['action'] == 2])
            }
        }