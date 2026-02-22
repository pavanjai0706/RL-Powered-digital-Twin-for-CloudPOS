"""
Generates realistic transaction traffic with base load and bursts
Models real-world POS patterns (lunch rush, evening peaks)
"""
import numpy as np
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import config

class TrafficModel:
    def __init__(self):
        self.base_arrival_rate = config.BASE_ARRIVAL_RATE
        self.burst_probability = config.BURST_PROBABILITY
        self.burst_multiplier = config.BURST_MULTIPLIER
        self.spike_duration = config.TRAFFIC_SPIKE_DURATION
        self.burst_remaining = 0
        self.time_of_day = 0
        
    def generate_transactions(self, step):
        """
        Generate number of transactions arriving at this timestep
        Uses Poisson distribution with burst spikes
        """
        # Time-of-day pattern (simulate daily cycles)
        self.time_of_day = step % 100
        daily_factor = 1.0 + 0.3 * np.sin(2 * np.pi * self.time_of_day / 100)
        
        # Check for burst start
        if self.burst_remaining <= 0 and np.random.random() < self.burst_probability:
            self.burst_remaining = self.spike_duration
        
        # Apply burst multiplier if in burst mode
        current_rate = self.base_arrival_rate * daily_factor
        if self.burst_remaining > 0:
            current_rate *= self.burst_multiplier
            self.burst_remaining -= 1
        
        # Poisson arrivals
        arrivals = np.random.poisson(current_rate)
        
        return min(arrivals, config.MAX_QUEUE_LENGTH)  # Cap arrivals
    
    def get_current_rate(self, step):
        """Get the current arrival rate for state representation"""
        daily_factor = 1.0 + 0.3 * np.sin(2 * np.pi * (step % 100) / 100)
        current_rate = self.base_arrival_rate * daily_factor
        if self.burst_remaining > 0:
            current_rate *= self.burst_multiplier
        return current_rate