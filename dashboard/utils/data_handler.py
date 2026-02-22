"""
Data handling utilities for the dashboard
"""
import json
import csv
from datetime import datetime
import pandas as pd
import numpy as np

class DataHandler:
    """Handles data processing and analysis for the dashboard"""
    
    @staticmethod
    def calculate_metrics(history):
        """Calculate performance metrics from history"""
        if not history:
            return {}
        
        df = pd.DataFrame(history)
        
        metrics = {
            'avg_reward': float(df['reward'].mean()),
            'avg_latency': float(df['latency'].mean()),
            'total_cost': float(df['step_cost'].sum()),
            'sla_violations': int(df['sla_violations'].sum()),
            'avg_instances': float(df['instances'].mean()),
            'max_queue': int(df['queue'].max()),
            'avg_throughput': float(df['processed'].mean()),
            'action_distribution': {
                'scale_down': int((df['action'] == 0).sum()),
                'no_action': int((df['action'] == 1).sum()),
                'scale_up': int((df['action'] == 2).sum())
            },
            'total_steps': len(df),
            'total_episodes': int(df['episode'].max() + 1) if 'episode' in df.columns else 1
        }
        
        return metrics
    
    @staticmethod
    def compare_with_baseline(rl_metrics, baseline_metrics):
        """Compare RL metrics with baseline"""
        comparison = {}
        
        for key in rl_metrics.keys():
            if key in baseline_metrics and isinstance(rl_metrics[key], (int, float)):
                rl_val = rl_metrics[key]
                base_val = baseline_metrics[key]
                
                if base_val != 0:
                    improvement = ((rl_val - base_val) / abs(base_val)) * 100
                else:
                    improvement = 0
                
                comparison[key] = {
                    'rl': rl_val,
                    'baseline': base_val,
                    'improvement': improvement,
                    'better': 'rl' if improvement > 0 else 'baseline'
                }
        
        return comparison
    
    @staticmethod
    def export_to_csv(history, filename):
        """Export history data to CSV"""
        if not history:
            return False
        
        try:
            df = pd.DataFrame(history)
            df.to_csv(filename, index=False)
            return True
        except Exception as e:
            print(f"Error exporting to CSV: {e}")
            return False
    
    @staticmethod
    def export_to_json(history, filename):
        """Export history data to JSON"""
        if not history:
            return False
        
        try:
            with open(filename, 'w') as f:
                json.dump(history, f, indent=2)
            return True
        except Exception as e:
            print(f"Error exporting to JSON: {e}")
            return False
    
    @staticmethod
    def generate_insights(metrics, comparison):
        """Generate insights from metrics and comparison"""
        insights = []
        
        # Check reward improvement
        if 'avg_reward' in comparison:
            imp = comparison['avg_reward']['improvement']
            if imp > 30:
                insights.append({
                    'title': 'Excellent Reward Improvement',
                    'content': f'RL agent achieved {imp:.1f}% better reward than baseline',
                    'severity': 'high',
                    'type': 'positive'
                })
        
        # Check latency
        if 'avg_latency' in comparison:
            imp = comparison['avg_latency']['improvement']
            if imp < -30:  # Negative improvement means lower latency (good)
                insights.append({
                    'title': 'Significant Latency Reduction',
                    'content': f'Latency reduced by {abs(imp):.1f}% compared to baseline',
                    'severity': 'high',
                    'type': 'positive'
                })
        
        # Check SLA violations
        if metrics.get('sla_violations', 0) == 0:
            insights.append({
                'title': 'Perfect SLA Compliance',
                'content': 'No SLA violations detected in the simulation',
                'severity': 'medium',
                'type': 'positive'
            })
        
        # Check action distribution
        action_dist = metrics.get('action_distribution', {})
        total_actions = sum(action_dist.values())
        if total_actions > 0:
            no_action_pct = (action_dist.get('no_action', 0) / total_actions) * 100
            if no_action_pct > 80:
                insights.append({
                    'title': 'Conservative Scaling Strategy',
                    'content': f'Agent chooses "No Action" {no_action_pct:.1f}% of the time',
                    'severity': 'low',
                    'type': 'info'
                })
        
        return insights
    
    @staticmethod
    def prepare_chart_data(history, window_size=50):
        """Prepare data for charts"""
        if not history:
            return {}
        
        df = pd.DataFrame(history)
        
        # Calculate rolling averages
        df['reward_ma'] = df['reward'].rolling(window=window_size).mean()
        df['latency_ma'] = df['latency'].rolling(window=window_size).mean()
        df['cost_ma'] = df['step_cost'].rolling(window=window_size).mean()
        
        # Group by episode if available
        episode_data = {}
        if 'episode' in df.columns:
            for episode in df['episode'].unique():
                ep_df = df[df['episode'] == episode]
                episode_data[int(episode)] = {
                    'avg_reward': float(ep_df['reward'].mean()),
                    'avg_latency': float(ep_df['latency'].mean()),
                    'total_cost': float(ep_df['step_cost'].sum()),
                    'steps': len(ep_df)
                }
        
        chart_data = {
            'timeline': {
                'steps': df['step'].tolist()[-500:],  # Last 500 steps
                'rewards': df['reward'].tolist()[-500:],
                'latencies': df['latency'].tolist()[-500:],
                'costs': df['step_cost'].tolist()[-500:],
                'queues': df['queue'].tolist()[-500:],
                'instances': df['instances'].tolist()[-500:]
            },
            'moving_averages': {
                'steps': df['step'].tolist()[-200:],
                'reward_ma': df['reward_ma'].dropna().tolist()[-200:],
                'latency_ma': df['latency_ma'].dropna().tolist()[-200:],
                'cost_ma': df['cost_ma'].dropna().tolist()[-200:]
            },
            'episodes': episode_data,
            'distribution': {
                'latency_bins': np.histogram(df['latency'], bins=10)[0].tolist(),
                'cost_bins': np.histogram(df['step_cost'], bins=10)[0].tolist(),
                'queue_bins': np.histogram(df['queue'], bins=10)[0].tolist()
            }
        }
        
        return chart_data