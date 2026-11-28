# SMART CITY INTELLIGENCE SYSTEM (SCIS)
### Advanced AI-Powered Smart City Digital Intelligence Platform

An end-to-end intelligent city management platform that collects, monitors, analyzes, and visualizes urban infrastructure telemetry across 8 city zones with real-time analytics, GIS maps, IoT sensor data, and interactive dashboards.

---

## 🚀 Quick Start (Easiest Way)

Simply double-click:
```
start_all.bat
```
This automatically launches both the **FastAPI Backend** and the **Vite React Frontend** in separate terminal windows.

---

## 💻 Manual Start (Terminal Commands)

### 1. Start the Backend API (FastAPI)
Open a terminal in the project root:
```bash
cd backend
python run.py
```
- The backend will start on **`http://localhost:8000`**
- Interactive Swagger API Documentation is available at **`http://localhost:8000/docs`**
- The database is auto-created (`smart_city.db`) and pre-seeded with 8 city zones, 69 sensors, and 200+ telemetry records.

### 2. Start the Frontend UI (React + Vite)
Open a second terminal in the project root:
```bash
cd frontend
npm run dev
```
- The application will be running at **`http://localhost:5173`**
- Network requests to `/api/*` are automatically proxied to `http://localhost:8000`.

---

## 🔑 Login Credentials

Use the default administrator account to access all features:

- **Email:** `admin@smartcity.com`
- **Password:** `Admin@123`
- **Role:** Super Admin (Full system control)

---

## 🏙️ System Modules & Features

| Module | Features & Capabilities |
|---|---|
| **Overview Dashboard** | Real-time counts across all 8 zones, 69 IoT sensors, AQI gauge, traffic status, active emergency count, energy & water consumption, dynamic Recharts |
| **Smart Traffic** | Vehicle count, congestion classification, road conditions, speed monitoring, and zone-based filtering |
| **Air Quality & Pollution** | AQI breakdown, PM2.5, PM10, CO2, NO2, SO2, Ozone metrics, and environmental alerts |
| **Weather Intelligence** | Temperature, humidity, wind speed, rainfall, atmospheric pressure, and weather conditions |
| **Emergency Management** | Incident lifecycle (Reported → Verified → Assigned → In Progress → Resolved → Closed), severity badges, response time tracking |
| **Smart Electricity** | Power consumption (kWh), peak load (kW), building type categorization, and historical usage |
| **Smart Water** | Water consumption (Liters), reservoir tank level (%), pH level, turbidity, and leakage detection |
| **Smart Waste** | Waste generation tracking (kg), organic/recyclable categories, collection vehicle assignments, and route schedules |
| **GIS City Map** | Interactive Leaflet geospatial map with multi-layer toggles (traffic, pollution, incidents, sensors), dark/light tile support |
| **IoT Sensor Fleet** | Device registry (69 sensors across all 8 zones), status indicators (active/maintenance/offline), telemetry logs |
| **AI City Assistant** | Natural language urban analytics assistant with context-aware data queries and local analytics fallback |
| **AI Predictive Analytics** | Congestion forecasting, pollution trends, and hotspot risk clustering |
| **Reports Center** | Exportable reports with date range, zone, and department filtering |
| **Notifications Center** | Severity-based alert dispatch (High AQI, Heavy Traffic, Emergency alerts) with read/unread tracking |
| **User & Role Management** | Role-based access control (Super Admin, City Admin, Department Operator, Public User) |
| **System Settings** | Configuration parameters, data refresh rates, and audit logs |

---

## 🛠️ Technology Stack

- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS v4, Lucide Icons, Recharts, Leaflet, React Router v7
- **Backend:** Python 3.11, FastAPI, SQLAlchemy ORM, Pydantic v2, Passlib (bcrypt), Python-JOSE (JWT)
- **Database:** SQLite (local development with zero external setup) / PostgreSQL + PostGIS ready
- **Authentication:** JWT Bearer tokens with 30-minute expiry and role-based permissions

---

## 📁 Project Structure

```
traffic/
├── backend/
│   ├── app/
│   │   ├── api/            # 16 REST router endpoints
│   │   ├── core/           # Config, Security (JWT/Bcrypt), Database engine
│   │   ├── models/         # 27 SQLAlchemy ORM models
│   │   ├── schemas/        # Pydantic request/response validation schemas
│   │   ├── services/       # Business logic and database seeders
│   │   └── main.py         # FastAPI application entrypoint
│   ├── requirements.txt    # Python dependencies
│   ├── run.py              # Server runner
│   └── smart_city.db       # SQLite database with pre-populated seed data
├── frontend/
│   ├── src/
│   │   ├── components/     # StatCard, DataTable, Leaflet CityMap, Recharts
│   │   ├── contexts/       # AuthContext, ThemeContext (Dark/Light)
│   │   ├── pages/          # 16 functional city management pages
│   │   ├── services/       # Axios API client services
│   │   └── types/          # TypeScript interfaces for all data models
│   ├── package.json
│   └── vite.config.ts      # Vite config with /api proxy to port 8000
├── run_backend.bat         # Single script to launch backend
├── run_frontend.bat        # Single script to launch frontend
└── start_all.bat           # 1-click launcher for both services
```
