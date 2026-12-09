import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App';
import { despertarApi } from './api/datos';
import './styles/fuentes.css';
import './styles/tokens.css';
import './styles/app.css';
import './styles/vistas.css';

void despertarApi(); // T-60: la API del plan gratuito tarda en arrancar

createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>);
