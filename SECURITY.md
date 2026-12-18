# ชั้นป้องกันของ DekLearn

| ชั้น | ทำอะไร | ทำที่ไหน |
|---|---|---|
| Firewall/WAF + กันบอท + จำกัดอัตรา | บล็อกการโจมตีทั่วไป, DDoS เบื้องต้น | **Cloudflare (ฟรี)** วางหน้าโดเมนของคุณ (ดู SETUP-GITHUB.md ขั้น C) |
| HTTPS บังคับ + security headers | กันดักข้อมูล/ฝังเว็บใน iframe | Cloudflare (Transform Rules) + CSP ใน index.html |
| Content-Security-Policy | จำกัดว่าเว็บโหลดสคริปต์/เชื่อมต่อที่ไหนได้ | `web/index.html` |
| สิทธิ์ข้อมูล (RLS) | ผู้ใช้เห็น/แก้ได้เฉพาะข้อมูลตัวเอง; ทดสอบแล้ว | ฐานข้อมูล |
| โควตา/จำกัดอัตรา/ปิดฉุกเฉิน | กันค่าใช้จ่ายบาน | ฐานข้อมูล + ฟังก์ชัน |
| รหัสลับอยู่ฝั่งเซิร์ฟเวอร์เท่านั้น | Gemini/Stripe ไม่เคยถึงเบราว์เซอร์ | Supabase Secrets |
| ตรวจลายเซ็น webhook | กันปลอมการชำระเงิน | stripe-webhook |
| ตรวจไฟล์/ภาพ SVG ทั้งสองฝั่ง | กัน XSS | ฟังก์ชัน + render.js |
| สแกนหารหัสลับหลุด + Secret scanning | กัน commit คีย์ขึ้น GitHub | CI + GitHub settings |

ข้อจำกัด: GitHub Pages ตั้ง HTTP header เองไม่ได้ จึงใช้ CSP แบบ meta (ไม่รองรับ frame-ancestors) และให้ Cloudflare เพิ่ม header ที่เหลือ ไม่มีระบบใดกันได้ 100% ควรอัปเดตและเฝ้าดู audit log สม่ำเสมอ
