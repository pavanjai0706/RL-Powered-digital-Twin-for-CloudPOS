"""
Complete evaluation with detailed analysis
"""
import os
import sys
import numpy as np
import torch
import matplotlib.pyplot as plt
import seaborn as sns
from collections import defaultdict

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from environment.pos_env import POSEnv
from agent.dqn_agent import DQNAgent
from baseline.rule_based_policy import RuleBasedPolicy
from config import config

def run_detailed_evaluation(agent, policy, env, num_episodes=3):
    """Run detailed evaluation with step-by-step tracking"""
    results = {
        'rl': defaultdict(list),
        'baseline': defaultdict(list)
    }
    
    print("\n" + "="*60)
    print("DETAILED EPISODE ANALYSIS")
    print("="*60)
    
    for policy_type in ['rl', 'baseline']:
        print(f"\n{'='*40}")
        print(f"{policy_type.upper()} POLICY")
        print('='*40)
        
        for episode in range(num_episodes):
            state, _ = env.reset()
            if policy_type == 'baseline':
                policy.reset()
            
            done = False
            episode_data = {
                'states': [], 'actions': [], 'rewards': [],
                'latencies': [], 'costs': [], 'queues': [],
                'instances': [], 'transactions': []
            }
            
            step = 0
            while not done:
                # Select action
                if policy_type == 'rl':
                    action = agent.select_action(state, eval_mode=True)
                else:
                    action = policy.select_action(state)
                
                # Execute step
                next_state, reward, done, truncated, info = env.step(action)
                
                # Store data
                episode_data['states'].append(state)
                episode_data['actions'].append(action)
                episode_data['rewards'].append(reward)
                episode_data['latencies'].append(info['metrics']['latency'])
                episode_data['costs'].append(info['metrics']['step_cost'])
                episode_data['queues'].append(info['metrics']['queue'])
                episode_data['instances'].append(info['metrics']['instances'])
                episode_data['transactions'].append(info['metrics']['transactions_arrived'])
                
                state = next_state
                step += 1
            
            # Store episode results
            for key in episode_data:
                results[policy_type][key].append(episode_data[key])
            
            # Print episode summary
            avg_latency = np.mean(episode_data['latencies'])
            total_cost = np.sum(episode_data['costs'])
            avg_instances = np.mean(episode_data['instances'])
            action_counts = np.bincount(episode_data['actions'], minlength=3)
            
            print(f"\nEpisode {episode+1}:")
            print(f"  Steps: {step}, Avg Latency: {avg_latency:.3f}s")
            print(f"  Total Cost: ${total_cost:.2f}, Avg Instances: {avg_instances:.1f}")
            print(f"  Actions: ↓{action_counts[0]} →{action_counts[1]} ↑{action_counts[2]}")
    
    return results

def plot_comparison(rl_results, baseline_results):
    """Create detailed comparison plots"""
    fig, axes = plt.subplots(3, 2, figsize=(14, 12))
    
    # Plot 1: Latency comparison over time (last episode)
    ax1 = axes[0, 0]
    rl_latency = rl_results['latencies'][-1]
    base_latency = baseline_results['latencies'][-1]
    
    time_steps = range(min(len(rl_latency), len(base_latency)))
    ax1.plot(time_steps, rl_latency[:len(time_steps)], 'b-', label='RL Agent', linewidth=1.5)
    ax1.plot(time_steps, base_latency[:len(time_steps)], 'r--', label='Baseline', linewidth=1.5)
    ax1.axhline(y=config.SLA_LATENCY_THRESHOLD, color='g', linestyle=':', label='SLA Threshold')
    ax1.set_xlabel('Time Step')
    ax1.set_ylabel('Latency (s)')
    ax1.set_title('Latency Over Time')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # Plot 2: Instance count comparison
    ax2 = axes[0, 1]
    rl_instances = rl_results['instances'][-1]
    base_instances = baseline_results['instances'][-1]
    
    time_steps = range(min(len(rl_instances), len(base_instances)))
    ax2.plot(time_steps, rl_instances[:len(time_steps)], 'b-', label='RL Agent', linewidth=2)
    ax2.plot(time_steps, base_instances[:len(time_steps)], 'r--', label='Baseline', linewidth=2)
    ax2.set_xlabel('Time Step')
    ax2.set_ylabel('Active Instances')
    ax2.set_title('Instance Scaling Behavior')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # Plot 3: Queue length comparison
    ax3 = axes[1, 0]
    rl_queue = rl_results['queues'][-1]
    base_queue = baseline_results['queues'][-1]
    
    time_steps = range(min(len(rl_queue), len(base_queue)))
    ax3.plot(time_steps, rl_queue[:len(time_steps)], 'b-', label='RL Agent', linewidth=1)
    ax3.plot(time_steps, base_queue[:len(time_steps)], 'r--', label='Baseline', linewidth=1)
    ax3.axhline(y=config.QUEUE_THRESHOLD_UP, color='orange', linestyle=':', label='Scale-up Threshold')
    ax3.set_xlabel('Time Step')
    ax3.set_ylabel('Queue Length')
    ax3.set_title('Queue Length Over Time')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    
    # Plot 4: Action distribution
    ax4 = axes[1, 1]
    rl_actions = np.concatenate([ep for ep in rl_results['actions']])
    base_actions = np.concatenate([ep for ep in baseline_results['actions']])
    
    rl_counts = np.bincount(rl_actions, minlength=3)
    base_counts = np.bincount(base_actions, minlength=3)
    
    x = np.arange(3)
    width = 0.35
    ax4.bar(x - width/2, rl_counts, width, label='RL Agent', color='blue', alpha=0.7)
    ax4.bar(x + width/2, base_counts, width, label='Baseline', color='red', alpha=0.7)
    ax4.set_xticks(x)
    ax4.set_xticklabels(['Scale Down', 'No Action', 'Scale Up'])
    ax4.set_ylabel('Count')
    ax4.set_title('Action Distribution Comparison')
    ax4.legend()
    ax4.grid(True, alpha=0.3, axis='y')
    
    # Plot 5: Transaction arrivals (same for both)
    ax5 = axes[2, 0]
    rl_transactions = rl_results['transactions'][-1]
    time_steps = range(len(rl_transactions))
    ax5.bar(time_steps, rl_transactions, color='green', alpha=0.6, width=1.0)
    ax5.set_xlabel('Time Step')
    ax5.set_ylabel('Transactions')
    ax5.set_title('Transaction Arrivals (Traffic Pattern)')
    ax5.grid(True, alpha=0.3, axis='y')
    
    # Plot 6: Cost accumulation
    ax6 = axes[2, 1]
    rl_cum_cost = np.cumsum(rl_results['costs'][-1])
    base_cum_cost = np.cumsum(baseline_results['costs'][-1])
    
    time_steps = range(min(len(rl_cum_cost), len(base_cum_cost)))
    ax6.plot(time_steps, rl_cum_cost[:len(time_steps)], 'b-', label='RL Agent', linewidth=2)
    ax6.plot(time_steps, base_cum_cost[:len(time_steps)], 'r--', label='Baseline', linewidth=2)
    ax6.set_xlabel('Time Step')
    ax6.set_ylabel('Cumulative Cost ($)')
    ax6.set_title('Cost Accumulation Over Time')
    ax6.legend()
    ax6.grid(True, alpha=0.3)
    
    plt.suptitle('RL Digital Twin: Detailed Policy Comparison', fontsize=16, fontweight='bold')
    plt.tight_layout()
    plt.savefig('results/detailed_comparison.png', dpi=150, bbox_inches='tight')
    plt.show()
    
    print("\nDetailed comparison plot saved to 'results/detailed_comparison.png'")

