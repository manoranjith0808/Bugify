import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../auth';

export default function Navbar() {
  const { role, name, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate('/login');
  }

  return (
    <nav className="navbar">
      <NavLink className="brand" to="/">Bugify</NavLink>
      <div className="nav-links">
        {role === 'tester' && <><NavLink to="/chat">Report bug</NavLink><NavLink to="/my-bugs">My bugs</NavLink></>}
        {role === 'lead' && <NavLink to="/review">Review queue</NavLink>}
        {(role === 'developer' || role === 'lead') && <NavLink to="/dashboard">Dashboard</NavLink>}
        <NavLink to="/notifications">Notifications</NavLink>
      </div>
      <div className="nav-user"><span>{name}</span><button className="button ghost small" onClick={handleLogout}>Logout</button></div>
    </nav>
  );
}
