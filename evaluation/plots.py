"""
Visualization module for system behavior and comparison
Generates all required plots for analysis
"""
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.gridspec import GridSpec
import pandas as pd

def plot_system_behavior(rl_step_metrics, baseline_step_metrics):
    """
    Plot detailed system behavior comparison
    Shows how each policy responds to traffic patterns
    """
    fig = plt.figure(figsize=(16, 12))
    gs = GridSpec(3, 2, figure=fig)
    
    # Set style
    sns.set_style("whitegrid")
    palette = sns.color_palette("husl", 2)
    
    # 1. Transaction arrivals (same for both)
    ax1 = fig.add_subplot(gs[0, :])
    ax1.plot(rl_step_metrics['step'], rl_step_metrics['transactions'], 
             color='green', alpha=0.7, linewidth=1.5)
    ax1.fill_between(rl_step_metrics['step'], 0, rl_step_metrics['transactions'],
                     alpha=0.3, color='green')
    ax1.set_title('Transaction Arrivals (Traffic Pattern)', fontsize=14, fontweight='bold')
    ax1.set_xlabel('Time Step')
    ax1.set_ylabel('Transactions')
    ax1.grid(True, alpha=0.3)
    
    # 2. Instance count comparison
    ax2 = fig.add_subplot(gs[1, 0])
    ax2.plot(rl_step_metrics['step'], rl_step_metrics['instances'],
             label='RL Agent', color=palette[0], linewidth=2)
    ax2.plot(baseline_step_metrics['step'], baseline_step_metrics['instances'],
             label='Baseline', color=palette[1], linewidth=2, linestyle='--')
    ax2.set_title('Instance Count Comparison', fontsize=14, fontweight='bold')
    ax2.set_xlabel('Time Step')
    ax2.set_ylabel('Active Instances')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # 3. Queue length comparison
    ax3 = fig.add_subplot(gs[1, 1])
    ax3.plot(rl_step_metrics['step'], rl_step_metrics['queue'],
             label='RL Agent', color=palette[0], linewidth=2)
    ax3.plot(baseline_step_metrics['step'], baseline_step_metrics['queue'],
             label='Baseline', color=palette[1], linewidth=2, linestyle='--')
    ax3.axhline(y=config.QUEUE_THRESHOLD_UP, color='r', linestyle=':', alpha=0.5, label='Scale-up Threshold')
    ax3.set_title('Queue Length Comparison', fontsize=14, fontweight='bold')
    ax3.set_xlabel('Time Step')
    ax3.set_ylabel('Queue Length')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    
    # 4. Latency comparison
    ax4 = fig.add_subplot(gs[2, 0])
    ax4.plot(rl_step_metrics['step'], rl_step_metrics['latency'],
             label='RL Agent', color=palette[0], linewidth=2)
    ax4.plot(baseline_step_metrics['step'], baseline_step_metrics['latency'],
             label='Baseline', color=palette[1], linewidth=2, linestyle='--')
    ax4.axhline(y=config.SLA_LATENCY_THRESHOLD, color='r', linestyle='--', alpha=0.7, label='SLA Threshold')
    ax4.fill_between(rl_step_metrics['step'], config.SLA_LATENCY_THRESHOLD, 
                     max(max(rl_step_metrics['latency']), max(baseline_step_metrics['latency'])),
                     alpha=0.1, color='red', label='SLA Violation Zone')
    ax4.set_title('Transaction Latency Comparison', fontsize=14, fontweight='bold')
    ax4.set_xlabel('Time Step')
    ax4.set_ylabel('Latency (s)')
    ax4.legend()
    ax4.grid(True, alpha=0.3)
    
    # 5. Action frequency comparison
    ax5 = fig.add_subplot(gs[2, 1])
    actions_rl = pd.Series(rl_step_metrics.get('actions', [1]*len(rl_step_metrics['step']))).value_counts().sort_index()
    actions_base = pd.Series(baseline_step_metrics.get('actions', [1]*len(baseline_step_metrics['step']))).value_counts().sort_index()
    
    x = np.arange(3)
    width = 0.35
    
    ax5.bar(x - width/2, actions_rl.values, width, label='RL Agent', color=palette[0], alpha=0.8)
    ax5.bar(x + width/2, actions_base.values, width, label='Baseline', color=palette[1], alpha=0.8)
    ax5.set_title('Action Distribution', fontsize=14, fontweight='bold')
    ax5.set_xlabel('Action')
    ax5.set_ylabel('Frequency')
    ax5.set_xticks(x)
    ax5.set_xticklabels(['Scale Down', 'No Action', 'Scale Up'])
    ax5.legend()
    ax5.grid(True, alpha=0.3, axis='y')
    
    plt.suptitle('Digital Twin: RL vs Baseline Policy Comparison', fontsize=16, fontweight='bold', y=0.98)
    plt.tight_layout()
    plt.savefig('results/system_behavior_comparison.png', dpi=150, bbox_inches='tight')
    plt.show()

