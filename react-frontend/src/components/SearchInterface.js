import React, { useState, useRef, useEffect } from 'react';
import { Search, Sparkles, Brain, Clock, Target } from 'lucide-react';

const SearchInterface = ({ onQuery, isLoading }) => {
  const [query, setQuery] = useState('');
  const [suggestions, setSuggestions] = useState([]);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [searchMode, setSearchMode] = useState('constitutional');
  const textareaRef = useRef(null);

  const predefinedQueries = {
    constitutional: [
      "What are the fundamental rights guaranteed by Nepal's Constitution?",
      "How is the federal structure organized in Nepal?",
      "What are the duties and responsibilities of citizens?",
      "How is the judicial system structured?",
      "What are the provisions for local governance?",
      "How is the President elected in Nepal?",
      "What are the emergency powers in the Constitution?",
      "How can the Constitution be amended?"
    ],
    legal: [
      "What are the constitutional provisions for human rights?",
      "How does the Constitution address gender equality?",
      "What are the language policies in the Constitution?",
      "How are minorities protected under the Constitution?",
      "What are the provisions for social justice?",
      "How is religious freedom guaranteed?"
    ],
    governance: [
      "What are the powers of the Parliament?",
      "How is the Prime Minister appointed?",
      "What is the role of the Supreme Court?",
      "How are provincial governments structured?",
      "What are the fiscal powers of different levels of government?",
      "How is the election commission structured?"
    ]
  };

  useEffect(() => {
    if (query.length > 3) {
      const allQueries = Object.values(predefinedQueries).flat();
      const filtered = allQueries.filter(q => 
        q.toLowerCase().includes(query.toLowerCase())
      ).slice(0, 5);
      setSuggestions(filtered);
      setShowSuggestions(filtered.length > 0);
    } else {
      setShowSuggestions(false);
    }
  }, [query]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (query.trim()) {
      onQuery(query, { searchMode });
      setShowSuggestions(false);
    }
  };

  const selectSuggestion = (suggestion) => {
    setQuery(suggestion);
    setShowSuggestions(false);
    textareaRef.current?.focus();
  };

  const getRandomQuery = () => {
    const queries = predefinedQueries[searchMode];
    const randomQuery = queries[Math.floor(Math.random() * queries.length)];
    setQuery(randomQuery);
    textareaRef.current?.focus();
  };

  return (
    <div className="search-interface">
      <div className="search-header">
        <div className="search-title">
          <Brain className="search-icon" size={24} />
          <h2>Constitutional AI Assistant</h2>
        </div>
        <div className="search-modes">
          <div className="modes-label">
            <Target size={16} />
            <span>Search Focus:</span>
          </div>
          {Object.keys(predefinedQueries).map(mode => {
            const modeDescriptions = {
              constitutional: { 
                title: "Constitutional Framework", 
                desc: "Basic structure, rights & government organization" 
              },
              legal: { 
                title: "Legal Provisions", 
                desc: "Human rights, equality & legal protections" 
              },
              governance: { 
                title: "Governance Systems", 
                desc: "Elections, powers & administrative structure" 
              }
            };
            
            return (
              <button
                key={mode}
                className={`mode-btn ${searchMode === mode ? 'active' : ''}`}
                onClick={() => setSearchMode(mode)}
                title={modeDescriptions[mode].desc}
              >
                <div className="mode-content">
                  <div className="mode-title">{modeDescriptions[mode].title}</div>
                  <div className="mode-description">{modeDescriptions[mode].desc}</div>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      <form onSubmit={handleSubmit} className="enhanced-search-form">
        <div className="search-input-container">
          <div className="input-wrapper">
            <Search className="input-icon" size={20} />
            <textarea
              ref={textareaRef}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={`Ask about ${searchMode} matters in Nepal's Constitution...`}
              className="search-textarea"
              rows={3}
              onFocus={() => query.length > 3 && setShowSuggestions(true)}
            />
            <button
              type="button"
              className="surprise-btn"
              onClick={getRandomQuery}
              title="Get a random question"
            >
              <Sparkles size={18} />
            </button>
          </div>
          
          {showSuggestions && suggestions.length > 0 && (
            <div className="suggestions-dropdown">
              <div className="suggestions-header">
                <span>Suggested Questions</span>
              </div>
              {suggestions.map((suggestion, index) => (
                <button
                  key={index}
                  type="button"
                  className="suggestion-item"
                  onClick={() => selectSuggestion(suggestion)}
                >
                  <Search size={14} />
                  {suggestion}
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="search-actions">
          <div className="quick-filters">
            <label className="filter-option">
              <input type="checkbox" defaultChecked />
              <span>Include Sources</span>
            </label>
            <label className="filter-option">
              <input type="checkbox" />
              <span>Detailed Analysis</span>
            </label>
          </div>
          
          <button 
            type="submit" 
            className={`search-submit-btn ${isLoading ? 'loading' : ''}`}
            disabled={isLoading || !query.trim()}
          >
            {isLoading ? (
              <>
                <div className="loading-spinner"></div>
                Processing...
              </>
            ) : (
              <>
                <Brain size={20} />
                Analyze Constitution
              </>
            )}
          </button>
        </div>
      </form>

      <div className="quick-examples">
        <span className="examples-label">Popular Questions:</span>
        <div className="example-tags">
          {predefinedQueries[searchMode].slice(0, 3).map((example, index) => (
            <button
              key={index}
              className="example-tag"
              onClick={() => selectSuggestion(example)}
            >
              {example.split('?')[0] + '?'}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};

export default SearchInterface;