import { useEffect, useRef, useState } from 'react';
import { api } from '../api';

export default function Chat() {
  const [messages, setMessages] = useState([]);
  const [message, setMessage] = useState('');
  const [sessionId, setSessionId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  async function send(event) {
    event.preventDefault();
    if (!message.trim() || loading) return;
    const text = message.trim();
    setMessages((current) => [...current, { role: 'tester', content: text }]);
    setMessage('');
    setLoading(true);
    setError('');
    try {
      const data = await api('/api/chat', { method: 'POST', body: JSON.stringify({ session_id: sessionId, message: text }) });
      setSessionId(data.session_id);
      setMessages((current) => [...current, { role: 'agent', content: data.reply, state: data.state, bugStatus: data.bug_status, bugId: data.bug_id }]);
    } catch (failure) {
      setError(failure.message);
    } finally {
      setLoading(false);
    }
  }

  return <main className="page chat-page"><header className="page-header"><div><p className="eyebrow">New report</p><h1>Talk to the Triage Agent</h1></div></header>
    {error && <div className="error-state">{error}</div>}
    <section className="chat-panel">
      <div className="chat-messages">
        {messages.length === 0 && <div className="empty-state">Describe what failed, where it failed, and what you expected.</div>}
        {messages.map((item, index) => <div key={index} className={`bubble ${item.role}`}>
          <span>{item.role === 'tester' ? 'You' : 'Triage Agent'}</span>
          <p>{item.content}</p>
          {item.bugStatus && <strong>{item.bugStatus === 'DUPLICATE' ? `Duplicate of BUG-${item.bugId?.slice(-6).toUpperCase()}` : item.bugStatus}</strong>}
        </div>)}
        {loading && <div className="bubble agent"><span>Triage Agent</span><p className="typing">Analyzing report...</p></div>}
        <div ref={endRef} />
      </div>
      <form className="chat-input" onSubmit={send}><input value={message} onChange={(event) => setMessage(event.target.value)} placeholder="Describe the bug..." disabled={loading} /><button className="button primary" disabled={loading || !message.trim()}>Send</button></form>
    </section>
  </main>;
}
