import React, { useState, useEffect } from 'react';
import { authAPI } from '../services/api';
import VoiceInput from './VoiceInput';
import './Interview.css';

const Interview = ({ username, onLogout }) => {
  const [domains, setDomains] = useState([]);
  const [selectedDomain, setSelectedDomain] = useState('');
  const [selectedDifficulty, setSelectedDifficulty] = useState('');
  const [sessionId, setSessionId] = useState(null);
  const [chat, setChat] = useState([]);
  const [textAnswer, setTextAnswer] = useState('');
  const [voiceAnswer, setVoiceAnswer] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(1);
  const [totalQuestions] = useState(10);
  const [currentView, setCurrentView] = useState('dashboard'); // New state for navigation
  const [dashboardData, setDashboardData] = useState(null);
  const [resumeFile, setResumeFile] = useState(null);
  const [resumeAnalysis, setResumeAnalysis] = useState(null);
  const [resumeLoading, setResumeLoading] = useState(false);
  
  // Code Refresher state
  const [codeLanguages, setCodeLanguages] = useState([]);
  const [selectedLanguage, setSelectedLanguage] = useState('');
  const [selectedCodeDifficulty, setSelectedCodeDifficulty] = useState('');
  const [codeProblems, setCodeProblems] = useState([]);
  const [selectedProblem, setSelectedProblem] = useState(null);
  const [codeLoading, setCodeLoading] = useState(false);

  useEffect(() => {
    loadDomains();
    if (currentView === 'dashboard') {
      loadDashboard();
    }
  }, [currentView]);

  useEffect(() => {
    if (selectedLanguage && selectedCodeDifficulty) {
      loadCodeProblems();
    }
  }, [selectedLanguage, selectedCodeDifficulty]);

  const loadDomains = async () => {
    try {
      const data = await authAPI.getDomains();
      setDomains(data.domains);
    } catch (err) {
      setError('Failed to load domains');
    }
  };

  const startInterview = async () => {
    if (!selectedDomain || !selectedDifficulty) return;
    
    setLoading(true);
    try {
      const data = await authAPI.startInterview(selectedDomain, selectedDifficulty);
      setSessionId(data.session_id);
      setChat([{ sender: 'bot', message: data.question, questionNumber: 1 }]);
      setCurrentQuestionIndex(1);
      setError('');
    } catch (err) {
      setError('Failed to start interview');
    } finally {
      setLoading(false);
    }
  };

  const submitAnswer = async () => {
    const answer = textAnswer;
    if (!answer.trim() || !sessionId) return;

    setLoading(true);
    setChat(prev => [...prev, { sender: 'user', message: answer }]);
    setTextAnswer('');
    setVoiceAnswer('');

    try {
      const data = await authAPI.submitAnswer(sessionId, answer);
      
      setChat(prev => [
        ...prev,
        { sender: 'bot', message: data.suggestion, type: 'suggestion' }
      ]);

      if (data.next_question) {
        const nextQuestionNumber = currentQuestionIndex + 1;
        setChat(prev => [...prev, { 
          sender: 'bot', 
          message: data.next_question, 
          questionNumber: nextQuestionNumber 
        }]);
        setCurrentQuestionIndex(nextQuestionNumber);
      } else {
        setChat(prev => [...prev, { sender: 'bot', message: 'Interview finished! 🎉', type: 'completion' }]);
        setSessionId(null);
      }
    } catch (err) {
      setError('Failed to submit answer');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    try {
      await authAPI.logout();
    } catch (err) {
      console.error('Logout API call failed:', err);
      // Continue with logout even if API call fails
    } finally {
      // Always call onLogout to ensure UI state is updated
      onLogout();
    }
  };

  const loadDashboard = async () => {
    try {
      const data = await authAPI.getDashboard();
      setDashboardData(data);
    } catch (err) {
      setError('Failed to load dashboard data');
    }
  };

  const handleResumeUpload = async (event) => {
    const file = event.target.files[0];
    if (!file) return;
    
    setResumeFile(file);
    
    // Auto-analyze if this is a new file selection
    if (!resumeAnalysis || resumeAnalysis.filename !== file.name) {
      setResumeLoading(true);
      setResumeAnalysis(null);
      
      try {
        const data = await authAPI.analyzeResume(file);
        setResumeAnalysis(data);
      } catch (err) {
        setError('Failed to analyze resume');
      } finally {
        setResumeLoading(false);
      }
    }
  };

  const handleAnalyzeResume = async () => {
    if (!resumeFile) return;
    
    setResumeLoading(true);
    setResumeAnalysis(null);
    
    try {
      const data = await authAPI.analyzeResume(resumeFile);
      setResumeAnalysis(data);
    } catch (err) {
      setError('Failed to analyze resume');
    } finally {
      setResumeLoading(false);
    }
  };

  const handleNavigation = (view) => {
    setCurrentView(view);
    setError(''); // Clear any existing errors
    
    if (view === 'dashboard') {
      loadDashboard();
    } else if (view === 'interview') {
      // Reset interview state
      setSessionId(null);
      setChat([]);
      setCurrentQuestionIndex(1);
    } else if (view === 'resume') {
      setResumeFile(null);
      setResumeAnalysis(null);
    } else if (view === 'coderefresher') {
      loadCodeLanguages();
    }
  };

  const loadCodeLanguages = async () => {
    try {
      const data = await authAPI.getCodeLanguages();
      setCodeLanguages(data.languages);
    } catch (err) {
      setError('Failed to load programming languages');
    }
  };

  const loadCodeProblems = async () => {
    if (!selectedLanguage || !selectedCodeDifficulty) return;
    
    setCodeLoading(true);
    try {
      const data = await authAPI.getCodeProblems(selectedLanguage, selectedCodeDifficulty);
      setCodeProblems(data.problems);
      setSelectedProblem(null);
    } catch (err) {
      setError('Failed to load code problems');
    } finally {
      setCodeLoading(false);
    }
  };

  const selectProblem = (problem) => {
    setSelectedProblem(problem);
  };

  const handleVoiceText = (text) => {
    setTextAnswer(text);
    setVoiceAnswer('');
  };

  const clearVoiceAnswer = () => {
    setVoiceAnswer('');
  };

  const finalAnswer = textAnswer;
  const canSendAnswer = finalAnswer && finalAnswer.trim().length > 0 && !loading;

  return (
    <div className="prep-buddy-container">
      {/* Sidebar */}
      <div className="sidebar">
        <div className="sidebar-header">
          <div className="logo">
            <span className="logo-icon">✨</span>
            <span className="logo-text">Interview Buddy</span>
          </div>
        </div>
        
        <div className="sidebar-nav">
          <div 
            className={`nav-item ${currentView === 'dashboard' ? 'active' : ''}`}
            onClick={() => handleNavigation('dashboard')}
          >
            <span className="nav-icon">🏠</span>
            <span>Dashboard</span>
          </div>
          <div 
            className={`nav-item ${currentView === 'interview' ? 'active' : ''}`}
            onClick={() => handleNavigation('interview')}
          >
            <span className="nav-icon">🎯</span>
            <span>Mock Interview</span>
          </div>
          <div 
            className={`nav-item ${currentView === 'coderefresher' ? 'active' : ''}`}
            onClick={() => handleNavigation('coderefresher')}
          >
            <span className="nav-icon">💻</span>
            <span>Code Refresher</span>
          </div>
          <div 
            className={`nav-item ${currentView === 'resume' ? 'active' : ''}`}
            onClick={() => handleNavigation('resume')}
          >
            <span className="nav-icon">�</span>
            <span>Resume Validator</span>
          </div>
          <div className="nav-item">
            <span className="nav-icon">🔍</span>
            <span>Explore</span>
          </div>
        </div>

        <div className="sidebar-section">
          <div className="section-title">Mock Interview Chapters</div>
          <div className="chapter-item active">
            <span className="chapter-icon">📖</span>
            <span className="chapter-text">{selectedDomain ? selectedDomain.replace('_', ' ').toUpperCase() : 'Select Domain'}</span>
            <span className="chapter-badge">TalentLabs</span>
          </div>
        </div>

        <div className="sidebar-footer">
          <div className="user-profile">
            <div className="user-avatar">{username?.charAt(0).toUpperCase()}</div>
            <span className="username">{username}</span>
            <button onClick={handleLogout} className="logout-btn">→</button>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="main-content">
        <div className="main-header">
          <div className="header-actions">
            {(currentView === 'interview' && sessionId) && (
              <button className="end-test-btn" onClick={() => setSessionId(null)}>
                END TEST
              </button>
            )}
            <div className="help-icon">?</div>
            <div className="user-avatar-header">{username?.charAt(0).toUpperCase()}</div>
          </div>
        </div>

        <div className="content-area">
          {error && (
            <div className="error-message">
              {error}
            </div>
          )}

          {/* Dashboard View */}
          {currentView === 'dashboard' && (
            <div className="dashboard-section">
              <h2>Dashboard Analytics</h2>
              {dashboardData ? (
                <div className="dashboard-content">
                  <div className="stats-grid">
                    <div className="stat-card">
                      <h3>Total Tests</h3>
                      <div className="stat-value">{dashboardData.test_statistics.total_tests}</div>
                    </div>
                    <div className="stat-card">
                      <h3>Average Score</h3>
                      <div className="stat-value">{dashboardData.test_statistics.average_score}/10</div>
                    </div>
                  </div>

                  <div className="performance-section">
                    <div className="performance-card">
                      <h3>Strong Topics</h3>
                      {dashboardData.topic_performance.strong_topics.length > 0 ? (
                        <ul>
                          {dashboardData.topic_performance.strong_topics.map((topic, idx) => (
                            <li key={idx} className="topic-item strong">
                              {topic.topic.replace('_', ' ').toUpperCase()} - {topic.avg_score}/10
                            </li>
                          ))}
                        </ul>
                      ) : (
                        <p>Take more tests to see your strong topics!</p>
                      )}
                    </div>

                    <div className="performance-card">
                      <h3>Areas for Improvement</h3>
                      {dashboardData.topic_performance.weak_topics.length > 0 ? (
                        <ul>
                          {dashboardData.topic_performance.weak_topics.map((topic, idx) => (
                            <li key={idx} className="topic-item weak">
                              {topic.topic.replace('_', ' ').toUpperCase()} - {topic.avg_score}/10
                            </li>
                          ))}
                        </ul>
                      ) : (
                        <p>Great! No weak areas identified yet.</p>
                      )}
                    </div>
                  </div>

                  <div className="domain-stats">
                    <h3>Performance by Domain</h3>
                    <div className="domain-grid">
                      {Object.entries(dashboardData.test_statistics.tests_by_domain).map(([domain, stats]) => (
                        <div key={domain} className="domain-card">
                          <h4>{domain.replace('_', ' ').toUpperCase()}</h4>
                          <p>Tests: {stats.count}</p>
                          <p>Avg Score: {stats.avg_score}/10</p>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="loading-message">Loading dashboard data...</div>
              )}
            </div>
          )}

          {/* Code Refresher View */}
          {currentView === 'coderefresher' && (
            <div className="code-refresher-section">
              <div className="code-header">
                <h1>Code Refresher</h1>
                <p>Practice programming problems across different languages and difficulty levels</p>
              </div>

              <div className="code-selection">
                <div className="selection-row">
                  <div className="selection-group">
                    <label>Programming Language:</label>
                    <select
                      value={selectedLanguage}
                      onChange={(e) => setSelectedLanguage(e.target.value)}
                      className="code-select"
                    >
                      <option value="">Choose a language...</option>
                      {codeLanguages.map(lang => (
                        <option key={lang} value={lang}>
                          {lang.toUpperCase()}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="selection-group">
                    <label>Difficulty Level:</label>
                    <select
                      value={selectedCodeDifficulty}
                      onChange={(e) => setSelectedCodeDifficulty(e.target.value)}
                      className="code-select"
                    >
                      <option value="">Choose difficulty...</option>
                      <option value="easy">Easy - Basic Concepts</option>
                      <option value="medium">Medium - Intermediate</option>
                      <option value="advanced">Advanced - DSA Mastery</option>
                    </select>
                  </div>
                </div>
              </div>

              {codeLoading && (
                <div className="code-loading">
                  <div className="loading-spinner"></div>
                  <p>Loading problems...</p>
                </div>
              )}

              {codeProblems.length > 0 && (
                <div className="code-content">
                  <div className="problems-sidebar">
                    <h3>Problems ({codeProblems.length})</h3>
                    <div className="problems-list">
                      {codeProblems.map((problem, index) => (
                        <div
                          key={index}
                          className={`problem-item ${selectedProblem === problem ? 'active' : ''}`}
                          onClick={() => selectProblem(problem)}
                        >
                          <div className="problem-number">{index + 1}</div>
                          <div className="problem-title">{problem.title}</div>
                          {selectedCodeDifficulty === 'advanced' && problem.concepts && (
                            <div className="problem-concepts">
                              {problem.concepts.slice(0, 2).map(concept => (
                                <span key={concept} className="concept-tag">{concept}</span>
                              ))}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>

                  <div className="problem-details">
                    {selectedProblem ? (
                      <div className="problem-view">
                        <h2>{selectedProblem.title}</h2>
                        
                        <div className="problem-section">
                          <h3>Problem Description</h3>
                          <div className="problem-text">{selectedProblem.description}</div>
                        </div>

                        {selectedProblem.example && (
                          <div className="problem-section">
                            <h3>Example</h3>
                            <pre className="problem-example">{selectedProblem.example}</pre>
                          </div>
                        )}

                        {selectedCodeDifficulty === 'advanced' && selectedProblem.approach && (
                          <div className="problem-section">
                            <h3>Approach</h3>
                            <div className="problem-text">{selectedProblem.approach}</div>
                          </div>
                        )}

                        <div className="problem-section">
                          <h3>Solution</h3>
                          <pre className="problem-solution">{selectedProblem.solution}</pre>
                        </div>

                        {selectedCodeDifficulty === 'advanced' && (
                          <div className="complexity-info">
                            <div className="complexity-item">
                              <span className="complexity-label">Time Complexity:</span>
                              <span className="complexity-value">{selectedProblem.time_complexity || 'O(n)'}</span>
                            </div>
                            <div className="complexity-item">
                              <span className="complexity-label">Space Complexity:</span>
                              <span className="complexity-value">{selectedProblem.space_complexity || 'O(1)'}</span>
                            </div>
                          </div>
                        )}

                        {selectedProblem.concepts && (
                          <div className="problem-section">
                            <h3>Concepts Covered</h3>
                            <div className="concepts-grid">
                              {selectedProblem.concepts.map(concept => (
                                <span key={concept} className="concept-badge">{concept}</span>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    ) : (
                      <div className="no-problem-selected">
                        <div className="empty-state">
                          <div className="empty-icon">💻</div>
                          <h3>Select a Problem</h3>
                          <p>Choose a problem from the list to view details and solution</p>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Resume Validator View */}
          {currentView === 'resume' && (
            <div className="resume-validator-fullscreen">
              <div className="resume-header">
                <h1>Resume Validator & Analysis</h1>
                <p>Upload your resume for comprehensive AI-powered analysis and feedback</p>
              </div>

              <div className="resume-content">
                {!resumeAnalysis ? (
                  <div className="upload-section">
                    <div className="upload-container">
                      <div className="upload-area">
                        <input
                          type="file"
                          id="resume-upload"
                          accept=".pdf,.docx,.txt"
                          onChange={handleResumeUpload}
                          style={{ display: 'none' }}
                        />
                        <label htmlFor="resume-upload" className="upload-button">
                          <div className="upload-icon">📄</div>
                          <div className="upload-text">
                            <h3>Upload Your Resume</h3>
                            <p>Drag and drop or click to select</p>
                            <span className="file-types">Supports PDF, DOCX, TXT files</span>
                          </div>
                        </label>
                        
                        {resumeFile && (
                          <div className="file-selected">
                            <div className="file-info">
                              <span className="file-icon">✅</span>
                              <span className="file-name">{resumeFile.name}</span>
                              <span className="file-size">({Math.round(resumeFile.size / 1024)} KB)</span>
                            </div>
                            <button 
                              className="analyze-button"
                              onClick={handleAnalyzeResume}
                              disabled={resumeLoading}
                            >
                              {resumeLoading ? 'Analyzing...' : 'Analyze Resume'}
                            </button>
                          </div>
                        )}
                      </div>

                      {resumeLoading && (
                        <div className="loading-container">
                          <div className="loading-spinner"></div>
                          <p>AI is analyzing your resume... This may take a few moments.</p>
                        </div>
                      )}
                    </div>
                  </div>
                ) : (
                  <div className="analysis-results">
                    <div className="results-header">
                      <h2>Analysis Results for {resumeAnalysis.filename}</h2>
                      <button 
                        className="new-analysis-btn"
                        onClick={() => {
                          setResumeAnalysis(null);
                          setResumeFile(null);
                        }}
                      >
                        Analyze New Resume
                      </button>
                    </div>

                    <div className="analysis-container">
                      <div className="analysis-content">
                        {resumeAnalysis.analysis.split('\n').map((line, index) => {
                          if (line.startsWith('**') && line.endsWith('**')) {
                            return <h3 key={index} className="section-title">{line.replace(/\*\*/g, '')}</h3>;
                          } else if (line.startsWith('•')) {
                            return <li key={index} className="bullet-point">{line.substring(1).trim()}</li>;
                          } else if (line.trim() === '') {
                            return <br key={index} />;
                          } else {
                            return <p key={index} className="analysis-text">{line}</p>;
                          }
                        })}
                      </div>

                      <div className="analysis-sidebar">
                        <div className="quick-stats">
                          <h4>Quick Stats</h4>
                          <div className="stat-item">
                            <span className="stat-label">File Size:</span>
                            <span className="stat-value">{Math.round(resumeAnalysis.text_length / 1024)} KB</span>
                          </div>
                          <div className="stat-item">
                            <span className="stat-label">Characters:</span>
                            <span className="stat-value">{resumeAnalysis.text_length.toLocaleString()}</span>
                          </div>
                        </div>

                        <div className="action-buttons">
                          <button className="action-btn primary">
                            📧 Email Analysis
                          </button>
                          <button className="action-btn secondary">
                            📁 Save as PDF
                          </button>
                          <button className="action-btn secondary">
                            🔄 Re-analyze
                          </button>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Mock Interview View */}
          {currentView === 'interview' && (
            <>
              {!sessionId ? (
                <div className="setup-section">
                  <div className="setup-card">
                    <h2>Setup Your Interview</h2>
                    
                    <div className="form-group">
                      <label>Select Domain:</label>
                      <select
                        value={selectedDomain}
                        onChange={(e) => setSelectedDomain(e.target.value)}
                        className="form-select"
                      >
                        <option value="">Choose a domain...</option>
                        {domains.map(domain => (
                          <option key={domain} value={domain}>
                            {domain.replace('_', ' ').toUpperCase()}
                          </option>
                        ))}
                      </select>
                    </div>

                    <div className="form-group">
                      <label>Select Difficulty:</label>
                      <select
                        value={selectedDifficulty}
                        onChange={(e) => setSelectedDifficulty(e.target.value)}
                        className="form-select"
                      >
                        <option value="">Choose difficulty...</option>
                        <option value="beginner">Beginner</option>
                        <option value="intermediate">Intermediate</option>
                        <option value="advanced">Advanced</option>
                      </select>
                    </div>
                    
                    <button
                      onClick={startInterview}
                      disabled={!selectedDomain || !selectedDifficulty || loading}
                      className="start-interview-btn"
                    >
                      {loading ? 'Starting...' : 'Start Interview'}
                    </button>
                  </div>
                </div>
              ) : (
                <div className="interview-section">
                  <div className="progress-header">
                    <span className="question-counter">{currentQuestionIndex}/10 Questions</span>
                  </div>

                  <div className="chat-container">
                    {chat.map((msg, index) => (
                      <div key={index} className={`chat-message ${msg.sender}`}>
                        {msg.sender === 'bot' && msg.questionNumber && (
                          <div className="question-item">
                            <div className="question-icon">💭</div>
                            <div className="question-content">
                              <div className="question-number">{msg.questionNumber}. {msg.message}</div>
                            </div>
                          </div>
                        )}
                        {msg.sender === 'bot' && msg.type === 'suggestion' && (
                          <div className="suggestion-item">
                            <div className="suggestion-icon">💡</div>
                            <div className="suggestion-content">
                              <strong>Suggestions</strong>
                              <div className="suggestion-text">{msg.message}</div>
                            </div>
                          </div>
                        )}
                        {msg.sender === 'user' && (
                          <div className="user-message">
                            <div className="user-content">{msg.message}</div>
                            <div className="user-avatar">{username?.charAt(0).toUpperCase()}</div>
                          </div>
                        )}
                        {msg.sender === 'bot' && msg.type === 'completion' && (
                          <div className="completion-message">
                            {msg.message}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>

                  <div className="input-section">
                    <div className="input-container">
                      <VoiceInput 
                        onVoiceText={handleVoiceText}
                        disabled={loading}
                      />
                      <input
                        type="text"
                        value={textAnswer}
                        onChange={(e) => setTextAnswer(e.target.value)}
                        placeholder="Message"
                        className="message-input"
                        disabled={loading}
                        onKeyPress={(e) => e.key === 'Enter' && canSendAnswer && submitAnswer()}
                      />
                      <button
                        onClick={submitAnswer}
                        disabled={!canSendAnswer}
                        className="send-btn"
                      >
                        ➤
                      </button>
                    </div>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default Interview;