def analyze_policy_strategy(results):
    """Analyze and explain the learned policy"""
    print("\n" + "="*60)
    print("POLICY STRATEGY ANALYSIS")
    print("="*60)
    
    for policy_type in ['rl', 'baseline']:
        data = results[policy_type]
        
        # Calculate statistics
        avg_actions = np.mean(np.concatenate(data['actions']))
        avg_instances = np.mean(np.concatenate(data['instances']))
        avg_latency = np.mean(np.concatenate(data['latencies']))
        total_cost = np.sum(np.concatenate(data['costs'])) / len(data['costs'])
        
        # Action percentages
        actions = np.concatenate(data['actions'])
        action_counts = np.bincount(actions, minlength=3)
        total_actions = len(actions)
        
        print(f"\n{policy_type.upper()} POLICY:")
        print(f"  Average Instances: {avg_instances:.1f}/{config.MAX_INSTANCES}")
        print(f"  Average Latency: {avg_latency:.3f}s (SLA: {config.SLA_LATENCY_THRESHOLD}s)")
        print(f"  Average Episode Cost: ${total_cost:.2f}")
        print(f"  Action Distribution:")
        print(f"    Scale Down: {action_counts[0]/total_actions*100:.1f}%")
        print(f"    No Action:  {action_counts[1]/total_actions*100:.1f}%")
        print(f"    Scale Up:   {action_counts[2]/total_actions*100:.1f}%")
        
        # Strategy analysis
        if policy_type == 'rl':
            if avg_instances > config.INITIAL_INSTANCES + 1:
                strategy = "AGGRESSIVE: Maintains high instance count for low latency"
            elif action_counts[2] > action_counts[0]:
                strategy = "PROACTIVE: Scales up more often than down"
            elif action_counts[1] > 0.8 * total_actions:
                strategy = "CONSERVATIVE: Mostly maintains current state"
            else:
                strategy = "REACTIVE: Responds to system changes"
            
            print(f"  Strategy: {strategy}")

if __name__ == "__main__":
    # Load trained RL agent
    print("Loading trained RL agent...")
    env = POSEnv()
    rl_agent = DQNAgent(config.STATE_DIM, config.ACTION_DIM)
    
    if os.path.exists('checkpoints/dqn_agent_final.pth'):
        rl_agent.load('checkpoints/dqn_agent_final.pth')
        print("RL agent loaded successfully")
    else:
        print("ERROR: No trained model found")
        exit(1)
    
    rl_agent.epsilon = config.EPSILON_END
    
    # Initialize baseline
    baseline_policy = RuleBasedPolicy()
    
    # Run detailed evaluation
    results = run_detailed_evaluation(rl_agent, baseline_policy, env, num_episodes=3)
    
    # Plot results
    plot_comparison(results['rl'], results['baseline'])
    
    # Analyze strategies
    analyze_policy_strategy(results)