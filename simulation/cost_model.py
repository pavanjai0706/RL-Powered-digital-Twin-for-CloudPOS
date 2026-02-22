"""
Calculates operational costs based on resource usage
Models cloud pricing with per-instance and per-transaction costs
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import config

class CostModel:
    def __init__(self):
        self.cost_per_instance = config.COST_PER_INSTANCE_PER_STEP
        self.cost_per_transaction = config.COST_PER_TRANSACTION
        self.sla_penalty = config.SLA_VIOLATION_PENALTY
        
    def calculate_cost(self, active_instances, transactions_processed, sla_violations):
        """
        Calculate total cost for this timestep
        Includes infrastructure cost + transaction cost + SLA penalties
        """
        instance_cost = active_instances * self.cost_per_instance
        transaction_cost = transactions_processed * self.cost_per_transaction
        sla_cost = sla_violations * self.sla_penalty
        
        total_cost = instance_cost + transaction_cost + sla_cost
        cost_breakdown = {
            'instance_cost': instance_cost,
            'transaction_cost': transaction_cost,
            'sla_cost': sla_cost,
            'total_cost': total_cost
        }
        
        return total_cost, cost_breakdown