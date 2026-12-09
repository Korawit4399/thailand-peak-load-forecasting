import glob
import os
import pandas as pd

# 1. ค้นหาไฟล์ Excel ของ สนพ. ในโฟลเดอร์อัตโนมัติ
excel_files = [
    f
    for f in glob.glob("*.xls*")
    if not f.startswith("~$") and "5.2-5" in f
]
if not excel_files:
  excel_files = [f for f in glob.glob("*.xls*") if not f.startswith("~$")]

file_path = excel_files[0]
print(f"กำลังอ่านไฟล์: {file_path}")

# 2. อ่านข้อมูลจากชีต T5.2-5M
df_raw = pd.read_excel(file_path, sheet_name="T5.2-5M", header=None)

month_map = {
    "JAN": "01",
    "FEB": "02",
    "MAR": "03",
    "APR": "04",
    "MAY": "05",
    "JUN": "06",
    "JUL": "07",
    "AUG": "08",
    "SEP": "09",
    "OCT": "10",
    "NOV": "11",
    "DEC": "12",
}

cleaned_rows = []
current_year = None

# 3. วนลูปดึงเฉพาะปี เดือน และค่าตัวเลขสำคัญ
for _, row in df_raw.iterrows():
  col_a = str(row[0]).strip().upper()

  # เช็กว่าเป็นแถวหัวปี ค.ศ. หรือไม่ (เช่น 1986, 1987)
  year_str = col_a.replace(".0", "")
  if year_str.isdigit() and len(year_str) == 4:
    current_year = int(year_str)

  # เช็กว่าเป็นแถวชื่อเดือน JAN - DEC หรือไม่
  elif col_a in month_map and current_year is not None:
    date_str = f"{current_year}-{month_map[col_a]}-01"
    cleaned_rows.append({
        "date": date_str,
        "peak_mw": float(row[1]),
        "generation_gwh": float(row[2]),
        "load_factor": float(row[3]),
    })

# 4. บันทึกเป็นไฟล์ CSV สะอาดๆ
df_clean = pd.DataFrame(cleaned_rows)
df_clean.to_csv("electricity_data.csv", index=False)

print(f"สำเร็จ! ได้ข้อมูลทั้งหมด {len(df_clean)} เดือน")
print(df_clean.head())  # แสดงตัวอย่าง 5 แถวแรก