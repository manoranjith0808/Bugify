import { Navigate, Route, Routes } from 'react-router-dom';
import { useAuth } from './auth';
import Navbar from './components/Navbar';
import ProtectedRoute from './components/ProtectedRoute';
import Login from './pages/Login';
import Chat from './pages/Chat';
import MyBugs from './pages/MyBugs';
import ReviewQueue from './pages/ReviewQueue';
import Dashboard from './pages/Dashboard';
import Notifications from './pages/Notifications';
import BugDetail from './pages/BugDetail';

function Home() {
  const { role } = useAuth();
  if (role === 'tester') return <Navigate to="/chat" replace />;
  if (role === 'lead') return <Navigate to="/review" replace />;
  if (role === 'developer') return <Navigate to="/dashboard" replace />;
  return <Navigate to="/login" replace />;
}

export default function App() {
  const { token } = useAuth();
  return <>
    {token && <Navbar />}
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/" element={<ProtectedRoute><Home /></ProtectedRoute>} />
      <Route path="/chat" element={<ProtectedRoute roles={['tester']}><Chat /></ProtectedRoute>} />
      <Route path="/my-bugs" element={<ProtectedRoute roles={['tester']}><MyBugs /></ProtectedRoute>} />
      <Route path="/review" element={<ProtectedRoute roles={['lead']}><ReviewQueue /></ProtectedRoute>} />
      <Route path="/dashboard" element={<ProtectedRoute roles={['developer', 'lead']}><Dashboard /></ProtectedRoute>} />
      <Route path="/notifications" element={<ProtectedRoute><Notifications /></ProtectedRoute>} />
      <Route path="/bugs/:id" element={<ProtectedRoute><BugDetail /></ProtectedRoute>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  </>;
}
