# DekLearn — คู่มือติดตั้ง (สำหรับเจ้าของเว็บ)

ทำตามลำดับ ใช้เวลาราว 30–45 นาที **ห้ามส่งรหัสลับ (Gemini key, service_role, Stripe secret) ให้ใคร/ใส่ในแชต/ใส่ในไฟล์หน้าเว็บ** — ใส่ได้เฉพาะในช่อง Secrets ของ Supabase ตามขั้นที่ 4

> หลังแก้ไฟล์ใน `web/js/` ต้องรัน `node web/build.mjs` เพื่อสร้าง `web/app.bundle.js` ใหม่ (GitHub Actions ทำให้เองตอน deploy)

## 0) ลองดูก่อน (ไม่ต้องตั้งค่าอะไร)
เปิดโฟลเดอร์ `web/` ผ่านเว็บเซิร์ฟเวอร์ เช่น `cd web && python3 -m http.server 8000` แล้วเข้า http://localhost:8000 → จะเป็น **โหมดสาธิต** (ข้อมูลอยู่ในเบราว์เซอร์, เนื้อหาเป็นตัวอย่างสำเร็จรูป, ยังไม่ใช่ระบบจริง) สมัครด้วยอีเมล `admin@demo.test` เพื่อดูหน้าแอดมินในโหมดสาธิต

## 1) สร้างโปรเจกต์ Supabase
supabase.com → New project → จดค่า **Project URL** และ **anon public key** (Settings → API)

## 2) สร้างฐานข้อมูล
SQL Editor → รันไฟล์ตามลำดับ: `supabase/migrations/0001_init.sql` แล้ว `0002_features.sql` (รันซ้ำได้ปลอดภัย)

## 3) ตั้งค่าอีเมล/ล็อกอิน
Authentication → URL Configuration: ใส่ Site URL เป็นที่อยู่เว็บจริงของคุณ (ขั้นที่ 6) และเพิ่มใน Redirect URLs
Authentication → Providers → Email: เปิดใช้; แนะนำเปิด "Confirm email" (หน้าเว็บรองรับ) ถ้าส่งอีเมลจำนวนมากให้ตั้ง SMTP ของคุณเอง

## 4) ใส่รหัสลับฝั่งเซิร์ฟเวอร์ และ deploy ฟังก์ชัน
ติดตั้ง Supabase CLI แล้วในโฟลเดอร์ `supabase/`:
```
supabase login
supabase link --project-ref <PROJECT_REF>
supabase secrets set GEMINI_API_KEY=<คีย์ Gemini ของคุณ> SITE_URL=https://<โดเมนเว็บ>
supabase functions deploy ai
supabase functions deploy stripe-checkout
supabase functions deploy stripe-webhook --no-verify-jwt
```
(ขั้นที่ 5 จะเพิ่ม STRIPE_SECRET_KEY และ STRIPE_WEBHOOK_SECRET) — ถ้ายังไม่ใส่ Gemini key ระบบสร้างเนื้อหาจะตอบว่า "ตั้งค่าไม่เสร็จ"

## 5) ระบบชำระเงิน (Stripe)
1. สมัคร Stripe → **ตรวจเองว่าบัญชีไทยรองรับการสมัครสมาชิกรายเดือน/รายปีและ PromptPay/บัตรตามที่ต้องการหรือไม่** (เงื่อนไขเปลี่ยนได้ ผมยังไม่ได้ทดสอบกับ Stripe จริง)
2. Products: สร้าง 4 แพ็ก (Lite, Plus, Advanced, Premium) แต่ละแพ็กมี Price รายเดือนและรายปี (ราคา 49/490, 99/990, 159/1590, 259/2590 บาท หรือตามที่ต้องการ)
3. Developers → Webhooks → Add endpoint: `https://<PROJECT_REF>.supabase.co/functions/v1/stripe-webhook` เลือกอีเวนต์: `checkout.session.completed`, `customer.subscription.created`, `customer.subscription.updated`, `customer.subscription.deleted`, `invoice.paid`, `invoice.payment_failed`, `charge.refunded` → คัดลอก Signing secret
4. `supabase secrets set STRIPE_SECRET_KEY=sk_... STRIPE_WEBHOOK_SECRET=whsec_...`
5. เปิด Customer portal ใน Stripe (Settings → Billing → Customer portal)
6. ในเว็บ: หน้าแอดมิน → ระบบ → ใส่ Price ID (`price_...`) ของแต่ละแพ็ก/รอบ

## 6) เอาเว็บขึ้นออนไลน์
แก้ `web/js/config.js` ใส่ `SUPABASE_URL` และ `SUPABASE_ANON_KEY` (anon key เปิดเผยได้ตามหลักการ) แล้วอัปโหลดโฟลเดอร์ `web/` ทั้งโฟลเดอร์ไปที่ Vercel / Netlify / Cloudflare Pages (static site ไม่ต้อง build) ต้องเป็น https เพื่อให้ติดตั้งเป็นแอปและอัดเสียงได้

## 7) ตั้งแอดมิน (มีได้คนเดียว)
สมัครสมาชิกด้วยอีเมลของคุณในเว็บก่อน แล้วรันใน SQL Editor:
```sql
update public.profiles set role='admin' where id=(select id from auth.users where email='อีเมลของคุณ');
```
(ระบบบังคับให้มีแอดมินได้คนเดียว) แล้วเมนู "หลังบ้าน (แอดมิน)" จะโผล่

## 8) ปรับตัวเลขก่อนเปิดจริง
- โควตาต่อแพ็กใน `plan_quotas` เป็น **ตัวเลขสมมติ** ให้ปรับตามต้นทุนจริง (เช่น `update plan_quotas set monthly_limit=... where plan_id='plus' and kind='quiz';`)
- โปรโมชัน 100 คนแรก/Advanced 10 วัน: ปรับได้ที่แอดมิน → ระบบ
- สวิตช์ปิดระบบสร้างเนื้อหาฉุกเฉิน และเพดานคำขอต่อวัน: แอดมิน → ระบบ
- ชื่อโมเดลตั้งที่แอดมิน → ระบบ (ค่าเริ่มต้น `gemini-3.5-flash-lite` ตรวจว่ามีอยู่จริงในบัญชี Gemini ของคุณ)

## ข้อจำกัด/สิ่งที่ต้องรู้
- เงื่อนไขการใช้งานและความเป็นส่วนตัวในแอปเป็น **ร่างตั้งต้น** ต้องให้ผู้เชี่ยวชาญกฎหมาย/PDPA ตรวจก่อนรับเงินจริง
- ไฟล์/เสียงจำกัดรวมราว 5 MB ต่อครั้ง (กันเกินขีดจำกัดของระบบ)
- ภาพประกอบเป็นภาพวาดเวกเตอร์ที่ระบบสร้างขึ้น ไม่ใช่รูปถ่าย; ข้อสอบที่อ้างภาพแต่วาดไม่ได้จะถูกตัดทิ้งอัตโนมัติ
- เนื้อหาอาจผิดพลาด มีข้อความเตือนในหน้าผลลัพธ์แล้ว

## รันชุดทดสอบ
- ฐานข้อมูล: `supabase/tests/*.sql` (รันบน Postgres หลังใส่ migrations)
- ฟังก์ชัน: `node supabase/tests/ai_core.test.mjs && node supabase/tests/stripe_core.test.mjs`
- หน้าเว็บ (โหมดสาธิต): `cd web && python3 -m http.server 8099` แล้ว `python3 tests/e2e.py` (ต้องมี Playwright)
