import json
import urllib.request
import pandas as pd

# 1. อ่านช่วงวันที่จากไฟล์ไฟฟ้าที่มีอยู่ เพื่อให้ช่วงเวลาตรงกัน 100%
df_elec = pd.read_csv("electricity_data.csv")
start_date = df_elec["date"].min()
end_date = (
    pd.to_datetime(df_elec["date"].max()) + pd.offsets.MonthEnd(0)
).strftime("%Y-%m-%d")

print(
    f"กำลังดึงข้อมูลสภาพอากาศกรุงเทพฯ ช่วงวันที่ {start_date} ถึง"
    f" {end_date} ..."
)

# 2. เรียกข้อมูลจาก Open-Meteo Historical Weather API (ฟรี ไม่ต้องใช้ API Key)
url = (
    f"https://archive-api.open-meteo.com/v1/archive?"
    f"latitude=13.7563&longitude=100.5018"
    f"&start_date={start_date}&end_date={end_date}"
    f"&daily=temperature_2m_max,temperature_2m_mean"
    f"&timezone=Asia%2FBangkok"
)

req = urllib.request.urlopen(url)
data = json.loads(req.read().decode("utf-8"))

# 3. แปลงข้อมูลรายวันให้เป็นรายเดือน (ให้ตรงกับข้อมูลไฟฟ้าของ สนพ.)
df_daily = pd.DataFrame({
    "time": pd.to_datetime(data["daily"]["time"]),
    "temp_max": data["daily"]["temperature_2m_max"],
    "temp_mean": data["daily"]["temperature_2m_mean"],
})

# จัดกลุ่มตามเดือน โดยใช้วันที่ 1 ของแต่ละเดือนเป็นตัวแทน (เช่น 1986-01-01)
df_daily["date"] = df_daily["time"].dt.to_period("M").dt.to_timestamp()

df_weather = (
    df_daily.groupby("date", as_index=False)
    .agg(
        max_temp_c=("temp_max", "max"),  # อุณหภูมิสูงสุดในเดือนนั้น
        avg_temp_c=("temp_mean", "mean"),  # อุณหภูมิเฉลี่ยทั้งเดือน
    )
    .round(2)
)

df_weather["date"] = df_weather["date"].dt.strftime("%Y-%m-%d")

# 4. บันทึกเป็นไฟล์ CSV
df_weather.to_csv("weather_data.csv", index=False)

print(f"สำเร็จ! ได้ข้อมูลสภาพอากาศทั้งหมด {len(df_weather)} เดือน")
print(df_weather.head())