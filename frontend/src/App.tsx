import { AuthProvider } from './context/AuthContext';
import { AppRouter } from './routes/AppRouter';

/**
 * TestPilot Root Application Component (Day 16)
 * Wraps routing in JWT AuthProvider.
 */
export default function App() {
  return (
    <AuthProvider>
      <AppRouter />
    </AuthProvider>
  );
}
