"""
Calculates transaction latency based on system state
Models queueing delay and processing capacity
"""
import numpy as np
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import config

class LatencyModel:
    def __init__(self):
        self.base_processing_time = config.BASE_PROCESSING_TIME
        self.queue_delay_factor = config.QUEUE_DELAY_FACTOR
        self.sla_threshold = config.SLA_LATENCY_THRESHOLD
        
    def calculate_latency(self, transactions_arrived, current_queue, active_instances):
        """
        Calculate average latency for transactions processed this step
        Queueing theory simplified model: M/M/c approximation
        """
        if active_instances == 0:
            return float('inf'), 1, 0  # No instances available
        
        # Total transactions to process (new arrivals + existing queue)
        total_to_process = transactions_arrived + current_queue
        capacity = active_instances * config.TRANSACTION_CAPACITY_PER_INSTANCE
        
        # Transactions that can be processed this step
        processed_this_step = min(total_to_process, capacity)
        if processed_this_step == 0:
            return 0.0, 0, 0
        
        # Calculate queueing delay (simplified)
        avg_queue_length = max(0, (current_queue + transactions_arrived - capacity) / 2)
        queue_delay = avg_queue_length * self.queue_delay_factor
        
        # Calculate processing delay
        processing_delay = self.base_processing_time
        
        # Total latency
        total_latency = queue_delay + processing_delay
        
        # SLA violations
        sla_violations = 1 if total_latency > self.sla_threshold else 0
        
        return total_latency, sla_violations, processed_this_step
    
    def get_queue_after_processing(self, current_queue, transactions_arrived, active_instances):
        """Calculate remaining queue after processing"""
        capacity = active_instances * config.TRANSACTION_CAPACITY_PER_INSTANCE
        total_to_process = current_queue + transactions_arrived
        processed = min(total_to_process, capacity)
        remaining_queue = max(0, total_to_process - processed)
        return remaining_queue, processed