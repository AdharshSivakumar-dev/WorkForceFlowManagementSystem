import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import './index.css'
import { Toaster } from 'react-hot-toast'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
    <Toaster 
      position="top-right"
      toastOptions={{
        className: 'dark:bg-[#1a1a1a] dark:text-white glass-panel',
        style: {
          borderRadius: '10px',
        },
      }}
    />
  </React.StrictMode>,
)
