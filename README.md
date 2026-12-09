# Thailand Peak Electricity Demand & Weather Impact Forecasting

An end-to-end Data Analytics & Machine Learning pipeline simulating EGAT System Operator workload to analyze how rising temperatures impact Thailand's peak electricity demand and forecast future load capacity.

## Data Pipeline Architecture
1. **Data Ingestion & Cleaning (Python):** Extracted 40-year historical peak demand records from EPPO (สนพ.) and fetched daily/monthly Bangkok weather data via Open-Meteo REST API.
2. **Data Warehousing & Feature Engineering (PostgreSQL):** Stored normalized datasets and utilized **SQL Window Functions** (`AVG() OVER`, `LAG()`) to compute 12-month moving averages and Year-over-Year (YoY) growth rates.
3. **Statistical Analysis & Forecasting (Python / Meta Prophet):** Quantified the correlation between max temperature and peak load (MW increase per +1°C) and trained a time-series forecasting model with weather regressors to predict 12-month future demand.
4. **Business Intelligence (Power BI):** Built a 2-page interactive dashboard visualizing historical trends, temperature sensitivity, and upper/lower confidence bounds for capacity planning.

## Dashboard Preview
### Page 1: Historical Trends & Weather Impact
![Dashboard Page 1](dashboard_page1.png)

### Page 2: 12-Month Peak Load Forecast
![Dashboard Page 2](dashboard_page2.png)
