import pandas as pd
from sqlalchemy import create_engine

db_password = "YOUR_PASSWORD"

# สร้างการเชื่อมต่อกับฐานข้อมูล electricity_forecast
engine = create_engine(
    f"postgresql://postgres:{db_password}@localhost:5432/electricity_forecast"
)

# อ่านไฟล์ CSV ทั้ง 2 ไฟล์
df_elec = pd.read_csv("electricity_data.csv")
df_weather = pd.read_csv("weather_data.csv")

# แปลงคอลัมน์ date ให้เป็นชนิดวันที่ (Date) จริงๆ ในฐานข้อมูล
df_elec["date"] = pd.to_datetime(df_elec["date"])
df_weather["date"] = pd.to_datetime(df_weather["date"])

# ส่งข้อมูลขึ้น PostgreSQL สร้างเป็น 2 ตาราง
df_elec.to_sql("electricity_data", engine, if_exists="replace", index=False)
df_weather.to_sql("weather_data", engine, if_exists="replace", index=False)

print("นำเข้าข้อมูลเข้าสู่ PostgreSQL สำเร็จทั้ง 2 ตารางเรียบร้อย!")