"""
OpenAI Gym compatible environment for RL agent
Wraps the POS simulator with Gym interface
"""
import gymnasium as gym
from gymnasium import spaces
import numpy as np
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from simulation.pos_simulator import POSSimulator
from config import config

class POSEnv(gym.Env):
    """Custom Environment for POS autoscaling that follows gym interface"""
    
    metadata = {'render_modes': ['human']}
    
    def __init__(self, render_mode=None):
        super(POSEnv, self).__init__()
        
        # Define action and observation space
        self.action_space = spaces.Discrete(config.ACTION_DIM)
        
        # State space: [incoming_rate, queue_length, instances, prev_latency]
        self.observation_space = spaces.Box(
            low=0, high=2.0,  # Normalized bounds
            shape=(config.STATE_DIM,),
            dtype=np.float32
        )
        
        # Initialize simulator
        self.simulator = POSSimulator()
        self.current_step = 0
        self.total_reward = 0
        self.render_mode = render_mode
        
    def reset(self, seed=None, options=None):
        """Reset the environment to initial state"""
        super().reset(seed=seed)
        
        self.current_step = 0
        self.total_reward = 0
        state = self.simulator.reset()
        
        if self.render_mode == 'human':
            self.render()
            
        return state, {}
    
    def calculate_reward(self, metrics, action, prev_action=None):
        """
        Calculate reward based on system performance
        Reward = w1*latency + w2*cost + w3*SLA_violations + stability_penalty
        """
        latency_penalty = metrics['latency'] * config.LATENCY_WEIGHT
        cost_penalty = metrics['step_cost'] * config.COST_WEIGHT
        sla_penalty = metrics['sla_violations'] * config.SLA_VIOLATION_WEIGHT
        
        # Stability penalty (avoid thrashing)
        stability_penalty = 0
        if prev_action is not None and action != 1 and action != prev_action:
            stability_penalty = config.STABILITY_PENALTY
        
        total_reward = latency_penalty + cost_penalty + sla_penalty + stability_penalty
        
        # Normalize reward for better learning
        return total_reward / 10.0
    
    def step(self, action):
        """
        Execute one time step in the environment
        Returns: observation, reward, done, truncated, info
        """
        prev_action = getattr(self, 'last_action', None)
        
        # Execute simulation step
        next_state, metrics, done = self.simulator.step(action)
        
        # Calculate reward
        reward = self.calculate_reward(metrics, action, prev_action)
        self.total_reward += reward
        self.last_action = action
        
        # Prepare info dictionary
        info = {
            'metrics': metrics,
            'step': self.current_step,
            'total_reward': self.total_reward,
            'performance': self.simulator.get_performance_metrics()
        }
        
        self.current_step += 1
        
        # Gymnasium expects truncated flag (always False in our case)
        truncated = False
        
        if self.render_mode == 'human':
            self.render()
        
        return next_state, reward, done, truncated, info
    
    def render(self):
        """Render environment state (simplified text output)"""
        metrics = self.simulator.get_performance_metrics()
        print(f"Step {self.current_step}: "
              f"Instances: {self.simulator.active_instances}, "
              f"Queue: {self.simulator.queue_length}, "
              f"Latency: {metrics['avg_latency']:.2f}s, "
              f"Cost: ${metrics['total_cost']:.2f}, "
              f"SLA Violations: {metrics['total_sla_violations']}")
    
    def close(self):
        """Clean up environment"""
        pass