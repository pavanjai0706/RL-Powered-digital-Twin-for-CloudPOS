"""
Main training script for RL agent
Trains DQN agent and saves checkpoints
"""
import os
import sys
import numpy as np
import torch
from tqdm import tqdm
import matplotlib.pyplot as plt

# Add parent directory to path to allow imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from environment.pos_env import POSEnv
from agent.dqn_agent import DQNAgent
from baseline.rule_based_policy import RuleBasedPolicy
from config import config

# Create directories
os.makedirs('checkpoints', exist_ok=True)
os.makedirs('results', exist_ok=True)

def train_agent():
    """Main training loop"""
    # Initialize environment and agent
    env = POSEnv()
    agent = DQNAgent(config.STATE_DIM, config.ACTION_DIM)
    
    # Training metrics storage
    training_metrics = {
        'episode_rewards': [],
        'episode_latency': [],
        'episode_cost': [],
        'episode_sla': [],
        'epsilon_values': [],
        'losses': []
    }
    
    print("Starting DQN training...")
    print(f"Device: {agent.device}")
    
    # Training loop
    for episode in range(config.NUM_EPISODES):
        state, _ = env.reset()
        done = False
        episode_reward = 0
        episode_metrics = {
            'latency': [],
            'cost': 0,
            'sla_violations': 0
        }
        
        step_count = 0
        while not done:
            # Select action
            action = agent.select_action(state)
            
            # Execute action
            next_state, reward, done, truncated, info = env.step(action)
            
            # Store experience
            agent.memory.push(state, action, reward, next_state, done)
            
            # Update agent
            loss = agent.update_model()
            if loss > 0:
                training_metrics['losses'].append(loss)
            
            # Update state and metrics
            state = next_state
            episode_reward += reward
            
            # Collect metrics
            episode_metrics['latency'].append(info['metrics']['latency'])
            episode_metrics['cost'] += info['metrics']['step_cost']
            episode_metrics['sla_violations'] += info['metrics']['sla_violations']
            
            step_count += 1
        
        # Decay epsilon
        agent.update_epsilon()
        
        # Store episode metrics
        avg_latency = np.mean(episode_metrics['latency']) if episode_metrics['latency'] else 0
        training_metrics['episode_rewards'].append(episode_reward)
        training_metrics['episode_latency'].append(avg_latency)
        training_metrics['episode_cost'].append(episode_metrics['cost'])
        training_metrics['episode_sla'].append(episode_metrics['sla_violations'])
        training_metrics['epsilon_values'].append(agent.epsilon)
        
        # Print progress
        if (episode + 1) % 10 == 0:
            print(f"Episode {episode + 1}/{config.NUM_EPISODES}: "
                  f"Reward: {episode_reward:.2f}, "
                  f"Avg Latency: {avg_latency:.2f}s, "
                  f"Cost: ${episode_metrics['cost']:.2f}, "
                  f"SLA Violations: {episode_metrics['sla_violations']}, "
                  f"Epsilon: {agent.epsilon:.3f}")
        
        # Save checkpoint
        if (episode + 1) % 50 == 0:
            checkpoint_path = f'checkpoints/dqn_agent_episode_{episode+1}.pth'
            agent.save(checkpoint_path)
            print(f"Checkpoint saved: {checkpoint_path}")
    
    # Save final model
    agent.save('checkpoints/dqn_agent_final.pth')
    print("\nTraining completed!")
    print(f"Final epsilon: {agent.epsilon:.3f}")
    
    # Plot training progress
    plot_training_progress(training_metrics)
    
    return agent, training_metrics

def plot_training_progress(metrics):
    """Plot training metrics"""
    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    
    # Reward progression
    axes[0, 0].plot(metrics['episode_rewards'])
    axes[0, 0].set_title('Episode Rewards')
    axes[0, 0].set_xlabel('Episode')
    axes[0, 0].set_ylabel('Total Reward')
    axes[0, 0].grid(True, alpha=0.3)
    
    # Average latency
    axes[0, 1].plot(metrics['episode_latency'])
    axes[0, 1].axhline(y=config.SLA_LATENCY_THRESHOLD, color='r', linestyle='--', alpha=0.5, label='SLA Threshold')
    axes[0, 1].set_title('Average Latency per Episode')
    axes[0, 1].set_xlabel('Episode')
    axes[0, 1].set_ylabel('Latency (s)')
    axes[0, 1].legend()
    axes[0, 1].grid(True, alpha=0.3)
    
    # Cost progression
    axes[0, 2].plot(metrics['episode_cost'])
    axes[0, 2].set_title('Total Cost per Episode')
    axes[0, 2].set_xlabel('Episode')
    axes[0, 2].set_ylabel('Cost ($)')
    axes[0, 2].grid(True, alpha=0.3)
    
    # SLA violations
    axes[1, 0].plot(metrics['episode_sla'])
    axes[1, 0].set_title('SLA Violations per Episode')
    axes[1, 0].set_xlabel('Episode')
    axes[1, 0].set_ylabel('Violations')
    axes[1, 0].grid(True, alpha=0.3)
    
    # Epsilon decay
    axes[1, 1].plot(metrics['epsilon_values'])
    axes[1, 1].set_title('Epsilon Decay')
    axes[1, 1].set_xlabel('Episode')
    axes[1, 1].set_ylabel('Epsilon')
    axes[1, 1].grid(True, alpha=0.3)
    
    # Loss (if available)
    if metrics['losses']:
        axes[1, 2].plot(metrics['losses'][:500])  # Plot first 500 losses for clarity
        axes[1, 2].set_title('Training Loss (first 500 updates)')
        axes[1, 2].set_xlabel('Update Step')
        axes[1, 2].set_ylabel('Loss')
        axes[1, 2].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('results/training_progress.png', dpi=150, bbox_inches='tight')
    print("Training plots saved to results/training_progress.png")
    plt.show()

if __name__ == "__main__":
    # Train the agent
    trained_agent, metrics = train_agent()
    
    # Print final statistics
    print("\n" + "="*60)
    print("TRAINING SUMMARY")
    print("="*60)
    print(f"Episodes completed: {len(metrics['episode_rewards'])}")
    print(f"Final average reward (last 10 episodes): {np.mean(metrics['episode_rewards'][-10:]):.2f}")
    print(f"Final average latency: {np.mean(metrics['episode_latency'][-10:]):.2f}s")
    print(f"Final average cost: ${np.mean(metrics['episode_cost'][-10:]):.2f}")
    print(f"Final average SLA violations: {np.mean(metrics['episode_sla'][-10:]):.2f}")
    print("="*60)