def plot_performance_comparison(rl_results, baseline_results):
    """
    Create radar chart for multi-objective comparison
    """
    # Metrics for comparison (normalized)
    metrics = ['Reward', 'Latency', 'Cost', 'SLA Violations', 'Resource Efficiency']
    
    # Normalize metrics (higher is better for all)
    def normalize(values, lower_better=True):
        if lower_better:
            # Invert so higher is better
            return 1.0 / (values + 1e-10)
        return values
    
    rl_normalized = [
        normalize(rl_results['mean_reward'], lower_better=False),  # Higher reward is better
        normalize(rl_results['mean_latency'], lower_better=True),  # Lower latency is better
        normalize(rl_results['mean_cost'], lower_better=True),     # Lower cost is better
        normalize(rl_results['mean_sla'], lower_better=True),      # Fewer violations is better
        normalize(rl_results['mean_instances'], lower_better=True) # Fewer instances is better
    ]
    
    baseline_normalized = [
        normalize(baseline_results['mean_reward'], lower_better=False),
        normalize(baseline_results['mean_latency'], lower_better=True),
        normalize(baseline_results['mean_cost'], lower_better=True),
        normalize(baseline_results['mean_sla'], lower_better=True),
        normalize(baseline_results['mean_instances'], lower_better=True)
    ]
    
    # Scale to 0-1 range for radar chart
    def scale_to_range(values):
        min_val = min(values)
        max_val = max(values)
        if max_val == min_val:
            return [0.5] * len(values)
        return [(v - min_val) / (max_val - min_val) for v in values]
    
    rl_scaled = scale_to_range(rl_normalized)
    baseline_scaled = scale_to_range(baseline_normalized)
    
    # Create radar chart
    angles = np.linspace(0, 2 * np.pi, len(metrics), endpoint=False).tolist()
    angles += angles[:1]  # Close the circle
    
    rl_scaled += rl_scaled[:1]
    baseline_scaled += baseline_scaled[:1]
    metrics_display = metrics + [metrics[0]]
    
    fig, ax = plt.subplots(figsize=(10, 10), subplot_kw=dict(projection='polar'))
    
    ax.plot(angles, rl_scaled, 'o-', linewidth=2, label='RL Agent', color='#2E86AB')
    ax.fill(angles, rl_scaled, alpha=0.25, color='#2E86AB')
    
    ax.plot(angles, baseline_scaled, 'o-', linewidth=2, label='Baseline', color='#A23B72')
    ax.fill(angles, baseline_scaled, alpha=0.25, color='#A23B72')
    
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(metrics_display[:-1], fontsize=12)
    ax.set_ylim(0, 1)
    ax.set_title('Multi-Objective Performance Comparison\n(Higher on all axes is better)', 
                 fontsize=14, fontweight='bold', pad=20)
    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.0))
    ax.grid(True)
    
    plt.tight_layout()
    plt.savefig('results/performance_radar_chart.png', dpi=150, bbox_inches='tight')
    plt.show()

def plot_learning_curve(training_metrics):
    """
    Plot smoothed learning curve with confidence intervals
    """
    fig, ax = plt.subplots(figsize=(12, 8))
    
    # Smooth rewards with moving average
    rewards = np.array(training_metrics['episode_rewards'])
    window_size = 10
    if len(rewards) > window_size:
        smoothed_rewards = np.convolve(rewards, np.ones(window_size)/window_size, mode='valid')
        x_smooth = np.arange(window_size-1, len(rewards))
        
        ax.plot(x_smooth, smoothed_rewards, linewidth=3, color='#2E86AB', label=f'Smoothed (window={window_size})')
    
    # Raw rewards
    ax.plot(rewards, alpha=0.3, color='gray', label='Raw rewards')
    
    ax.set_title('RL Agent Learning Progress', fontsize=16, fontweight='bold')
    ax.set_xlabel('Episode', fontsize=12)
    ax.set_ylabel('Total Reward', fontsize=12)
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    # Add trend line
    if len(rewards) > 5:
        z = np.polyfit(np.arange(len(rewards)), rewards, 1)
        p = np.poly1d(z)
        ax.plot(np.arange(len(rewards)), p(np.arange(len(rewards))), 
                "--", color='red', alpha=0.7, label=f'Trend (slope={z[0]:.3f})')
        ax.legend()
    
    plt.tight_layout()
    plt.savefig('results/learning_curve.png', dpi=150, bbox_inches='tight')
    plt.show()

if __name__ == "__main__":
    # Example usage
    print("Visualization module loaded")
    print("Run evaluation.py first to generate comparison data")