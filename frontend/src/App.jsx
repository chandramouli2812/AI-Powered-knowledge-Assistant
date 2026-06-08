import { useEffect, useState } from 'react';
import api, { setToken } from './api';

function App() {
  const [token, setAuthToken] = useState(localStorage.getItem('token') || '');
  const [mode, setMode] = useState('login');
  const [activeTab, setActiveTab] = useState('documents');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [message, setMessage] = useState('');
  const [documents, setDocuments] = useState([]);
  const [uploadFile, setUploadFile] = useState(null);
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState('');
  const [sources, setSources] = useState([]);
  const [history, setHistory] = useState([]);
  const [analytics, setAnalytics] = useState(null);

  useEffect(() => {
    if (token) {
      setToken(token);
      localStorage.setItem('token', token);
      fetchDocuments();
      fetchHistory();
      fetchAnalytics();
    }
  }, [token]);

  const handleAuthResponse = (access_token) => {
    setMessage('');
    setAuthToken(access_token);
  };

  const handleRegister = async (event) => {
    event.preventDefault();
    try {
      const response = await api.post('/auth/register', { name, email, password });
      handleAuthResponse(response.data.access_token);
    } catch (error) {
      setMessage(error.response?.data?.detail || 'Registration failed');
    }
  };

  const handleLogin = async (event) => {
    event.preventDefault();
    try {
      const formData = new URLSearchParams();
      formData.append('username', email);
      formData.append('password', password);
      const response = await api.post('/auth/login', formData, {
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
      });
      handleAuthResponse(response.data.access_token);
    } catch (error) {
      setMessage(error.response?.data?.detail || 'Login failed');
    }
  };

  const handleLogout = () => {
    setAuthToken('');
    localStorage.removeItem('token');
    delete api.defaults.headers.common.Authorization;
    setDocuments([]);
    setHistory([]);
    setAnalytics(null);
    setQuestion('');
    setAnswer('');
    setSources([]);
  };

  const fetchDocuments = async () => {
    try {
      const response = await api.get('/documents');
      setDocuments(response.data);
    } catch (error) {
      setMessage('Unable to load documents');
    }
  };

  const fetchHistory = async () => {
    try {
      const response = await api.get('/chat/history');
      setHistory(response.data);
    } catch (error) {
      setMessage('Unable to load chat history');
    }
  };

  const fetchAnalytics = async () => {
    try {
      const response = await api.get('/analytics');
      setAnalytics(response.data);
    } catch {
      setMessage('Unable to load analytics');
    }
  };

  const handleUpload = async (event) => {
    event.preventDefault();
    if (!uploadFile) {
      setMessage('Please choose a file to upload');
      return;
    }
    const formData = new FormData();
    formData.append('file', uploadFile);
    try {
      await api.post('/documents/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setMessage('Document uploaded successfully');
      setUploadFile(null);
      fetchDocuments();
    } catch (error) {
      setMessage(error.response?.data?.detail || 'Upload failed');
    }
  };

  const handleDelete = async (docId) => {
    try {
      await api.delete(`/documents/${docId}`);
      setDocuments(documents.filter((doc) => doc.id !== docId));
      setMessage('Document deleted');
    } catch {
      setMessage('Failed to delete document');
    }
  };

  const handleAsk = async (event) => {
    event.preventDefault();
    if (!question.trim()) {
      setMessage('Ask a question about your documents');
      return;
    }
    try {
      const response = await api.post('/chat/ask', { question });
      setAnswer(response.data.answer);
      setSources(response.data.sources || []);
      setMessage('');
      fetchHistory();
    } catch (error) {
      const apiMessage = error.response?.data?.detail || error.message || 'Unable to get an answer right now';
      setMessage(apiMessage);
    }
  };

  if (!token) {
    return (
      <div className="app-shell">
        <div className="card">
          <div className="header">
            <div>
              <h1>AI Knowledge Assistant</h1>
              <p>Upload documents, ask questions, and review answers.</p>
            </div>
          </div>
          {message && <div className="alert">{message}</div>}
          <form className="form-row" onSubmit={mode === 'login' ? handleLogin : handleRegister}>
            {mode === 'register' && (
              <input
                type="text"
                placeholder="Name"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            )}
            <input
              type="email"
              placeholder="Email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
            <input
              type="password"
              placeholder="Password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
            <button type="submit">{mode === 'login' ? 'Login' : 'Register'}</button>
          </form>
          <div style={{ marginTop: 12 }}>
            <button
              className="tab-button"
              type="button"
              onClick={() => {
                setMode(mode === 'login' ? 'register' : 'login');
                setMessage('');
              }}
            >
              {mode === 'login' ? 'Create an account' : 'Already have an account? Login'}
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <div className="header">
        <div>
          <h1>AI Knowledge Assistant</h1>
          <p>Secure document Q&A with your own knowledge base.</p>
        </div>
        <button onClick={handleLogout}>Logout</button>
      </div>

      <div className="nav-tabs">
        {['documents', 'chat', 'history', 'analytics'].map((tab) => (
          <button
            key={tab}
            className={`tab-button ${activeTab === tab ? 'active' : ''}`}
            onClick={() => setActiveTab(tab)}
          >
            {tab.charAt(0).toUpperCase() + tab.slice(1)}
          </button>
        ))}
      </div>

      {message && <div className="alert">{message}</div>}

      {activeTab === 'documents' && (
        <div className="card">
          <h2>Document Management</h2>
          <form className="form-row" onSubmit={handleUpload}>
            <input type="file" onChange={(e) => setUploadFile(e.target.files?.[0] || null)} />
            <button type="submit">Upload Document</button>
          </form>
          <div style={{ marginTop: 18 }}>
            <h3>Your Documents</h3>
            {documents.length === 0 ? (
              <p>No documents uploaded yet.</p>
            ) : (
              <table className="table">
                <thead>
                  <tr>
                    <th>Filename</th>
                    <th>Uploaded at</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {documents.map((doc) => (
                    <tr key={doc.id}>
                      <td>{doc.filename}</td>
                      <td>{new Date(doc.uploaded_at).toLocaleString()}</td>
                      <td>
                        <button type="button" onClick={() => handleDelete(doc.id)}>
                          Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      )}

      {activeTab === 'chat' && (
        <div className="card">
          <h2>Ask a Question</h2>
          <form className="form-row" onSubmit={handleAsk}>
            <textarea
              rows={4}
              placeholder="Ask a question about your uploaded documents..."
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
            />
            <button type="submit">Ask</button>
          </form>
          {answer && (
            <div className="source-block">
              <h3>Answer</h3>
              <p>{answer}</p>
              {sources.length > 0 && (
                <div>
                  <h4>Sources</h4>
                  {sources.map((source, index) => (
                    <div className="source-block" key={index}>
                      <strong>{source.filename}</strong>
                      <p className="pre">{source.snippet}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {activeTab === 'history' && (
        <div className="card">
          <h2>Conversation History</h2>
          {history.length === 0 ? (
            <p>No conversations yet.</p>
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th>Question</th>
                  <th>Answer</th>
                  <th>Date</th>
                </tr>
              </thead>
              <tbody>
                {history.map((entry) => (
                  <tr key={entry.id}>
                    <td>{entry.question}</td>
                    <td>{entry.answer}</td>
                    <td>{new Date(entry.created_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {activeTab === 'analytics' && (
        <div className="card">
          <h2>Analytics</h2>
          {analytics ? (
            <div>
              <div className="badge">Documents: {analytics.total_documents}</div>
              <div className="badge" style={{ marginLeft: 8 }}>
                Questions: {analytics.total_questions}
              </div>
              <div style={{ marginTop: 18 }}>
                <h3>Recent Conversations</h3>
                {analytics.recent_conversations.length === 0 ? (
                  <p>No conversations available.</p>
                ) : (
                  <ul>
                    {analytics.recent_conversations.map((conversation) => (
                      <li key={conversation.id}>
                        <strong>{conversation.user}</strong>: {conversation.question}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
              <div style={{ marginTop: 18 }}>
                <h3>Most Active Users</h3>
                {analytics.most_active_users.length === 0 ? (
                  <p>No active users yet.</p>
                ) : (
                  <ul>
                    {analytics.most_active_users.map((user) => (
                      <li key={user.name}>{user.name}: {user.questions} questions</li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          ) : (
            <p>Loading analytics...</p>
          )}
        </div>
      )}
    </div>
  );
}

export default App;
