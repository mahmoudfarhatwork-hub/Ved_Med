import React from 'react';
import { invoke } from '@tauri-apps/api/core';
import ReactDOM from 'react-dom/client';
import App from './App';
import './styles.css';
import { configureApiBase } from './api';

async function bootstrap() {
  try {
    const runtimeApiBase = await invoke<string>('get_api_base_url');
    configureApiBase(runtimeApiBase);
  } catch {
    // Browser preview/dev fallback; production Tauri uses the Rust-selected URL.
    configureApiBase(import.meta.env.VITE_API_BASE_URL || (import.meta.env.PROD ? 'https://vetmed.local:8765' : 'http://127.0.0.1:8765'));
  }

  ReactDOM.createRoot(document.getElementById('root')!).render(
    <React.StrictMode><App /></React.StrictMode>,
  );
}

void bootstrap();
