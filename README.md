# Thai AI Image Generator — mng.cs19AI

โปรแกรมสร้างภาพด้วย AI ผ่าน OpenRouter API รองรับทุกโมเดล image-gen ที่ OpenRouter มี
(ดึงรายการสดจาก API) เช่น FLUX.2, Seedream, Grok Imagine, Nano Banana, GPT Image
หรือพิมพ์เพิ่มโมเดลเองก็ได้

สร้างด้วย FastAPI backend + pywebview (หน้าต่างเดสก์ท็อป ครอบเว็บ UI ตัวเดียวกัน)
เปิดผ่านมือถือ/แท็บเล็ตในวง WiFi เดียวกันได้ด้วยถ้าเปิดโหมด LAN ในเมนูตั้งค่า

## โครงสร้างโปรเจกต์

```
image_generator/
├── main.py                    # entry point (เช็ค dependency + เปิดหน้าต่าง)
├── requirements.txt
├── backend/
│   ├── config.py               # path และค่า default ทั้งหมด
│   ├── server.py                # FastAPI routes
│   └── core/                    # business logic — ไม่รู้จัก tkinter/FastAPI เลย
│       ├── env_store.py         # อ่าน/เขียน .env (API key)
│       ├── settings_store.py    # settings.json
│       ├── history_store.py     # history.json + thumbnail + CSV export
│       ├── openrouter_client.py # เรียก OpenRouter API
│       ├── pricing_cache.py     # cache รายการโมเดล
│       └── model_registry.py    # รวมโมเดล + resolve พารามิเตอร์ต่อโมเดล
└── frontend/
    ├── index.html
    ├── styles.css               # CS19 Dark Terminal theme
    └── app.js
```

## ติดตั้ง

```bash
pip install -r requirements.txt
```

## รัน

```bash
python main.py              # หน้าต่างเดสก์ท็อป, เข้าถึงได้เฉพาะเครื่องนี้
python main.py --lan        # เหมือนกัน แต่เปิดให้มือถือ/แท็บเล็ตใน WiFi เดียวกันเข้าได้ด้วย
python main.py --server-only  # รันแค่ backend เฉยๆ (ไว้ deploy ขึ้น hosting จริง)
```

ครั้งแรกที่รัน ถ้ายังไม่มีไลบรารีที่จำเป็น โปรแกรมจะเปิดหน้าต่างบอกวิธีติดตั้งพร้อมคำสั่งคัดลอกไปวางได้เลย

## ตั้งค่า API key

เปิดโปรแกรม → กด "// settings" → ใส่ OpenRouter API key → กด "บันทึก" → กด "// ทดสอบ key และดูเครดิตคงเหลือ"
เพื่อยืนยันว่าใช้งานได้

## Deploy ขึ้น hosting จริง (ในอนาคต)

`backend/server.py` เป็น FastAPI app มาตรฐาน ไม่ผูกกับ pywebview เลย ดังนั้น deploy ได้ตรงๆ ด้วย:

```bash
uvicorn backend.server:app --host 0.0.0.0 --port 8765
```

หรือรัน `python main.py --server-only` บน hosting ที่มีอยู่ ถ้าจะเปิดให้เข้าถึงจากอินเทอร์เน็ตจริง
ควรเพิ่ม authentication (เช่น API key/token ของแอปเอง) ก่อน เพราะตอนนี้ CORS เปิดกว้างไว้สำหรับ
ใช้งานในเครื่อง/LAN เท่านั้น
