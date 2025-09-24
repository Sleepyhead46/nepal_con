import React, { useState, useEffect } from 'react';
import { 
  Activity, 
  TrendingUp, 
  Database, 
  Zap, 
  Clock, 
  BarChart3, 
  PieChart, 
  Users,
  Server,
  Cpu,
  HardDrive,
  Wifi,
  AlertTriangle,
  CheckCircle,
  XCircle
} from 'lucide-react';

const SystemDashboard = ({ systemHealth, systemStats, onRefresh }) => {
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [refreshInterval, setRefreshInterval] = useState(30000);

  useEffect(() => {
    if (autoRefresh) {
      const interval = setInterval(onRefresh, refreshInterval);
      return () => clearInterval(interval);
    }
  }, [autoRefresh, refreshInterval, onRefresh]);

  const getHealthStatusIcon = (status) => {
    switch (status) {
      case 'healthy':
        return <CheckCircle size={20} className="health-icon healthy" />;
      case 'degraded':
        return <AlertTriangle size={20} className="health-icon degraded" />;
      case 'unhealthy':
        return <XCircle size={20} className="health-icon unhealthy" />;
      default:
        return <Server size={20} className="health-icon unknown" />;
    }
  };

  const getHealthColor = (status) => {
    switch (status) {
      case 'healthy': return '#28a745';
      case 'degraded': return '#ffc107';
      case 'unhealthy': return '#dc3545';
      default: return '#6c757d';
    }
  };

  const formatUptime = (seconds) => {
    const days = Math.floor(seconds / 86400);
    const hours = Math.floor((seconds % 86400) / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    return `${days}d ${hours}h ${minutes}m`;
  };

  const calculatePerformanceScore = () => {
    if (!systemStats) return 0;
    
    const cacheHitRate = systemStats.cache?.hit_rate || 0;
    const avgResponseTime = systemStats.response_generator?.avg_response_time || 5;
    const systemHealth = systemStats.health === 'healthy' ? 1 : 0.5;
    
    const score = (cacheHitRate * 40) + 
                  ((5 - Math.min(avgResponseTime, 5)) / 5 * 40) + 
                  (systemHealth * 20);
    
    return Math.round(score);
  };

  return (
    <div className="system-dashboard">
      <div className="dashboard-header">
        <div className="dashboard-title">
          <Activity size={24} />
          <h2>System Dashboard</h2>
        </div>
        <div className="dashboard-controls">
          <label className="auto-refresh-toggle">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(e) => setAutoRefresh(e.target.checked)}
            />
            <span>Auto-refresh</span>
          </label>
          <button className="refresh-btn" onClick={onRefresh}>
            <Activity size={16} />
            Refresh
          </button>
        </div>
      </div>

      {/* System Health Overview */}
      <div className="health-overview">
        <div className="health-card main">
          <div className="health-status">
            {getHealthStatusIcon(systemHealth?.status)}
            <div className="status-info">
              <div className="status-text">
                System Status: <span className="status-value">{systemHealth?.status || 'Unknown'}</span>
              </div>
              <div className="status-subtitle">
                Performance Score: {calculatePerformanceScore()}%
              </div>
            </div>
          </div>
          <div className="health-indicator">
            <div 
              className="health-circle"
              style={{ 
                borderColor: getHealthColor(systemHealth?.status),
                background: `conic-gradient(${getHealthColor(systemHealth?.status)} ${calculatePerformanceScore()}%, #e9ecef 0)`
              }}
            >
              <span>{calculatePerformanceScore()}%</span>
            </div>
          </div>
        </div>

        <div className="component-health">
          {systemHealth?.components && Object.entries(systemHealth.components).map(([component, status]) => (
            <div key={component} className="component-card">
              {getHealthStatusIcon(status)}
              <div className="component-info">
                <div className="component-name">{component.replace('_', ' ').toUpperCase()}</div>
                <div className="component-status">{status}</div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Performance Metrics */}
      <div className="metrics-section">
        <h3>
          <BarChart3 size={20} />
          Performance Metrics
        </h3>
        
        <div className="metrics-grid">
          {/* Vector Store Metrics */}
          <div className="metric-group">
            <h4>
              <Database size={16} />
              Vector Store
            </h4>
            <div className="metric-cards">
              <div className="metric-card">
                <div className="metric-icon">
                  <HardDrive size={20} />
                </div>
                <div className="metric-data">
                  <div className="metric-value">{systemStats?.vector_store?.points_count || 0}</div>
                  <div className="metric-label">Documents</div>
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-icon">
                  <Server size={20} />
                </div>
                <div className="metric-data">
                  <div className="metric-value">{systemStats?.vector_store?.collections_count || 0}</div>
                  <div className="metric-label">Collections</div>
                </div>
              </div>
            </div>
          </div>

          {/* Cache Performance */}
          <div className="metric-group">
            <h4>
              <Zap size={16} />
              Cache Performance
            </h4>
            <div className="metric-cards">
              <div className="metric-card">
                <div className="metric-icon">
                  <TrendingUp size={20} />
                </div>
                <div className="metric-data">
                  <div className="metric-value">{((systemStats?.cache?.hit_rate || 0) * 100).toFixed(1)}%</div>
                  <div className="metric-label">Hit Rate</div>
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-icon">
                  <Database size={20} />
                </div>
                <div className="metric-data">
                  <div className="metric-value">{systemStats?.cache?.current_size || 0}</div>
                  <div className="metric-label">Cache Size</div>
                </div>
              </div>
            </div>
          </div>

          {/* LLM Performance */}
          <div className="metric-group">
            <h4>
              <Cpu size={16} />
              AI Processing
            </h4>
            <div className="metric-cards">
              <div className="metric-card">
                <div className="metric-icon">
                  <Users size={20} />
                </div>
                <div className="metric-data">
                  <div className="metric-value">{systemStats?.llm?.total_queries || 0}</div>
                  <div className="metric-label">Total Queries</div>
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-icon">
                  <Clock size={20} />
                </div>
                <div className="metric-data">
                  <div className="metric-value">{(systemStats?.response_generator?.avg_response_time || 0).toFixed(2)}s</div>
                  <div className="metric-label">Avg Response</div>
                </div>
              </div>
            </div>
          </div>

          {/* Usage Statistics */}
          <div className="metric-group">
            <h4>
              <PieChart size={16} />
              Usage Statistics
            </h4>
            <div className="metric-cards">
              <div className="metric-card">
                <div className="metric-icon">
                  <Wifi size={20} />
                </div>
                <div className="metric-data">
                  <div className="metric-value">{(systemStats?.llm?.total_tokens_used || 0).toLocaleString()}</div>
                  <div className="metric-label">Tokens Used</div>
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-icon">
                  <TrendingUp size={20} />
                </div>
                <div className="metric-data">
                  <div className="metric-value">${((systemStats?.llm?.total_tokens_used || 0) * 0.000001).toFixed(4)}</div>
                  <div className="metric-label">Est. Cost</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* System Information */}
      <div className="system-info">
        <h3>System Information</h3>
        <div className="info-grid">
          <div className="info-item">
            <span className="info-label">LLM Model:</span>
            <span className="info-value">{systemStats?.llm?.model_name || 'Loading...'}</span>
          </div>
          <div className="info-item">
            <span className="info-label">Last Updated:</span>
            <span className="info-value">{new Date().toLocaleString()}</span>
          </div>
          <div className="info-item">
            <span className="info-label">Version:</span>
            <span className="info-value">v1.0.0</span>
          </div>
          <div className="info-item">
            <span className="info-label">Environment:</span>
            <span className="info-value">Production</span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default SystemDashboard;