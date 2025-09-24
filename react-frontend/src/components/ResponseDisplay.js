import React, { useState, useEffect } from 'react';
import { 
  MessageSquare, 
  Clock, 
  BookOpen, 
  TrendingUp, 
  Copy, 
  ThumbsUp, 
  ThumbsDown,
  Expand,
  Sparkles,
  Target,
  Zap
} from 'lucide-react';

const ResponseDisplay = ({ response, query, onFeedback }) => {
  const [isExpanded, setIsExpanded] = useState(false);
  const [showSources, setShowSources] = useState(true);
  const [copied, setCopied] = useState(false);
  const [feedback, setFeedback] = useState(null);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(response.response);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy:', err);
    }
  };

  const handleFeedback = (type) => {
    setFeedback(type);
    onFeedback && onFeedback(type, response.id);
  };

  const getConfidenceColor = (score) => {
    if (score >= 0.8) return '#28a745';
    if (score >= 0.6) return '#ffc107';
    return '#dc3545';
  };

  const getProcessingTimeColor = (time) => {
    if (time < 1000) return '#28a745';
    if (time < 3000) return '#ffc107';
    return '#dc3545';
  };

  return (
    <div className="response-container">
      <div className="response-card enhanced">
        <div className="response-header">
          <div className="response-meta">
            <div className="query-echo">
              <MessageSquare size={18} />
              <span>"{query.length > 100 ? query.substring(0, 100) + '...' : query}"</span>
            </div>
            <div className="processing-info">
              <div className="metric-pill">
                <Clock size={14} />
                <span style={{ color: getProcessingTimeColor(response.processing_time * 1000) }}>
                  {Math.round(response.processing_time * 1000)}ms
                </span>
              </div>
              <div className="metric-pill">
                <Target size={14} />
                <span style={{ color: getConfidenceColor(response.confidence_score) }}>
                  {Math.round(response.confidence_score * 100)}% confidence
                </span>
              </div>
              <div className="metric-pill">
                <TrendingUp size={14} />
                <span>{response.from_cache ? 'Cached' : 'Fresh'}</span>
              </div>
            </div>
          </div>
          
          <div className="response-actions">
            <button
              className={`action-btn ${copied ? 'success' : ''}`}
              onClick={handleCopy}
              title="Copy response"
            >
              <Copy size={16} />
              {copied ? 'Copied!' : 'Copy'}
            </button>
            <button
              className="action-btn"
              onClick={() => setIsExpanded(!isExpanded)}
              title={isExpanded ? 'Collapse' : 'Expand'}
            >
              <Expand size={16} />
              {isExpanded ? 'Collapse' : 'Expand'}
            </button>
          </div>
        </div>

        <div className={`response-content ${isExpanded ? 'expanded' : ''}`}>
          <div className="response-text">
            {response.response}
          </div>
          
          {response.sources && Array.isArray(response.sources) && response.sources.length > 0 && (
            <div className="sources-section">
              <div className="sources-header">
                <div className="sources-toggle">
                  <BookOpen size={18} />
                  <span>Source References ({response.sources.length})</span>
                  <button
                    className="toggle-btn"
                    onClick={() => setShowSources(!showSources)}
                  >
                    {showSources ? 'Hide' : 'Show'}
                  </button>
                </div>
              </div>
              
              {showSources && (
                <div className="sources-list">
                  {response.sources.map((source, index) => {
                    // Handle different source data structures with error protection
                    try {
                      const sourceText = typeof source === 'string' ? source : 
                                       source?.content || source?.text || source?.source || 
                                       'Source content not available';
                      const pageNumber = source?.page_number || source?.metadata?.page || 'N/A';
                      const relevanceScore = source?.relevance_score || source?.score || 0;
                      const chunkId = source?.chunk_id || '';
                      
                      return (
                        <div key={index} className="source-item">
                          <div className="source-number">{index + 1}</div>
                          <div className="source-content">
                            <div className="source-text">
                              {sourceText}
                            </div>
                            <div className="source-metadata">
                              <span>Page {pageNumber}</span>
                              {chunkId && (
                                <span>Chunk: {chunkId}</span>
                              )}
                              {relevanceScore > 0 && (
                                <span>Relevance: {Math.round(relevanceScore * 100)}%</span>
                              )}
                            </div>
                          </div>
                        </div>
                      );
                    } catch (error) {
                      console.error('Error rendering source:', error, source);
                      return (
                        <div key={index} className="source-item">
                          <div className="source-number">{index + 1}</div>
                          <div className="source-content">
                            <div className="source-text">
                              Error displaying source content
                            </div>
                          </div>
                        </div>
                      );
                    }
                  })}
                </div>
              )}
            </div>
          )}
        </div>

        <div className="response-footer">
          <div className="analysis-metrics">
            <div className="metric-grid">
              <div className="metric-item">
                <span className="metric-label">Response Length</span>
                <span className="metric-value">{response.response.length} chars</span>
              </div>
              <div className="metric-item">
                <span className="metric-label">Sources Used</span>
                <span className="metric-value">{Array.isArray(response.sources) ? response.sources.length : 0}</span>
              </div>
              <div className="metric-item">
                <span className="metric-label">Processing Mode</span>
                <span className="metric-value">{response.from_cache ? 'Cache Hit' : 'AI Generated'}</span>
              </div>
              <div className="metric-item">
                <span className="metric-label">Quality Score</span>
                <span className="metric-value">
                  <div className="quality-bar">
                    <div 
                      className="quality-fill"
                      style={{ 
                        width: `${response.confidence_score * 100}%`,
                        backgroundColor: getConfidenceColor(response.confidence_score)
                      }}
                    ></div>
                  </div>
                  {Math.round(response.confidence_score * 100)}%
                </span>
              </div>
            </div>
          </div>

          <div className="feedback-section">
            <span className="feedback-label">Was this helpful?</span>
            <div className="feedback-buttons">
              <button
                className={`feedback-btn ${feedback === 'positive' ? 'active positive' : ''}`}
                onClick={() => handleFeedback('positive')}
              >
                <ThumbsUp size={16} />
                Helpful
              </button>
              <button
                className={`feedback-btn ${feedback === 'negative' ? 'active negative' : ''}`}
                onClick={() => handleFeedback('negative')}
              >
                <ThumbsDown size={16} />
                Not Helpful
              </button>
            </div>
          </div>

          <div className="response-timestamp">
            <Clock size={14} />
            <span>Generated: {new Date(response.timestamp).toLocaleString()}</span>
          </div>
        </div>
      </div>
    </div>
  );
};

