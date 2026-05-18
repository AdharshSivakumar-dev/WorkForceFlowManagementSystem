# WorkforceFlow Management System

A high-performance, enterprise-grade workforce management platform featuring advanced AI-driven attrition intelligence, automated HR interventions, and real-time activity monitoring.

## Project Overview

WorkforceFlow is a dual-phase application designed to streamline human resource operations and leverage machine learning to predict workforce trends. The system is built with a modern glassmorphic UI, providing a premium experience for both administrators and employees.

### Phase 1: Core Workforce Management
- **User Authentication:** Secure JWT-based authentication system with automatic token refresh.
- **Role-Based Access Control:** Fine-grained permissions for Admin, HR, and Employee roles.
- **Employee Directory:** Comprehensive management of employee profiles, department structures, and job positions.
- **Attendance Management:** Digital clock-in/out system with historical record tracking.
- **Leave Management System:** Full approval workflow for leave requests with automated email notifications.
- **Internal Messaging:** Secure, real-time departmental chat functionality.

### Phase 2 & 3: Advanced Attrition Intelligence & AI Monitoring System
- **AI Prediction Engine:** Proprietary machine learning implementation for analyzing workforce data and predicting attrition probability.
- **Attrition Risk Scoring:** Categorization of employees into High, Medium, and Low risk tiers based on historical patterns.
- **Smart Notification & Alert Engine:** Intelligent unread notification lists with database-backed escalation toggles (Email, Slack, SMS).
- **Automated Alerts Escalation:** Manual and automated rules-based alerts escalation paths to senior leadership with dynamic visual badges.
- **HR Decision Support & Recommendations:** Statistical retention success forecasting, strategic executive summaries, and action-ready playbooks.
- **Advanced CSV Report Compiler:** Real-time generation, compilation, and download of structured, custom-filtered workforce data.
- **Predictive stability indices:** Departmental growth/decline predictors with interactive forecasting comparison charts.
- **Real-Time Activity Logs:** WebSocket-driven live monitoring of system-wide administrative and employee events.

## Technology Stack

### Backend
- **Core:** FastAPI (Python 3.12+)
- **Database:** PostgreSQL with SQLAlchemy ORM
- **Machine Learning:** Scikit-learn, Pandas, NumPy
- **Authentication:** OAuth2 with JWT (Jose)
- **Real-time:** WebSockets
- **Task Automation:** Background tasks for email dispatch

### Frontend
- **Framework:** React 18 with Vite
- **Styling:**  Tailwind CSS 4.0 
- **State Management:** Zustand
- **Icons:** Lucide React
- **UI Components:** Custom Glassmorphism design system

## Project Structure

```text
WorkforceFlowSystem/
├── backend/                # FastAPI application
│   ├── app/                # Application core logic
│   │   ├── models/         # SQLAlchemy database models
│   │   ├── routers/        # REST API endpoints
│   │   ├── schemas/        # Pydantic data validation models
│   │   ├── services/       # Business logic layer
│   │   ├── ml/             # Machine Learning engine
│   │   └── core/           # Configuration and security
│   ├── uploads/            # Storage for processed datasets
│   ├── seed.py             # Database initialization and sample data script
│   └── requirements.txt    # Python dependencies
├── frontend/               # React application
│   ├── src/
│   │   ├── components/     # Reusable UI architecture
│   │   ├── pages/          # Application views and routing
│   │   ├── store/          # Zustand global state
│   │   └── lib/            # Axios and utility configurations
└── .gitignore              # Unified repository exclusion rules
```

## Installation and Setup

### Prerequisites
- Python 3.12 or higher
- Node.js 18 or higher
- PostgreSQL database instance

### Backend Configuration
1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Initialize virtual environment:
   ```bash
   python -m venv venv
   # Activation:
   # Windows: venv\Scripts\activate
   # Unix/macOS: source venv/bin/activate
   ```
3. Install required packages:
   ```bash
   pip install -r requirements.txt
   ```
4. Environment Setup:
   - Create a `.env` file based on `.env.example`.
   - Configure your PostgreSQL `DATABASE_URL`.
   - Configure SMTP credentials for email notifications.
5. Database Initialization:
   ```bash
   python seed.py
   ```
6. Launch API Server:
   ```bash
   uvicorn app.main:app --reload
   ```

### Frontend Configuration
1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Launch Development Server:
   ```bash
   npm run dev
   ```

## API Documentation
Once the backend server is running, the interactive Swagger documentation is available at:
`http://localhost:8000/docs`
