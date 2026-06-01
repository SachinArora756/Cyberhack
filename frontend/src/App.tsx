import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import Layout from './components/Layout';
import Home from './pages/Home';
import Login from './pages/Login';
import Signup from './pages/Signup';
import Dashboard from './pages/Dashboard';
import ModulePage from './pages/ModulePage';
import NotesPage from './pages/NotesPage';
import FilesPage from './pages/FilesPage';
import MonitoringPage from './pages/MonitoringPage';
import RAGPage from './pages/RAGPage';
import AISecurityLab from './pages/AISecurityLab';
import AgenticSecurityLab from './pages/AgenticSecurityLab';
import AgentsPage from './pages/AgentsPage';
import MCPPage from './pages/MCPPage';
import GraphQLPage from './pages/GraphQLPage';

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated } = useAuth();
  return isAuthenticated ? <>{children}</> : <Navigate to="/login" />;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Layout />}>
            <Route index element={<Home />} />
            <Route path="login" element={<Login />} />
            <Route path="signup" element={<Signup />} />
            <Route path="dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
            <Route path="modules/:moduleId" element={<ModulePage />} />
            <Route path="notes" element={<ProtectedRoute><NotesPage /></ProtectedRoute>} />
            <Route path="files" element={<ProtectedRoute><FilesPage /></ProtectedRoute>} />
            <Route path="monitoring" element={<ProtectedRoute><MonitoringPage /></ProtectedRoute>} />
            <Route path="graphql" element={<GraphQLPage />} />
            <Route path="modules/graphql" element={<Navigate to="/graphql" replace />} />
            <Route path="rag" element={<RAGPage />} />
            <Route path="ai-security" element={<AISecurityLab />} />
            <Route path="agentic-security" element={<AgenticSecurityLab />} />
            <Route path="agents" element={<ProtectedRoute><AgentsPage /></ProtectedRoute>} />
            <Route path="mcp" element={<MCPPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
