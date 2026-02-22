"""
Central configuration for RL Digital Twin of Cloud POS System
All parameters are tunable and documented
"""
import torch

class Config:
    # Simulation Parameters
    SIMULATION_STEPS = 1000  # Reduced for faster POC execution
    MAX_INSTANCES = 10
    MIN_INSTANCES = 1
    INITIAL_INSTANCES = 2
    TRANSACTION_CAPACITY_PER_INSTANCE = 10  # Transactions per step
    SLA_LATENCY_THRESHOLD = 2.0  # Seconds
    QUEUE_SIZE_LIMIT = 100
    
    # Traffic Model Parameters
    BASE_ARRIVAL_RATE = 5.0  # Lambda for Poisson
    BURST_PROBABILITY = 0.05
    BURST_MULTIPLIER = 4.0
    TRAFFIC_SPIKE_DURATION = 10
    
    # Latency Model
    BASE_PROCESSING_TIME = 0.1  # Seconds per transaction
    QUEUE_DELAY_FACTOR = 0.05  # Additional latency per queued transaction
    INSTANCE_STARTUP_DELAY = 3  # Steps
    
    # Cost Model
    COST_PER_INSTANCE_PER_STEP = 0.01
    COST_PER_TRANSACTION = 0.001
    SLA_VIOLATION_PENALTY = 0.1  # Cost per violation
    
    # Environment Parameters
    STATE_DIM = 4  # [incoming_rate, queue_length, instances, prev_latency]
    ACTION_DIM = 3  # [scale_down, no_action, scale_up]
    MAX_STEPS_PER_EPISODE = 100
    
    # Reward Parameters (carefully tuned)
    LATENCY_WEIGHT = -2.0
    COST_WEIGHT = -1.0
    SLA_VIOLATION_WEIGHT = -5.0
    STABILITY_PENALTY = -0.1  # Penalize frequent scaling
    
    # DQN Agent Parameters
    LEARNING_RATE = 0.001
    GAMMA = 0.99  # Discount factor
    EPSILON_START = 1.0
    EPSILON_END = 0.01
    EPSILON_DECAY = 0.985
    TARGET_UPDATE_FREQUENCY = 10
    BATCH_SIZE = 32
    REPLAY_BUFFER_SIZE = 1000
    
    # Training Parameters
    NUM_EPISODES = 300  # Reduced for POC
    EVAL_FREQUENCY = 10
    
    # Neural Network Architecture
    HIDDEN_DIM_1 = 64
    HIDDEN_DIM_2 = 32
    
    # Baseline Policy
    QUEUE_THRESHOLD_UP = 15
    QUEUE_THRESHOLD_DOWN = 5
    MAX_QUEUE_LENGTH = 50
    
    # Reproducibility
    SEED = 42
    
config = Config()

# Set seeds for reproducibility
import random
import numpy as np
random.seed(config.SEED)
np.random.seed(config.SEED)
torch.manual_seed(config.SEED)
if torch.cuda.is_available():
    torch.cuda.manual_seed(config.SEED)