# ติดตั้งแบบจริงจัง: GitHub Pages + Supabase + Cloudflare (ทำจากเว็บล้วนได้ ไม่ต้องลงโปรแกรม)

## A) GitHub
1. สร้าง repository ใหม่ (Private หรือ Public ก็ได้; Pages บน Private ต้องแผนเสียเงิน) ชื่อ `deklearn`
2. แตกไฟล์ zip แล้วอัปโหลด **เนื้อหาในโฟลเดอร์ `deklearn-app` ทั้งหมด** (รวมโฟลเดอร์ซ่อน `.github`) ผ่านหน้าเว็บ "Add file → Upload files" (ถ้าโฟลเดอร์ซ่อนไม่ขึ้นบนมือถือ ให้ใช้คอม/GitHub Desktop)
3. Settings → Pages → Source เลือก **GitHub Actions**
4. Settings → Code security → เปิด **Secret scanning** และ **Push protection**
5. Settings → Branches → ป้องกันสาขา `main` (ต้องผ่าน CI ก่อนรวม)
6. Settings → Secrets and variables → Actions → New secret: `SUPABASE_ACCESS_TOKEN` (สร้างที่ supabase.com/dashboard/account/tokens) และ `SUPABASE_PROJECT_REF` (รหัสสั้นใน URL โปรเจกต์) — **ห้ามใส่ Gemini/Stripe key ที่นี่**

## B) Supabase (ตามเดิม แต่ไม่ต้องใช้ CLI)
- SQL Editor: รัน `0001_init.sql` แล้ว `0002_features.sql`
- Edge Functions → Secrets: ใส่ `GEMINI_API_KEY`, `SITE_URL` (ที่อยู่เว็บจริง) และภายหลัง `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`
- แก้ `web/js/config.js` ใส่ URL + anon key แล้ว commit → GitHub Actions deploy เว็บให้อัตโนมัติ
- แท็บ Actions → "Deploy Supabase functions" → Run workflow เพื่อ deploy ฟังก์ชัน (ครั้งแรกและทุกครั้งที่แก้โค้ดฟังก์ชัน)
- Authentication → URL Configuration: ใส่ที่อยู่เว็บจริง

## C) Firewall / กันบอท ด้วย Cloudflare (ฟรี)
ต้องมีโดเมนของตัวเอง (ประมาณ 300–500 บาท/ปี)
1. ซื้อโดเมน แล้วเพิ่มใน Cloudflare (Add a site) ตามขั้นตอนเปลี่ยน nameserver
2. DNS: CNAME `www` → `<ชื่อผู้ใช้>.github.io` เปิดส้ม (Proxied) และใส่โดเมนใน GitHub Pages → Custom domain + ติ๊ก Enforce HTTPS
3. SSL/TLS: โหมด **Full (strict)**; เปิด Always Use HTTPS
4. Security → WAF: เปิด Managed rules; Bots: เปิด Bot Fight Mode
5. Security → WAF → Rate limiting rule: จำกัด `/` ต่อ IP เช่น 100 ครั้ง/นาที แล้ว Challenge
6. Rules → Transform Rules → Modify Response Header เพิ่ม: `Strict-Transport-Security: max-age=31536000`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Permissions-Policy: camera=(), geolocation=(), microphone=(self)`
7. อัปเดต `SITE_URL` ใน Supabase Secrets เป็นโดเมนจริง
ส่วนหลังบ้าน (Supabase) มีจำกัดอัตราและโควตาในตัวอยู่แล้ว และ Supabase ป้องกัน DDoS ระดับแพลตฟอร์มให้

## D) ตั้งแอดมินและทดสอบ
ทำตาม SETUP.md ขั้น 7 แล้วลองสร้างสรุปจริง 1 ชิ้น ดูผลที่หน้าแอดมิน

## E) เปิดรับเงิน (ทำทีหลังได้) — SETUP.md ขั้น 5
รายละเอียดเพิ่ม: docs/SECURITY.md
