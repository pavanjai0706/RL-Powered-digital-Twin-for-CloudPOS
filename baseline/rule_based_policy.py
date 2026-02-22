"""
Rule-based autoscaling policy for baseline comparison
Simple threshold-based scaling rules
"""
import numpy as np
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import config

class RuleBasedPolicy:
    def __init__(self):
        self.queue_threshold_up = config.QUEUE_THRESHOLD_UP
        self.queue_threshold_down = config.QUEUE_THRESHOLD_DOWN
        self.max_instances = config.MAX_INSTANCES
        self.min_instances = config.MIN_INSTANCES
        self.current_instances = config.INITIAL_INSTANCES
        
        # Simple state memory for hysteresis
        self.last_action = 1  # Start with no action
        self.consecutive_high = 0
        self.consecutive_low = 0
    
    def select_action(self, state):
        """
        Select action based on simple rules
        state: [incoming_rate, queue_length, instances, prev_latency]
        Returns: 0=scale down, 1=no action, 2=scale up
        """
        # Denormalize state
        incoming_rate = state[0] * config.BASE_ARRIVAL_RATE * config.BURST_MULTIPLIER
        queue_length = state[1] * config.QUEUE_SIZE_LIMIT
        current_instances = int(state[2] * config.MAX_INSTANCES)
        
        # Rule 1: Scale up if queue is too long
        if queue_length > self.queue_threshold_up:
            self.consecutive_high += 1
            self.consecutive_low = 0
            
            # Require sustained high load to avoid thrashing
            if self.consecutive_high >= 3 and current_instances < self.max_instances:
                self.current_instances += 1
                self.last_action = 2
                return 2
        
        # Rule 2: Scale down if queue is very short and instances > min
        elif queue_length < self.queue_threshold_down:
            self.consecutive_low += 1
            self.consecutive_high = 0
            
            # Require sustained low load
            if self.consecutive_low >= 5 and current_instances > self.min_instances:
                self.current_instances -= 1
                self.last_action = 0
                return 0
        
        # Rule 3: Emergency scale-up if latency is extremely high
        prev_latency = state[3] * config.SLA_LATENCY_THRESHOLD
        if prev_latency > config.SLA_LATENCY_THRESHOLD * 1.5:
            if current_instances < self.max_instances:
                self.current_instances += 1
                self.last_action = 2
                return 2
        
        # Default: no action
        self.consecutive_high = max(0, self.consecutive_high - 1)
        self.consecutive_low = max(0, self.consecutive_low - 1)
        self.last_action = 1
        return 1
    
    def reset(self):
        """Reset policy state"""
        self.current_instances = config.INITIAL_INSTANCES
        self.last_action = 1
        self.consecutive_high = 0
        self.consecutive_low = 0