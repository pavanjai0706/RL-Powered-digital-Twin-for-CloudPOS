"""
Simplified evaluation script
Run this after training to compare RL vs Baseline
"""
import os
import sys
import numpy as np
import torch

# Add current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from environment.pos_env import POSEnv
from agent.dqn_agent import DQNAgent
from baseline.rule_based_policy import RuleBasedPolicy
from config import config

def compare_policies():
    """Compare RL agent vs baseline policy"""
    print("Comparing RL Agent vs Baseline Policy...")
    print("=" * 60)
    
    # Load trained RL agent
    print("Loading trained RL agent...")
    env = POSEnv()
    rl_agent = DQNAgent(config.STATE_DIM, config.ACTION_DIM)
    
    # Check if model exists
    if os.path.exists('checkpoints/dqn_agent_final.pth'):
        rl_agent.load('checkpoints/dqn_agent_final.pth')
        print("RL agent loaded successfully")
    else:
        print("ERROR: No trained model found. Please run training first.")
        return
    
    rl_agent.epsilon = config.EPSILON_END  # Set to evaluation mode
    
    # Initialize baseline policy
    baseline_policy = RuleBasedPolicy()
    
    # Evaluate both policies
    print("\nEvaluating RL agent...")
    rl_rewards = []
    rl_latencies = []
    rl_costs = []
    rl_sla_violations = []
    
    for episode in range(5):  # Quick evaluation with 5 episodes
        state, _ = env.reset()
        done = False
        episode_reward = 0
        episode_latency = []
        episode_cost = 0
        episode_sla = 0
        
        while not done:
            action = rl_agent.select_action(state, eval_mode=True)
            next_state, reward, done, truncated, info = env.step(action)
            
            episode_reward += reward
            episode_latency.append(info['metrics']['latency'])
            episode_cost += info['metrics']['step_cost']
            episode_sla += info['metrics']['sla_violations']
            state = next_state
        
        rl_rewards.append(episode_reward)
        rl_latencies.append(np.mean(episode_latency))
        rl_costs.append(episode_cost)
        rl_sla_violations.append(episode_sla)
    
    print("\nEvaluating Baseline policy...")
    base_rewards = []
    base_latencies = []
    base_costs = []
    base_sla_violations = []
    
    for episode in range(5):
        state, _ = env.reset()
        baseline_policy.reset()
        done = False
        episode_reward = 0
        episode_latency = []
        episode_cost = 0
        episode_sla = 0
        
        while not done:
            action = baseline_policy.select_action(state)
            next_state, reward, done, truncated, info = env.step(action)
            
            episode_reward += reward
            episode_latency.append(info['metrics']['latency'])
            episode_cost += info['metrics']['step_cost']
            episode_sla += info['metrics']['sla_violations']
            state = next_state
        
        base_rewards.append(episode_reward)
        base_latencies.append(np.mean(episode_latency))
        base_costs.append(episode_cost)
        base_sla_violations.append(episode_sla)
    
    # Print results
    print("\n" + "="*60)
    print("COMPARISON RESULTS")
    print("="*60)
    
    metrics = [
        ("Reward", rl_rewards, base_rewards, "Higher is better"),
        ("Avg Latency (s)", rl_latencies, base_latencies, "Lower is better"),
        ("Total Cost ($)", rl_costs, base_costs, "Lower is better"),
        ("SLA Violations", rl_sla_violations, base_sla_violations, "Lower is better")
    ]
    
    for name, rl_vals, base_vals, direction in metrics:
        rl_mean = np.mean(rl_vals)
        base_mean = np.mean(base_vals)
        improvement = ((rl_mean - base_mean) / abs(base_mean + 1e-10)) * 100
        
        print(f"\n{name}:")
        print(f"  RL Agent: {rl_mean:.2f} (±{np.std(rl_vals):.2f})")
        print(f"  Baseline: {base_mean:.2f} (±{np.std(base_vals):.2f})")
        print(f"  Improvement: {improvement:+.2f}%")
    
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print("RL Agent should show better performance than Baseline.")
    print("Positive improvement % means RL is better for that metric.")

if __name__ == "__main__":
    compare_policies()