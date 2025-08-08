# Vehicle Production Dashboard

## Setup Instructions
1. **Clone repository**:
   ```bash
   git clone https://github.com/yourusername/vehicle_dashboard.git
   cd vehicle_dashboard
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run backend data processor**:
   ```bash
   cd backend
   python main.py
   ```

4. **Launch dashboard**:
   ```bash
   cd frontend
   streamlit run app.py
   ```

## Deployment to GitHub
1. Create new repository at [github.com/new](https://github.com/new)
   - Name: `vehicle_dashboard`
   - Description: "Dashboard for analyzing vehicle production trends (2021-2024)"
2. Run these commands in project root:
```bash
git init
git add .
git commit -m "Initial commit: Vehicle dashboard with year filtering and growth analysis"
git remote add origin https://github.com/<your-username>/vehicle_dashboard.git
git push -u origin main
```

## Data Assumptions
1. **Time Period**: Analysis covers 2021-2024
2. **Vehicle Categories**: 
   - Two Wheelers (motorcycles, scooters)
   - Three Wheelers (auto-rickshaws)
   - Four Wheelers (passenger vehicles)
3. **Data Sources**:
   - Production figures from automotive manufacturers
   - Yearly aggregates (monthly data not available)
4. **Calculation Methods**:
   - Growth rates calculated as YoY percentage change
   - Market share based on total production volume

## Feature Roadmap
### Near-term (Q3 2025)
- [ ] Manufacturer performance comparison
- [ ] Regional production breakdown
- [ ] Electric vs ICE vehicle analysis

### Mid-term (Q4 2025)
- [ ] Predictive modeling for 2025-2030
- [ ] Supply chain risk indicators
- [ ] Competitor benchmarking

### Long-term (2026)
- [ ] Global market expansion analysis
- [ ] Investment opportunity scoring
- [ ] Regulatory impact simulator
