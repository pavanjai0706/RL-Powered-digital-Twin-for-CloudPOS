"""
Main POS system simulator - the Digital Twin
Discrete-event simulation of cloud POS with scaling
"""
import numpy as np
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import config

# Import simulation components
from simulation.traffic_model import TrafficModel
from simulation.latency_model import LatencyModel
from simulation.cost_model import CostModel

class POSSimulator:
    def __init__(self):
        self.traffic_model = TrafficModel()
        self.latency_model = LatencyModel()
        self.cost_model = CostModel()
        
        # System state
        self.active_instances = config.INITIAL_INSTANCES
        self.queue_length = 0
        self.total_transactions = 0
        self.total_cost = 0.0
        self.total_sla_violations = 0
        self.average_latency = 0.0
        self.step_count = 0
        
        # History tracking
        self.history = {
            'instances': [],
            'queue': [],
            'latency': [],
            'cost': [],
            'transactions': [],
            'sla_violations': []
        }
        
    def reset(self):
        """Reset simulator to initial state"""
        self.active_instances = config.INITIAL_INSTANCES
        self.queue_length = 0
        self.total_transactions = 0
        self.total_cost = 0.0
        self.total_sla_violations = 0
        self.average_latency = 0.0
        self.step_count = 0
        
        self.history = {k: [] for k in self.history.keys()}
        return self.get_state()
    
    def get_state(self):
        """Get normalized system state for RL agent"""
        incoming_rate = self.traffic_model.get_current_rate(self.step_count)
        
        # Normalize state components
        norm_incoming = incoming_rate / (config.BASE_ARRIVAL_RATE * config.BURST_MULTIPLIER)
        norm_queue = self.queue_length / config.QUEUE_SIZE_LIMIT
        norm_instances = self.active_instances / config.MAX_INSTANCES
        norm_latency = min(self.average_latency / config.SLA_LATENCY_THRESHOLD, 2.0)
        
        return np.array([norm_incoming, norm_queue, norm_instances, norm_latency], dtype=np.float32)
    
    def step(self, action):
        """
        Execute one simulation step
        action: 0=scale down, 1=no action, 2=scale up
        Returns: next_state, metrics, done
        """
        # Apply scaling action with constraints
        if action == 0 and self.active_instances > config.MIN_INSTANCES:
            self.active_instances -= 1
        elif action == 2 and self.active_instances < config.MAX_INSTANCES:
            self.active_instances += 1
        
        # Generate transactions
        transactions_arrived = self.traffic_model.generate_transactions(self.step_count)
        self.total_transactions += transactions_arrived
        
        # Calculate latency and SLA violations
        latency, sla_violations, processed = self.latency_model.calculate_latency(
            transactions_arrived, self.queue_length, self.active_instances
        )
        
        # Update queue
        self.queue_length, _ = self.latency_model.get_queue_after_processing(
            self.queue_length, transactions_arrived, self.active_instances
        )
        
        # Update metrics
        self.total_sla_violations += sla_violations
        if self.step_count > 0:
            self.average_latency = (self.average_latency * self.step_count + latency) / (self.step_count + 1)
        else:
            self.average_latency = latency
        
        # Calculate cost
        step_cost, cost_breakdown = self.cost_model.calculate_cost(
            self.active_instances, processed, sla_violations
        )
        self.total_cost += step_cost
        
        # Store history
        self.history['instances'].append(self.active_instances)
        self.history['queue'].append(self.queue_length)
        self.history['latency'].append(latency)
        self.history['cost'].append(step_cost)
        self.history['transactions'].append(transactions_arrived)
        self.history['sla_violations'].append(sla_violations)
        
        self.step_count += 1
        
        # Check episode termination
        done = self.step_count >= config.MAX_STEPS_PER_EPISODE
        
        # Prepare metrics
        metrics = {
            'instances': self.active_instances,
            'queue': self.queue_length,
            'latency': latency,
            'step_cost': step_cost,
            'sla_violations': sla_violations,
            'transactions_arrived': transactions_arrived,
            'processed': processed
        }
        
        return self.get_state(), metrics, done
    
    def get_performance_metrics(self):
        """Get aggregated performance metrics"""
        return {
            'total_cost': self.total_cost,
            'avg_latency': self.average_latency,
            'total_sla_violations': self.total_sla_violations,
            'throughput': self.total_transactions / self.step_count if self.step_count > 0 else 0,
            'instance_utilization': self.active_instances / config.MAX_INSTANCES
        }