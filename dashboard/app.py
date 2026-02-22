"""
Flask application for RL Digital Twin Dashboard
Fixed version with proper endpoint definitions
"""
import os
import sys
import json
import threading
import time
from datetime import datetime
from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit
import numpy as np

# Add parent directory to path to import existing modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import existing modules
from config import config
from environment.pos_env import POSEnv
from agent.dqn_agent import DQNAgent
from baseline.rule_based_policy import RuleBasedPolicy

# Initialize Flask app
app = Flask(__name__, static_folder='static', template_folder='templates')
app.config['SECRET_KEY'] = 'rl_digital_twin_secret_key'
socketio = SocketIO(app, cors_allowed_origins="*")

# Global simulation state
simulation_state = {
    'running': False,
    'current_step': 0,
    'current_episode': 0,
    'metrics': None,
    'history': [],
    'agent': None,
    'env': None,
    'baseline': None
}

def get_safe_metrics():
    """Return safe default metrics"""
    return {
        'step': 0,
        'episode': 0,
        'action': 1,  # Default: no action
        'reward': 0.0,
        'instances': config.INITIAL_INSTANCES,
        'queue': 0,
        'latency': 0.0,
        'step_cost': 0.0,
        'sla_violations': 0,
        'transactions_arrived': 0,
        'processed': 0,
        'timestamp': datetime.now().strftime("%H:%M:%S")
    }

def init_simulation():
    """Initialize simulation components"""
    if simulation_state['agent'] is None:
        try:
            # Load trained RL agent
            simulation_state['env'] = POSEnv()
            simulation_state['agent'] = DQNAgent(config.STATE_DIM, config.ACTION_DIM)
            
            # Try to load trained model
            model_path = 'checkpoints/dqn_agent_final.pth'
            if os.path.exists(model_path):
                simulation_state['agent'].load(model_path)
                simulation_state['agent'].epsilon = 0.01  # Minimal exploration
                print(f"✓ Loaded trained model from {model_path}")
            else:
                print("⚠ No trained model found, using untrained agent")
            
            # Initialize baseline
            simulation_state['baseline'] = RuleBasedPolicy()
            
            return True
        except Exception as e:
            print(f"❌ Error initializing simulation: {e}")
            return False
    
    return True

def run_simulation_step():
    """Run a single simulation step"""
    if not simulation_state['running']:
        return
    
    try:
        # Get current state
        env = simulation_state['env']
        agent = simulation_state['agent']
        
        # Reset if episode is done
        if simulation_state['current_step'] >= config.MAX_STEPS_PER_EPISODE:
            state, _ = env.reset()
            simulation_state['current_step'] = 0
            simulation_state['current_episode'] += 1
        else:
            state = env.simulator.get_state()
        
        # RL agent selects action
        action = agent.select_action(state, eval_mode=True)
        
        # Execute step
        next_state, reward, done, truncated, info = env.step(action)
        
        # Get baseline action for comparison
        baseline_action = simulation_state['baseline'].select_action(state)
        
        # Prepare metrics
        metrics = {
            'step': simulation_state['current_step'],
            'episode': simulation_state['current_episode'],
            'action': int(action),
            'baseline_action': int(baseline_action),
            'reward': float(reward),
            'instances': int(info['metrics']['instances']),
            'queue': int(info['metrics']['queue']),
            'latency': float(info['metrics']['latency']),
            'step_cost': float(info['metrics']['step_cost']),
            'sla_violations': int(info['metrics']['sla_violations']),
            'transactions_arrived': int(info['metrics']['transactions_arrived']),
            'processed': int(info['metrics']['processed']),
            'timestamp': datetime.now().strftime("%H:%M:%S.%f")[:-3]
        }
        
        # Update state
        simulation_state['current_step'] += 1
        simulation_state['metrics'] = metrics
        simulation_state['history'].append(metrics)
        
        # Keep history manageable
        if len(simulation_state['history']) > 1000:
            simulation_state['history'] = simulation_state['history'][-1000:]
        
        # Emit update via WebSocket
        socketio.emit('simulation_update', metrics)
        
        # Emit aggregated metrics every 10 steps
        if simulation_state['current_step'] % 10 == 0:
            emit_aggregated_metrics()
        
    except Exception as e:
        print(f"Simulation error: {e}")
        simulation_state['running'] = False
        socketio.emit('error', {'message': f'Simulation error: {str(e)}'})

