-- สร้าง View (ตารางเสมือนที่อัปเดตอัตโนมัติ) รวมข้อมูลไฟฟ้า + อากาศ + ตัวชี้วัดเชิงลึก
CREATE OR REPLACE VIEW v_electricity_analysis AS
WITH joined_data AS (
    SELECT 
        e.date::date AS record_date,
        EXTRACT(YEAR FROM e.date) AS year,
        EXTRACT(MONTH FROM e.date) AS month,
        e.peak_mw,
        e.generation_gwh,
        e.load_factor,
        w.max_temp_c,
        w.avg_temp_c
    FROM electricity_data e
    INNER JOIN weather_data w ON e.date = w.date
)
SELECT 
    record_date,
    year,
    month,
    peak_mw,
    generation_gwh,
    load_factor,
    max_temp_c,
    avg_temp_c,
    
    -- 1. Window Function: ค่าเฉลี่ยการใช้ไฟย้อนหลัง 12 เดือน (12-Month Moving Average)
    -- ช่วยตัดความผันผวนตามฤดูกาลออก เพื่อดูแนวโน้มการเติบโตระยะยาวที่แท้จริง
    ROUND(AVG(peak_mw) OVER (
        ORDER BY record_date 
        ROWS BETWEEN 11 PRECEDING AND CURRENT ROW
    )::numeric, 2) AS moving_avg_12m_mw,

    -- 2. Window Function: ดึงยอดใช้ไฟของเดือนเดียวกันในปีที่แล้วมาเทียบ (YoY Lag)
    LAG(peak_mw, 12) OVER (ORDER BY record_date) AS prev_year_peak_mw,

    -- 3. คำนวณอัตราการเติบโตเทียบกับปีก่อน (% YoY Growth)
    ROUND((
        (peak_mw - LAG(peak_mw, 12) OVER (ORDER BY record_date)) 
        / NULLIF(LAG(peak_mw, 12) OVER (ORDER BY record_date), 0) * 100
    )::numeric, 2) AS yoy_growth_pct

FROM joined_data
ORDER BY record_date;

-- ทดลองดึงข้อมูล 15 แถวล่าสุดขึ้นมาตรวจสอบผลลัพธ์
SELECT * FROM v_electricity_analysis 
ORDER BY record_date DESC 
LIMIT 15;