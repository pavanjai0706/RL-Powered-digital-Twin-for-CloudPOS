#!/usr/bin/env python3
"""
Fix HTML template with correct element IDs
"""
import os

html_path = os.path.join('dashboard', 'templates', 'index.html')

# Read current HTML
with open(html_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Check if metricsGrid exists
if 'id="metricsGrid"' in content:
    print("✅ metricsGrid found in HTML")
else:
    print("❌ metricsGrid NOT found - replacing entire section")
    # Find and replace the metrics section
    if '<div class="metrics-grid"' in content:
        # Replace with correct HTML
        new_metrics_html = '''        <!-- Metrics Overview -->
        <div class="metrics-grid" id="metricsGrid">
            <!-- Latency Card -->
            <div class="metric-card">
                <div class="metric-header">
                    <div class="metric-label">
                        <i class="fas fa-clock"></i>
                        Latency
                    </div>
                    <div class="metric-trend" id="latencyTrend">
                        <i class="fas fa-minus"></i>
                        <span>0%</span>
                    </div>
                </div>
                <div class="metric-number" id="latencyValue">0.000s</div>
                <div class="metric-subtitle" id="latencySubtitle">Waiting for data...</div>
            </div>
            
            <!-- Cost Card -->
            <div class="metric-card">
                <div class="metric-header">
                    <div class="metric-label">
                        <i class="fas fa-dollar-sign"></i>
                        Cost
                    </div>
                    <div class="metric-trend" id="costTrend">
                        <i class="fas fa-minus"></i>
                        <span>0%</span>
                    </div>
                </div>
                <div class="metric-number" id="costValue">$0.00</div>
                <div class="metric-subtitle" id="costSubtitle">Waiting for data...</div>
            </div>
            
            <!-- Instances Card -->
            <div class="metric-card">
                <div class="metric-header">
                    <div class="metric-label">
                        <i class="fas fa-server"></i>
                        Instances
                    </div>
                    <div class="metric-trend" id="instancesTrend">
                        <i class="fas fa-minus"></i>
                        <span>0%</span>
                    </div>
                </div>
                <div class="metric-number" id="instancesValue">0</div>
                <div class="metric-subtitle" id="instancesSubtitle">Waiting for data...</div>
            </div>
            
            <!-- Queue Card -->
            <div class="metric-card">
                <div class="metric-header">
                    <div class="metric-label">
                        <i class="fas fa-list"></i>
                        Queue
                    </div>
                    <div class="metric-trend" id="queueTrend">
                        <i class="fas fa-minus"></i>
                        <span>0%</span>
                    </div>
                </div>
                <div class="metric-number" id="queueValue">0</div>
                <div class="metric-subtitle" id="queueSubtitle">Waiting for data...</div>
            </div>
            
            <!-- Throughput Card -->
            <div class="metric-card">
                <div class="metric-header">
                    <div class="metric-label">
                        <i class="fas fa-activity"></i>
                        Throughput
                    </div>
                    <div class="metric-trend" id="throughputTrend">
                        <i class="fas fa-minus"></i>
                        <span>0%</span>
                    </div>
                </div>
                <div class="metric-number" id="throughputValue">0 txn/s</div>
                <div class="metric-subtitle" id="throughputSubtitle">Waiting for data...</div>
            </div>
            
            <!-- SLA Compliance Card -->
            <div class="metric-card">
                <div class="metric-header">
                    <div class="metric-label">
                        <i class="fas fa-shield-check"></i>
                        SLA Compliance
                    </div>
                    <div class="metric-trend" id="slaTrend">
                        <i class="fas fa-minus"></i>
                        <span>0%</span>
                    </div>
                </div>
                <div class="metric-number" id="slaValue">100%</div>
                <div class="metric-subtitle" id="slaSubtitle">Compliant</div>
            </div>
        </div>'''
        
        # Simple replacement for demo - you might need to adjust based on your actual HTML
        content = content.replace('<div class="metrics-grid" id="metricsGrid">', new_metrics_html)
    
# Check for canvas elements
if 'id="performanceChart"' not in content:
    print("⚠ Adding missing canvas elements")
    # Add canvas elements after chart containers
    content = content.replace(
        '<div class="chart-container">',
        '<div class="chart-container">\n                    <canvas id="performanceChart"></canvas>'
    )

# Write back
with open(html_path, 'w', encoding='utf-8') as f:
    f.write(content)

print("✅ HTML fixed. Please restart the dashboard and refresh the browser (Ctrl+F5)")