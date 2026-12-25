import { Navigate } from 'react-router-dom';
import { documentRoute } from '@/services/docs';
export const HomePage = () => <Navigate to={documentRoute('/README.md')} replace />;
