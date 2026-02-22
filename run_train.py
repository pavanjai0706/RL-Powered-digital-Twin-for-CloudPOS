"""
Simplified runner script for training
Run this from the project root directory
"""
import os
import sys

# Add current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Run the training
from training.train_agent import train_agent

if __name__ == "__main__":
    print("Starting RL Digital Twin Training...")
    print("=" * 50)
    
    # Create necessary directories
    os.makedirs('checkpoints', exist_ok=True)
    os.makedirs('results', exist_ok=True)
    
    # Run training
    train_agent()