const LoadingResponse = ({ query }) => {
  const [dots, setDots] = useState('');
  const [stage, setStage] = useState(0);
  
  const stages = [
    { text: 'Analyzing your question', icon: MessageSquare },
    { text: 'Searching constitutional documents', icon: BookOpen },
    { text: 'Processing with AI', icon: Sparkles },
    { text: 'Generating response', icon: Zap }
  ];

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => {
    const dotsInterval = setInterval(() => {
      setDots(prev => prev.length >= 3 ? '' : prev + '.');
    }, 500);

    const stageInterval = setInterval(() => {
      setStage(prev => (prev + 1) % stages.length);
    }, 2000);

    return () => {
      clearInterval(dotsInterval);
      clearInterval(stageInterval);
    };
  }, []);

  const currentStage = stages[stage];
  const Icon = currentStage.icon;

  return (
    <div className="loading-response">
      <div className="loading-card">
        <div className="loading-header">
          <MessageSquare size={20} />
          <span>Processing your question...</span>
        </div>
        
        <div className="query-preview">
          "{query.length > 150 ? query.substring(0, 150) + '...' : query}"
        </div>

        <div className="loading-stages">
          <div className="current-stage">
            <Icon size={24} className="stage-icon" />
            <span>{currentStage.text}{dots}</span>
          </div>
          
          <div className="stage-progress">
            {stages.map((_, index) => (
              <div
                key={index}
                className={`progress-dot ${index <= stage ? 'active' : ''}`}
              />
            ))}
          </div>
        </div>

        <div className="loading-animation">
          <div className="brain-pulse">
            <Sparkles size={32} />
          </div>
        </div>
      </div>
    </div>
  );
};

export { ResponseDisplay, LoadingResponse };