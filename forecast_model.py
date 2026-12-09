import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from prophet import Prophet
from sqlalchemy import create_engine

db_password = "YOUR_PASSWORD"
engine = create_engine(
    f"postgresql://postgres:{db_password}@localhost:5432/electricity_forecast"
)

# 2. ดึงข้อมูลที่คำนวณ SQL Window Functions เสร็จแล้วจาก PostgreSQL
df = pd.read_sql(
    "SELECT * FROM v_electricity_analysis ORDER BY record_date", engine
)
df["record_date"] = pd.to_datetime(df["record_date"])
df["year"] = df["year"].astype(int)
df["month"] = df["month"].astype(int)

# ---------------------------------------------------------
# ส่วนที่ 1: วิเคราะห์ผลกระทบของอุณหภูมิต่อยอดใช้ไฟ (ช่วง 10 ปีล่าสุด)
# (ใช้ข้อมูล 10 ปีล่าสุดเพื่อไม่ให้การเติบโตทางเศรษฐกิจยุค 1986 มาบิดเบือนค่าความสัมพันธ์)
# ---------------------------------------------------------
df_recent = df[df["year"] >= df["year"].max() - 9].copy()

corr = df_recent["max_temp_c"].corr(df_recent["peak_mw"])
slope, intercept = np.polyfit(df_recent["max_temp_c"], df_recent["peak_mw"], 1)

print("=" * 55)
print("📊 ผลการวิเคราะห์ผลกระทบจากสภาพอากาศ (10 ปีล่าสุด)")
print(f"• ค่าสหสัมพันธ์ (Correlation): {corr:.2f}")
print(
    f"• ทุกๆ อุณหภูมิที่สูงขึ้น +1°C ยอดใช้ไฟสูงสุดจะเพิ่มขึ้นเฉลี่ย: {slope:,.2f}"
    " MW"
)
print("=" * 55)

# วาดกราฟ Scatter Plot + เส้นแนวโน้ม และบันทึกเป็นรูปภาพ
plt.figure(figsize=(8, 5))
plt.scatter(
    df_recent["max_temp_c"],
    df_recent["peak_mw"],
    alpha=0.6,
    color="#1f77b4",
    label="Actual Monthly Data",
)
x_vals = np.linspace(
    df_recent["max_temp_c"].min(), df_recent["max_temp_c"].max(), 100
)
plt.plot(
    x_vals,
    intercept + slope * x_vals,
    color="#d62728",
    linewidth=2,
    label=f"Trend (+{slope:,.0f} MW per +1°C)",
)
plt.title("Impact of Max Temperature on Peak Electricity Demand (Last 10 Years)")
plt.xlabel("Max Temperature (°C)")
plt.ylabel("Peak Load (MW)")
plt.legend()
plt.grid(True, linestyle="--", alpha=0.5)
plt.savefig("temp_impact_chart.png", dpi=300, bbox_inches="tight")
plt.close()

# ---------------------------------------------------------
# ส่วนที่ 2: สร้างโมเดลพยากรณ์ล่วงหน้า 12 เดือนด้วย Meta Prophet
# ---------------------------------------------------------
print("\n⏳ กำลังเทรนโมเดลพยากรณ์ Prophet ...")

# เตรียมคอลัมน์ตามมาตรฐานของ Prophet (ds = วันที่, y = ค่าที่ต้องการทำนาย)
df_prophet = df[["record_date", "peak_mw", "max_temp_c"]].rename(
    columns={"record_date": "ds", "peak_mw": "y"}
)

model = Prophet(
    yearly_seasonality=True, weekly_seasonality=False, daily_seasonality=False
)
model.add_regressor("max_temp_c")  # ใส่อุณหภูมิเป็นตัวแปรร่วมทำนาย
model.fit(df_prophet)

# สร้างตารางวันที่ล่วงหน้า 12 เดือน
future = model.make_future_dataframe(periods=12, freq="MS")

# เติมค่าอุณหภูมิ: อดีตใช้ค่าจริง ส่วนอนาคต 12 เดือนใช้ค่าเฉลี่ยรายเดือนของ 10 ปีล่าสุด
temp_lookup = df_prophet.set_index("ds")["max_temp_c"].to_dict()
monthly_avg_temp = df_recent.groupby("month")["max_temp_c"].mean().to_dict()

future["max_temp_c"] = future["ds"].map(temp_lookup)
missing_mask = future["max_temp_c"].isna()
future.loc[missing_mask, "max_temp_c"] = future.loc[
    missing_mask, "ds"
].dt.month.map(monthly_avg_temp)

# สั่งพยากรณ์
forecast = model.predict(future)

# วาดกราฟผลการพยากรณ์ (เน้นช่วง 5 ปีล่าสุด + อนาคต 12 เดือน)
fig = model.plot(forecast)
plt.xlim(
    pd.to_datetime(f"{df['year'].max() - 4}-01-01"),
    forecast["ds"].max() + pd.DateOffset(months=1),
)
plt.title("Thailand Peak Load Forecast (Next 12 Months with Weather Regressor)")
plt.xlabel("Date")
plt.ylabel("Peak Load (MW)")
plt.savefig("forecast_chart.png", dpi=300, bbox_inches="tight")
plt.close()

# ---------------------------------------------------------
# ส่วนที่ 3: บันทึกตารางผลพยากรณ์กลับเข้า PostgreSQL เพื่อใช้ใน Power BI
# ---------------------------------------------------------
result_df = forecast[["ds", "yhat", "yhat_lower", "yhat_upper"]].rename(
    columns={
        "ds": "record_date",
        "yhat": "predicted_peak_mw",
        "yhat_lower": "lower_bound_mw",
        "yhat_upper": "upper_bound_mw",
    }
)

# รวมข้อมูลจริงและอุณหภูมิเข้าด้วยกันในตารางเดียว
result_df = result_df.merge(
    df[["record_date", "peak_mw", "moving_avg_12m_mw", "yoy_growth_pct"]],
    on="record_date",
    how="left",
)
result_df = result_df.merge(
    future[["ds", "max_temp_c"]].rename(columns={"ds": "record_date"}),
    on="record_date",
    how="left",
)

# ปัดเศษทศนิยม 2 ตำแหน่งให้อ่านง่าย
cols_to_round = [
    "predicted_peak_mw",
    "lower_bound_mw",
    "upper_bound_mw",
    "peak_mw",
    "moving_avg_12m_mw",
    "yoy_growth_pct",
    "max_temp_c",
]
result_df[cols_to_round] = result_df[cols_to_round].round(2)

result_df.to_sql("forecast_results", engine, if_exists="replace", index=False)

print("\n✅ สำเร็จ! บันทึกตาราง 'forecast_results' ลง PostgreSQL เรียบร้อย")
print("\nตัวอย่างผลพยากรณ์ 12 เดือนข้างหน้า:")
print(
    result_df[
        ["record_date", "max_temp_c", "predicted_peak_mw", "upper_bound_mw"]
    ].tail(12)
)