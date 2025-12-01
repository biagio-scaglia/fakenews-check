import React, { useState, useCallback, useMemo } from 'react';
import './App.css';
import axios from 'axios';

function App() {
  const [newsText, setNewsText] = useState('');
  const [newsUrl, setNewsUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(null);
  const [error, setError] = useState(null);
  const [inputMode, setInputMode] = useState('text'); // 'text' or 'url'

  const handleVerify = useCallback(async () => {
    if (!newsText && !newsUrl) {
      setError('Inserisci un testo o un URL della notizia');
      return;
    }

    setLoading(true);
    setError(null);
    setResults(null);

    try {
      const payload = inputMode === 'text' 
        ? { news: newsText, url: '' }
        : { news: '', url: newsUrl };
      
      const response = await axios.post('http://localhost:5000/api/verify', payload);

      setResults(response.data);
    } catch (err) {
      setError(err.response?.data?.error || 'Errore durante la verifica. Assicurati che il backend sia in esecuzione.');
      console.error('Errore:', err);
    } finally {
      setLoading(false);
    }
  }, [newsText, newsUrl, inputMode]);

  const getConfidenceColor = useCallback((confidence) => {
    switch (confidence) {
      case 'alta':
        return '#10b981';
      case 'media':
        return '#f59e0b';
      case 'bassa':
        return '#ef4444';
      default:
        return '#6b7280';
    }
  }, []);

  const isFormValid = useMemo(() => {
    return inputMode === 'text' ? newsText.trim().length > 0 : newsUrl.trim().length > 0;
  }, [inputMode, newsText, newsUrl]);

  const handleKeyPress = useCallback((e) => {
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey) && isFormValid && !loading) {
      handleVerify();
    }
  }, [handleVerify, isFormValid, loading]);

  return (
    <div className="App">
      <div className="container">
        <header className="header">
          <div className="header-icon">
            <i className="fas fa-search"></i>
          </div>
          <h1>Verificatore Notizie</h1>
          <p>Verifica l'autenticità delle notizie usando AI e fonti affidabili</p>
        </header>

        <div className="input-section">
          <div className="mode-selector">
            <button
              className={`mode-btn ${inputMode === 'text' ? 'active' : ''}`}
              onClick={() => {
                setInputMode('text');
                setNewsUrl('');
                setError(null);
              }}
              aria-label="Modalità testo"
            >
              <i className="fas fa-file-alt"></i>
              <span>Testo</span>
            </button>
            <button
              className={`mode-btn ${inputMode === 'url' ? 'active' : ''}`}
              onClick={() => {
                setInputMode('url');
                setNewsText('');
                setError(null);
              }}
              aria-label="Modalità URL"
            >
              <i className="fas fa-link"></i>
              <span>URL</span>
            </button>
          </div>

          {inputMode === 'text' ? (
            <textarea
              className="news-input"
              placeholder="Incolla qui il testo della notizia da verificare..."
              value={newsText}
              onChange={(e) => setNewsText(e.target.value)}
              onKeyDown={handleKeyPress}
              rows={8}
              disabled={loading}
              aria-label="Campo di testo per la notizia"
            />
          ) : (
            <input
              type="url"
              className="news-input url-input"
              placeholder="Incolla qui l'URL della notizia da verificare..."
              value={newsUrl}
              onChange={(e) => setNewsUrl(e.target.value)}
              onKeyDown={handleKeyPress}
              disabled={loading}
              aria-label="Campo URL per la notizia"
            />
          )}

          <button
            className="verify-btn"
            onClick={handleVerify}
            disabled={loading || !isFormValid}
            aria-label="Verifica notizia"
          >
            {loading ? (
              <>
                <i className="fas fa-spinner fa-spin"></i>
                <span>Verifica in corso...</span>
              </>
            ) : (
              <>
                <i className="fas fa-check-circle"></i>
                <span>Verifica Notizia</span>
              </>
            )}
          </button>
          
          {inputMode === 'text' && (
            <p className="hint-text">
              <i className="fas fa-lightbulb"></i>
              <span>Suggerimento: Premi Ctrl+Enter per verificare rapidamente</span>
            </p>
          )}
        </div>

        {error && (
          <div className="error-message" role="alert">
            <i className="fas fa-exclamation-triangle"></i>
            <span>{error}</span>
          </div>
        )}

        {results && (
          <div className="results-section">
            <div className="analysis-card">
              <h2>
                <i className="fas fa-chart-line"></i>
                <span>Risultato Analisi</span>
              </h2>
              <div className="verification-status">
                <div className={`status-badge ${results.analysis.is_verified ? 'verified' : 'not-verified'}`}>
                  {results.analysis.is_verified ? (
                    <>
                      <i className="fas fa-check-circle"></i>
                      <span>VERIFICATA</span>
                    </>
                  ) : (
                    <>
                      <i className="fas fa-times-circle"></i>
                      <span>NON VERIFICATA</span>
                    </>
                  )}
                </div>
                <div
                  className="confidence-badge"
                  style={{ backgroundColor: getConfidenceColor(results.analysis.confidence) }}
                >
                  <i className="fas fa-shield-alt"></i>
                  <span>Fiducia: {results.analysis.confidence.toUpperCase()}</span>
                </div>
              </div>
              <div className="reasoning">
                <strong>
                  <i className="fas fa-info-circle"></i>
                  <span>Spiegazione:</span>
                </strong>
                <p>{results.analysis.reasoning}</p>
              </div>
              {results.analysis.sources_found && results.analysis.sources_found.length > 0 && (
                <div className="sources-found">
                  <strong>
                    <i className="fas fa-check-double"></i>
                    <span>Fonti trovate:</span>
                  </strong>
                  <ul>
                    {results.analysis.sources_found.map((source, idx) => (
                      <li key={idx}>
                        <i className="fas fa-check"></i>
                        <span>{source}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>

            {results.keywords && results.keywords.length > 0 && (
              <div className="keywords-section">
                <h3>
                  <i className="fas fa-key"></i>
                  <span>Parole Chiave Estratte</span>
                </h3>
                <div className="keywords-list">
                  {results.keywords.map((keyword, idx) => (
                    <span key={idx} className="keyword-tag">
                      <i className="fas fa-tag"></i>
                      <span>{keyword}</span>
                    </span>
                  ))}
                </div>
              </div>
            )}

            <div className="sources-section">
              <h3>
                <i className="fas fa-newspaper"></i>
                <span>Risultati Ricerca per Fonte</span>
              </h3>
              <div className="sources-grid">
                {results.search_results.map((source, idx) => (
                  <div key={idx} className={`source-card ${source.found ? 'found' : 'not-found'}`}>
                    <div className="source-header">
                      <h4>
                        <i className="fas fa-globe"></i>
                        <span>{source.name}</span>
                      </h4>
                      <span className={`source-status ${source.found ? 'found' : 'not-found'}`}>
                        {source.found ? (
                          <>
                            <i className="fas fa-check-circle"></i>
                            <span>Trovata</span>
                          </>
                        ) : (
                          <>
                            <i className="fas fa-times-circle"></i>
                            <span>Non trovata</span>
                          </>
                        )}
                      </span>
                    </div>
                    <a 
                      href={source.url} 
                      target="_blank" 
                      rel="noopener noreferrer" 
                      className="source-link"
                      aria-label={`Visita ${source.name}`}
                    >
                      <i className="fas fa-external-link-alt"></i>
                      <span>{source.url}</span>
                    </a>
                    {source.links && source.links.length > 0 && (
                      <div className="source-links">
                        <strong>
                          <i className="fas fa-list"></i>
                          <span>Articoli trovati:</span>
                        </strong>
                        <ul>
                          {source.links.map((link, linkIdx) => (
                            <li key={linkIdx}>
                              <a 
                                href={link.url} 
                                target="_blank" 
                                rel="noopener noreferrer"
                                aria-label={`Leggi articolo: ${link.text}`}
                              >
                                <i className="fas fa-file-alt"></i>
                                <span>{link.text}</span>
                              </a>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                    {source.error && (
                      <div className="source-error">
                        <i className="fas fa-exclamation-triangle"></i>
                        <span>{source.error}</span>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;