def emit_aggregated_metrics():
    """Emit aggregated performance metrics"""
    if len(simulation_state['history']) < 10:
        return
    
    try:
        recent_history = simulation_state['history'][-100:]
        
        aggregated = {
            'avg_latency': float(np.mean([h['latency'] for h in recent_history])),
            'total_cost': float(np.sum([h['step_cost'] for h in recent_history])),
            'sla_violation_rate': float(np.sum([h['sla_violations'] for h in recent_history]) / len(recent_history)),
            'avg_instances': float(np.mean([h['instances'] for h in recent_history])),
            'avg_queue': float(np.mean([h['queue'] for h in recent_history])),
            'throughput': float(np.mean([h['processed'] for h in recent_history])),
            'action_distribution': {
                'scale_down': int(len([h for h in recent_history if h['action'] == 0])),
                'no_action': int(len([h for h in recent_history if h['action'] == 1])),
                'scale_up': int(len([h for h in recent_history if h['action'] == 2]))
            }
        }
        
        socketio.emit('aggregated_update', aggregated)
    except Exception as e:
        print(f"Error emitting aggregated metrics: {e}")

def simulation_worker():
    """Background worker for simulation"""
    while True:
        if simulation_state['running']:
            run_simulation_step()
            time.sleep(0.5)  # Control simulation speed
        else:
            time.sleep(0.1)

# Start simulation worker thread
simulation_thread = threading.Thread(target=simulation_worker, daemon=True)
simulation_thread.start()

# Flask Routes
@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('index.html')

@app.route('/simulation')
def simulation_view():
    """Live simulation view"""
    return render_template('simulation.html')

@app.route('/analysis')
def analysis_view():
    """Historical analysis view"""
    return render_template('analysis.html')

@app.route('/api/status')
def get_status():
    """Get current simulation status"""
    return jsonify({
        'running': simulation_state['running'],
        'current_step': simulation_state['current_step'],
        'current_episode': simulation_state['current_episode'],
        'metrics': simulation_state['metrics'] or get_safe_metrics()
    })

@app.route('/api/control', methods=['POST'])
def control_simulation():
    """Control simulation (start/stop/reset)"""
    try:
        data = request.json
        if not data:
            return jsonify({'error': 'No data provided'}), 400
            
        action = data.get('action', '')
        
        if action == 'start':
            if init_simulation():
                simulation_state['running'] = True
                return jsonify({'status': 'started', 'message': 'Simulation started'})
            else:
                return jsonify({'error': 'Failed to initialize simulation'}), 500
        
        elif action == 'stop':
            simulation_state['running'] = False
            return jsonify({'status': 'stopped', 'message': 'Simulation stopped'})
        
        elif action == 'reset':
            simulation_state['running'] = False
            simulation_state['current_step'] = 0
            simulation_state['current_episode'] = 0
            simulation_state['history'] = []
            simulation_state['metrics'] = None
            if simulation_state['env']:
                simulation_state['env'].reset()
            return jsonify({'status': 'reset', 'message': 'Simulation reset'})
        
        elif action == 'step':
            if init_simulation():
                run_simulation_step()
                return jsonify({
                    'status': 'step_executed', 
                    'message': 'Step executed',
                    'metrics': simulation_state['metrics'] or get_safe_metrics()
                })
            else:
                return jsonify({'error': 'Failed to initialize simulation'}), 500
        
        return jsonify({'error': 'Invalid action'}), 400
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/history')
def get_history():
    """Get simulation history"""
    try:
        return jsonify({
            'history': simulation_state['history'][-100:],  # Last 100 steps
            'summary': {
                'total_steps': len(simulation_state['history']),
                'total_episodes': simulation_state['current_episode']
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/config')
def get_config():
    """Get configuration"""
    try:
        config_dict = {k: v for k, v in vars(config).items() if not k.startswith('__')}
        return jsonify(config_dict)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# WebSocket Events
@socketio.on('connect')
def handle_connect():
    print('✅ Client connected')
    emit('connection_response', {'status': 'connected', 'timestamp': datetime.now().isoformat()})

@socketio.on('disconnect')
def handle_disconnect():
    print('❌ Client disconnected')

@socketio.on('control')
def handle_control(data):
    """Handle control commands via WebSocket"""
    try:
        action = data.get('action', '')
        if action == 'start':
            if init_simulation():
                simulation_state['running'] = True
                emit('control_response', {'action': 'started', 'success': True})
            else:
                emit('control_response', {'action': 'started', 'success': False, 'error': 'Initialization failed'})
        elif action == 'stop':
            simulation_state['running'] = False
            emit('control_response', {'action': 'stopped', 'success': True})
        elif action == 'reset':
            simulation_state['running'] = False
            simulation_state['current_step'] = 0
            simulation_state['current_episode'] = 0
            simulation_state['history'] = []
            simulation_state['metrics'] = None
            emit('control_response', {'action': 'reset', 'success': True})
    except Exception as e:
        emit('control_response', {'action': 'error', 'success': False, 'error': str(e)})

if __name__ == '__main__':
    print("=" * 60)
    print("RL Digital Twin Dashboard")
    print("=" * 60)
    print("\nStarting dashboard server...")
    print("Dashboard available at: http://localhost:5000")
    print("\nPress Ctrl+C to stop the server")
    print("-" * 60)
    
    socketio.run(app, debug=True, port=5000, use_reloader=False)