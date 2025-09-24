import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { 
  Search, 
  Upload, 
  BookOpen, 
  Activity,
  Settings,
  Zap,
  Brain,
  Database,
  Shield,
  Sparkles
} from 'lucide-react';

// Import new enhanced components
import SearchInterface from './components/SearchInterface';
import { ResponseDisplay, LoadingResponse } from './components/ResponseDisplay';
import FileUploadZone from './components/FileUploadZone';
import SystemDashboard from './components/SystemDashboard';

const API_BASE = 'http://localhost:8000';

function App() {
  const [activeTab, setActiveTab] = useState('query');
  const [isLoading, setIsLoading] = useState(false);
  const [response, setResponse] = useState(null);
  const [currentQuery, setCurrentQuery] = useState('');
  const [systemHealth, setSystemHealth] = useState(null);
  const [systemStats, setSystemStats] = useState(null);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [documentList, setDocumentList] = useState(null);
  const [connectionStatus, setConnectionStatus] = useState('connecting');
  const [queryHistory, setQueryHistory] = useState([]);

  // Enhanced health check and stats refresh
  useEffect(() => {
    checkSystemHealth();
    loadSystemStats();
    loadDocuments();
    
    const interval = setInterval(() => {
      checkSystemHealth();
      if (activeTab === 'dashboard') {
        loadSystemStats();
      }
      if (activeTab === 'documents') {
        loadDocuments();
      }
    }, 30000);

    return () => clearInterval(interval);
  }, [activeTab]);

  const checkSystemHealth = async () => {
    try {
      const response = await axios.get(`${API_BASE}/health`, { timeout: 5000 });
      setSystemHealth(response.data);
      setConnectionStatus('connected');
    } catch (error) {
      console.error('Health check failed:', error);
      setConnectionStatus('disconnected');
      setSystemHealth({
        status: 'unhealthy',
        components: {
          vector_store: 'unhealthy',
          cache: 'unhealthy',
          llm: 'unhealthy'
        }
      });
    }
  };

  const loadSystemStats = async () => {
    try {
      const response = await axios.get(`${API_BASE}/stats`);
      setSystemStats(response.data);
    } catch (error) {
      console.error('Failed to load stats:', error);
    }
  };

  const loadDocuments = async () => {
    try {
      const response = await axios.get(`${API_BASE}/documents`);
      setDocumentList(response.data);
    } catch (error) {
      console.error('Failed to load documents:', error);
      setDocumentList({ documents: [], total_count: 0, total_size_mb: 0 });
    }
  };

  const handleQuery = async (query, options = {}) => {
    if (!query.trim()) return;

    setCurrentQuery(query);
    setIsLoading(true);
    setResponse(null);

    const requestData = {
      query: query,
      response_type: "default",
      include_sources: options.includeSources !== false,
      max_results: options.maxResults || 5
    };

    try {
      const response = await axios.post(`${API_BASE}/query`, requestData);
      const result = {
        ...response.data,
        id: Math.random().toString(36).substr(2, 9),
        timestamp: new Date().toISOString(),
        // Ensure sources is always an array
        sources: Array.isArray(response.data.sources) ? response.data.sources : [],
        // Ensure required fields exist
        processing_time: response.data.processing_time || 0,
        confidence_score: response.data.confidence_score || 0,
        from_cache: response.data.from_cache || false
      };
      
      setResponse(result);
      
      // Add to query history
      setQueryHistory(prev => [
        { query, response: result, timestamp: new Date().toISOString() },
        ...prev.slice(0, 9) // Keep last 10 queries
      ]);

    } catch (error) {
      console.error('Query error:', error);
      setResponse({
        response: `Error: ${error.response?.data?.detail || error.message}`,
        error: true,
        processing_time: 0,
        confidence_score: 0,
        sources: [],
        from_cache: false,
        timestamp: new Date().toISOString(),
        id: Math.random().toString(36).substr(2, 9)
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleFileUpload = async (files) => {
    for (const file of files) {
      const formData = new FormData();
      formData.append('file', file);

      try {
        setUploadProgress(10);
        const response = await axios.post(`${API_BASE}/upload`, formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
          onUploadProgress: (progressEvent) => {
            const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
            setUploadProgress(progress);
          },
        });

        // Refresh data after successful upload
        setTimeout(() => {
          checkSystemHealth();
          loadSystemStats();
          loadDocuments();
        }, 1000);

        return response.data;

      } catch (error) {
        throw new Error(error.response?.data?.detail || 'Upload failed');
      } finally {
        setUploadProgress(0);
      }
    }
  };

  const handleFeedback = (type, responseId) => {
    console.log(`Feedback ${type} for response ${responseId}`);
    // Here you could send feedback to your backend
  };

  const getConnectionStatusColor = () => {
    switch (connectionStatus) {
      case 'connected': return '#28a745';
      case 'disconnected': return '#dc3545';
      default: return '#ffc107';
    }
  };

  const getSystemHealthScore = () => {
    if (!systemHealth) return 0;
    
    const components = systemHealth.components || {};
    const healthyCount = Object.values(components).filter(status => status === 'healthy').length;
    const totalCount = Object.keys(components).length;
    
    if (totalCount === 0) return 0;
    return Math.round((healthyCount / totalCount) * 100);
  };

  const renderHeader = () => (
    <div className="header">
      <div className="header-content">
        <h1>🏛️ Nepal Constitution RAG Platform</h1>
        <p>Advanced AI-Powered Constitutional Analysis System</p>
        <p className="subtitle">
          Full-Featured RAG with Vector Search, Document Processing & Intelligent Responses
        </p>
        
        <div className="system-status-indicator" style={{ marginTop: '20px' }}>
          <div className="status-pill">
            <div 
              className="status-dot"
              style={{ backgroundColor: getConnectionStatusColor() }}
            ></div>
            <span>System {connectionStatus} • Health: {getSystemHealthScore()}%</span>
          </div>
        </div>
      </div>
    </div>
  );

  const renderQuickStats = () => (
    <div className="quick-stats-bar">
      <div className="quick-stat">
        <Database size={16} />
        <div className="stat-content">
          <div className="stat-value">{systemStats?.vector_store?.points_count || 0}</div>
          <div className="stat-label">Documents Indexed</div>
        </div>
      </div>
      <div className="quick-stat">
        <Brain size={16} />
        <div className="stat-content">
          <div className="stat-value">{systemStats?.llm?.total_queries || 0}</div>
          <div className="stat-label">Questions Answered</div>
        </div>
      </div>
      <div className="quick-stat">
        <Zap size={16} />
        <div className="stat-content">
          <div className="stat-value">{((systemStats?.cache?.hit_rate || 0) * 100).toFixed(1)}%</div>
          <div className="stat-label">Cache Efficiency</div>
        </div>
      </div>
      <div className="quick-stat">
        <Shield size={16} />
        <div className="stat-content">
          <div className="stat-value">{systemHealth?.status || 'Unknown'}</div>
          <div className="stat-label">System Health</div>
        </div>
      </div>
    </div>
  );

  const renderTabs = () => (
    <div className="enhanced-tabs">
      <button 
        className={`enhanced-tab ${activeTab === 'query' ? 'active' : ''}`}
        onClick={() => setActiveTab('query')}
      >
        <Search size={20} />
        <div className="tab-content">
          <span className="tab-title">Query System</span>
          <span className="tab-subtitle">Ask constitutional questions</span>
        </div>
      </button>
      
      <button 
        className={`enhanced-tab ${activeTab === 'upload' ? 'active' : ''}`}
        onClick={() => setActiveTab('upload')}
      >
        <Upload size={20} />
        <div className="tab-content">
          <span className="tab-title">Document Upload</span>
          <span className="tab-subtitle">Add new documents</span>
        </div>
      </button>
      
      <button 
        className={`enhanced-tab ${activeTab === 'dashboard' ? 'active' : ''}`}
        onClick={() => setActiveTab('dashboard')}
      >
        <Activity size={20} />
        <div className="tab-content">
          <span className="tab-title">System Dashboard</span>
          <span className="tab-subtitle">Performance metrics</span>
        </div>
      </button>
      
      <button 
        className={`enhanced-tab ${activeTab === 'documents' ? 'active' : ''}`}
        onClick={() => setActiveTab('documents')}
      >
        <BookOpen size={20} />
        <div className="tab-content">
          <span className="tab-title">Document Library</span>
          <span className="tab-subtitle">Manage your files</span>
        </div>
      </button>
    </div>
  );

  const renderQueryTab = () => (
    <div className="enhanced-tab-content">
      <SearchInterface onQuery={handleQuery} isLoading={isLoading} />
      
      {isLoading && <LoadingResponse query={currentQuery} />}
      
      {response && !isLoading && (
        <ResponseDisplay 
          response={response} 
          query={currentQuery}
          onFeedback={handleFeedback}
        />
      )}
      
      {queryHistory.length > 0 && !isLoading && !response && (
        <div className="query-history">
          <h3>
            <Sparkles size={20} />
            Recent Queries
          </h3>
          <div className="history-list">
            {queryHistory.slice(0, 3).map((item, index) => (
              <button
                key={index}
                className="history-item"
                onClick={() => handleQuery(item.query)}
              >
                <div className="history-query">{item.query}</div>
                <div className="history-meta">
                  {new Date(item.timestamp).toLocaleDateString()} • 
                  {Math.round(item.response.processing_time * 1000)}ms
                </div>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );

  const renderUploadTab = () => (
    <div className="enhanced-tab-content">
      <FileUploadZone 
        onUpload={handleFileUpload}
        isUploading={uploadProgress > 0}
        uploadProgress={uploadProgress}
      />
    </div>
  );

  const renderDashboardTab = () => (
    <div className="enhanced-tab-content">
      <SystemDashboard 
        systemHealth={systemHealth}
        systemStats={systemStats}
        onRefresh={() => {
          checkSystemHealth();
          loadSystemStats();
        }}
      />
    </div>
  );

  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const getFileIcon = (fileType) => {
    switch (fileType.toLowerCase()) {
      case '.pdf': return '📄';
      case '.txt': return '📝';
      case '.docx':
      case '.doc': return '📘';
      default: return '📋';
    }
  };

  const renderDocumentsTab = () => (
    <div className="enhanced-tab-content">
      <div className="documents-header">
        <h2>
          <BookOpen size={24} />
          Document Library
        </h2>
        <p>Manage and explore your uploaded constitutional documents</p>
      </div>
      
      {documentList ? (
        <>
          <div className="documents-summary">
            <div className="summary-card">
              <div className="summary-value">{documentList.total_count}</div>
              <div className="summary-label">Total Documents</div>
            </div>
            <div className="summary-card">
              <div className="summary-value">{documentList.total_size_mb.toFixed(2)} MB</div>
              <div className="summary-label">Total Size</div>
            </div>
            <div className="summary-card">
              <div className="summary-value">
                {systemStats?.vector_store?.points_count || 0}
              </div>
              <div className="summary-label">Vector Chunks</div>
            </div>
          </div>
          
          <div className="documents-grid">
            {documentList.documents.length > 0 ? (
              documentList.documents.map((doc, index) => (
                <div key={index} className="document-card">
                  <div className="document-header">
                    <div className="document-icon-large">
                      {getFileIcon(doc.file_type)}
                    </div>
                    <div className="document-actions">
                      <button className="action-button" title="Document info">
                        <Settings size={16} />
                      </button>
                    </div>
                  </div>
                  
                  <div className="document-body">
                    <h4 className="document-title">{doc.filename}</h4>
                    <div className="document-metadata">
                      <span className="metadata-item">
                        <strong>Size:</strong> {formatFileSize(doc.size)}
                      </span>
                      <span className="metadata-item">
                        <strong>Type:</strong> {doc.file_type.toUpperCase()}
                      </span>
                      <span className="metadata-item">
                        <strong>Uploaded:</strong> {new Date(doc.uploaded_at).toLocaleDateString()}
                      </span>
                    </div>
                  </div>
                  
                  <div className="document-footer">
                    <div className="processing-status">
                      <div className="status-indicator success"></div>
                      <span>Processed & Indexed</span>
                    </div>
                  </div>
                </div>
              ))
            ) : (
              <div className="empty-state">
                <Database size={48} />
                <h3>No documents uploaded yet</h3>
                <p>Upload constitutional documents to start building your knowledge base</p>
                <button 
                  className="upload-cta-btn"
                  onClick={() => setActiveTab('upload')}
                >
                  <Upload size={16} />
                  Upload Documents
                </button>
              </div>
            )}
          </div>
        </>
      ) : (
        <div className="loading-documents">
          <div className="loading-spinner-large"></div>
          <p>Loading document library...</p>
        </div>
      )}
    </div>
  );

  return (
    <div className="enhanced-container">
      {renderHeader()}
      
      <div className="main-content">
        {renderQuickStats()}
        {renderTabs()}

        <div className="tab-content-area">
          {activeTab === 'query' && renderQueryTab()}
          {activeTab === 'upload' && renderUploadTab()}
          {activeTab === 'dashboard' && renderDashboardTab()}
          {activeTab === 'documents' && renderDocumentsTab()}
        </div>
      </div>
    </div>
  );
}

export default App;