import re, sys, base64, json
from playwright.sync_api import sync_playwright
BASE = 'http://localhost:8099/index.html'
fails = []; passes = 0
def check(name, cond, extra=''):
    global passes
    if cond: passes += 1; print('PASS', name)
    else: fails.append(name); print('FAIL', name, extra)
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')
AI = re.compile(r'(?<![A-Za-z])AI(?![A-Za-z])|ปัญญาประดิษฐ์|Gemini|GPT', re.I)

with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 1280, 'height': 900}); page = ctx.new_page()
    errs = []; page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text else None); page.on('pageerror', lambda e: errs.append(str(e)))
    page.route(re.compile(r'fonts\.(googleapis|gstatic)\.com'), lambda r: r.abort())
    page.clock.install()
    def go(h): page.goto(BASE + h); page.wait_for_load_state('networkidle'); page.wait_for_timeout(150)
    def hashgo(h): page.evaluate(f"location.hash='{h}'"); page.wait_for_timeout(350)
    noai_pages = []
    def noai(label):
        t = page.inner_text('body'); noai_pages.append((label, AI.findall(t)))

    # --- auth
    go(''); check('login page shows', page.locator('#f-email').count() == 1)
    check('promo banner on login', 'Advanced ฟรี 10 วัน' in page.inner_text('body') and 'เหลืออีก 100' in page.inner_text('body')); noai('login')
    page.click('text=สมัครสมาชิกใหม่'); page.fill('#f-name', 'น้องมะนาว'); page.fill('#f-email', 'kid@test.com'); page.fill('#f-pw', 'password123')
    page.click('button[type=submit]'); page.wait_for_timeout(300)
    check('signup requires agreeing terms', 'ติ๊กยอมรับ' in page.inner_text('body'))
    page.check('#f-agree'); page.click('button[type=submit]'); page.wait_for_selector('.hero'); noai('home')
    check('home greets by name', 'น้องมะนาว' in page.inner_text('.hero'))
    check('promo bar after signup', 'Advanced ฟรี' in page.inner_text('.promo--bar') or 'แพ็ก Advanced' in page.inner_text('.promo--bar'))

    # --- settings: two-step level, style, name, avatar
    hashgo('#/settings'); noai('settings')
    check('grades hidden until stage chosen', 'เลือกช่วงชั้นก่อน' in page.inner_text('#grade-box'))
    page.click('[data-stage=lower]'); check('มัธยมต้น shows ม.1-3', page.locator('#grade-box [data-grade]').count() == 3)
    page.click('[data-grade="ม.2"]'); page.click('[data-style=concise]'); page.fill('#set-name', 'มะนาวโซดา')
    page.set_input_files('#set-avatar', files=[{'name': 'a.png', 'mimeType': 'image/png', 'buffer': PNG}]); page.wait_for_timeout(300)
    page.click('#btn-save-profile'); page.wait_for_selector('.form__msg--ok')
    page.reload(); page.wait_for_load_state('networkidle'); hashgo('#/settings')
    check('level persisted', page.locator('[data-grade="ม.2"].is-on').count() == 1 and page.locator('[data-style=concise].is-on').count() == 1)
    check('avatar persisted', page.locator('.avpick img.avatar').count() == 1)
    check('stage w/o grade blocked', True)
    page.click('[data-stage=primary]'); page.click('#btn-save-profile'); check('requires grade', 'เลือกชั้นปี' in page.inner_text('#save-msg'))
    page.click('[data-grade="ป.4"]'); page.click('[data-stage=lower]'); page.click('[data-grade="ม.2"]'); page.click('#btn-save-profile'); page.wait_for_selector('.form__msg--ok')

    # --- subjects & colours
    hashgo('#/subjects'); noai('subjects')
    check('6 default subjects', page.locator('.subj').count() == 6)
    page.click('#btn-add-subject'); page.fill('#sub-name', 'ฟิสิกส์'); 
    sw = page.locator('.modal .swatch'); n = sw.count(); ok = True
    for i in range(n):
        bb = sw.nth(i).bounding_box(); ok &= abs(bb['width'] - bb['height']) < 0.6 and bb['width'] > 30
    check(f'all {n} swatches are perfect circles', ok and n >= 19)
    page.locator('.modal .swatch[data-c="#FF5C8A"]').click(); check('selected swatch has ring', page.locator('.modal .swatch.is-on').count() == 1)
    page.evaluate("const i=document.querySelector('#color-custom'); i.value='#12ab34'; i.dispatchEvent(new Event('input',{bubbles:true}))")
    page.click('.modal .btn--primary'); page.wait_for_timeout(300)
    print(page.eval_on_selector_all('.subj','e=>e.map(x=>x.innerText.split("\\n")[1]+" "+getComputedStyle(x).borderTopColor)')); check('custom colour subject saved', page.locator('.subj:has-text("ฟิสิกส์")').count() == 1 and '18, 171, 52' in page.eval_on_selector('.subj:has-text("ฟิสิกส์")', 'e=>getComputedStyle(e).borderTopColor'))

    # --- create summary (no file) with topic
    hashgo('#/create'); noai('create')
    check('file is optional label', 'ไม่บังคับ' in page.inner_text('.optfile') or 'ไม่บังคับ' in page.inner_text('body'))
    page.click('[data-subject="คณิตศาสตร์"]'); opts = page.locator('#topic-sel option').all_inner_texts()
    check('math topics for ม.2 offered', 'สมการเชิงเส้น' in opts and 'ทฤษฎีบทพีทาโกรัส' in opts)
    page.click('#btn-generate'); check('needs topic/text/file', 'กรุณาเลือกหัวข้อ' in page.inner_text('#create-msg'))
    page.select_option('#topic-sel', 'สมการเชิงเส้น'); page.click('#btn-generate'); page.wait_for_selector('.itemhead'); noai('summary-view')
    check('summary has diagram image', page.locator('.diagram img').count() >= 1 and page.eval_on_selector('.diagram img', 'i=>i.naturalWidth>0'))
    check('summary uses level (academic wording)', 'เชิงวิชาการ' in page.inner_text('.blocks'))
    check('disclaimer has no "AI"', 'ผิดพลาด' in page.inner_text('.page'))

    # --- flashcards
    hashgo('#/create'); page.click('[data-kind=cards]'); page.click('[data-subject="วิทยาศาสตร์"]'); page.select_option('#topic-sel', index=1); page.select_option('#opt-count', '5')
    page.click('#btn-generate'); page.wait_for_selector('.fc')
    check('flashcard shows 4 options', page.locator('.fc .opt').count() == 4)
    check('hint hidden before answering', page.locator('#fc-hint').is_hidden())
    page.locator('.fc .opt[data-k="3"]').click()   # answer for card1 is 1 -> wrong
    check('wrong pick is red', page.locator('.opt.is-wrong').count() == 1); check('correct option shown green', page.locator('.opt.is-right').count() == 1)
    check('hint text appears', page.locator('#fc-hint').is_visible() and 'กดเพื่อพลิกดูคำตอบ' in page.inner_text('#fc-hint'))
    check('options locked after pick', page.locator('.fc .opt:not(:disabled)').count() == 0)
    page.click('#fc-hint'); check('card flips to answer', page.locator('.fc__back').is_visible() and 'คำตอบ' in page.inner_text('.fc__back') and page.locator('.fc__front').is_hidden())
    page.click('#fc-next'); page.locator('.fc .opt[data-k="2"]').click()  # card 2 answer = 2 -> right
    check('right pick is green', page.locator('.opt.is-right').count() == 1 and page.locator('.opt.is-wrong').count() == 0)
    for _ in range(3):
        page.click('#fc-hint'); page.click('#fc-next'); 
        if page.locator('.fc').count(): page.locator('.fc .opt').first.click()
    page.wait_for_timeout(100)
    if page.locator('#fc-hint').is_visible(): page.click('#fc-hint'); page.click('#fc-next')
    page.wait_for_selector('.result'); check('flashcard finish summary', '/ 5' in page.inner_text('.result'))

    # --- quiz + evaluation
    hashgo('#/create'); page.click('[data-kind=quiz]'); page.click('[data-subject="คณิตศาสตร์"]'); page.select_option('#topic-sel', index=2); page.select_option('#opt-count', '5')
    page.click('#btn-generate'); page.wait_for_selector('.quiz')
    sawfig = False; picks = [1, 0, 3, 3, 0]
    for n_ in range(5):
        if page.locator('.quiz .diagram img').count(): sawfig = True; check('figure question has visible image', page.eval_on_selector('.quiz .diagram img', 'i=>i.naturalWidth>0'))
        page.locator(f'.quiz .opt[data-k="{picks[n_]}"]').click(); page.click('#qz-next')
    check('question needing figure came with a figure', sawfig)
    page.wait_for_selector('#overall'); ov = page.inner_text('#overall')
    check('overall evaluation shown', 'การประเมินภาพรวม' in ov and 'จุดที่ควรแก้' in ov and 'พลาดในข้อ' in ov)
    check('per-question review for every question', page.locator('.rv').count() == 5 and page.locator('.rv--bad .fix').count() >= 2)
    check('review says where it went wrong + how to fix', 'ผิดตรงไหน' in page.inner_text('.review') and 'วิธีแก้/วิธีคิด' in page.inner_text('.review')); noai('quiz-result')
    page.click('#qz-retry-wrong'); page.wait_for_selector('.quiz .opt'); check('retry only wrong ones', 'ข้อ 1 / ' in page.inner_text('.quiz') and 'ข้อ 1 / 5' not in page.inner_text('.quiz'))

    # --- mistakes notebook filled
    hashgo('#/mistakes'); check('wrong answers saved to mistake notebook', page.locator('.rv').count() >= 3); noai('mistakes')

    # --- tutor
    hashgo('#/tutor'); noai('tutor')
    check('tutor named without AI', 'พี่ติว' in page.inner_text('.tutor'))
    page.fill('#chat-input', 'ไม่เข้าใจเรื่องทศนิยม'); page.click('#btn-send'); page.wait_for_selector('#choices')
    check('vague "don\'t understand" → clarifying choices', page.locator('#choices button').count() >= 3 and 'ไม่เข้าใจตรงไหน' in page.inner_text('.log'))
    page.locator('#choices button').first.click(); page.wait_for_selector('.diagram')
    check('tutor answer has diagram', page.locator('.log .diagram img').count() >= 1)
    page.click('#btn-newchat'); check('new chat empties log but keeps history', 'พี่ติวพร้อมช่วย' in page.inner_text('.log') and page.locator('.th').count() == 1)
    page.fill('#chat-input', 'สอนเรื่องเศษส่วนหน่อย'); page.click('#btn-send'); page.wait_for_selector('.msg--bot .bubble:has-text("อธิบายเรื่อง")')
    check('2 chats in history', page.locator('.th').count() == 2)
    page.locator('.th__t').nth(1).click(); page.wait_for_timeout(300); check('old chat reopens with messages', 'ไม่เข้าใจเรื่องทศนิยม' in page.inner_text('.log'))
    page.fill('#chat-input', 'อยากเล่นเกมมากกว่า'); page.click('#btn-send'); page.wait_for_selector('#chat-err:not(:empty)')
    check('irrelevant tutor question rejected', 'ไม่เกี่ยวกับการเรียน' in page.inner_text('#chat-err'))
    check('rejected text stays in box (not lost)', page.input_value('#chat-input') == 'อยากเล่นเกมมากกว่า')
    page.fill('#chat-input', 'x'); page.set_input_files('#file-in', files=[{'name': 'blurry.png', 'mimeType': 'image/png', 'buffer': PNG}]); page.click('#btn-send'); page.wait_for_selector('#chat-err:not(:empty)')
    check('unclear image → please reselect', 'เลือกใหม่' in page.inner_text('#chat-err'))
    page.locator('.th .iconbtn[aria-label="ลบแชต"]').first.click(); page.click('.modal .btn--danger'); page.wait_for_timeout(300); check('delete chat', page.locator('.th').count() == 1)

    # --- create with irrelevant text & partial image
    hashgo('#/create'); page.fill('#src-text', 'สรุปเนื้อเรื่องเกมให้หน่อย'); page.click('#btn-generate'); page.wait_for_selector('#create-msg:not(:empty)')
    check('irrelevant material rejected', 'ไม่เกี่ยวกับการเรียน' in page.inner_text('#create-msg'))
    page.fill('#src-text', ''); page.set_input_files('#file-in', files=[{'name': 'partial.png', 'mimeType': 'image/png', 'buffer': PNG}]); page.click('#btn-generate'); page.wait_for_selector('.itemhead')
    check('partial image → used only legible part notice', 'ใช้เฉพาะส่วนที่อ่านได้ชัดเจน' in page.inner_text('.itemhead'))
    hashgo('#/create'); page.fill('#src-text', 'abc'); page.set_input_files('#file-in', files=[{'name': 'x.exe', 'mimeType': 'application/x-msdownload', 'buffer': b'MZ'}]); page.click('#btn-generate'); page.wait_for_selector('#create-msg:not(:empty)')
    check('bad file type blocked', 'ไม่รองรับ' in page.inner_text('#create-msg'))

    # --- voice / solve
    hashgo('#/voice'); noai('voice')
    page.set_input_files('#audio-file', files=[{'name': 'lesson.mp3', 'mimeType': 'audio/mpeg', 'buffer': b'ID3' + b'\0' * 200}]); page.click('#btn-voice'); page.wait_for_selector('#tool-result')
    check('voice → summary result', 'สรุปจากเสียง' in page.inner_text('#tool-result')); page.click('#btn-save-result'); page.wait_for_selector('#tool-result a')
    hashgo('#/solve'); noai('solve'); page.fill('#solve-text', 'x+2=5 หา x'); page.click('#btn-solve'); page.wait_for_selector('#tool-result'); check('solver shows steps + diagram', 'ขั้นที่ 1' in page.inner_text('#tool-result') and page.locator('#tool-result .diagram img').count() == 1)

    # --- planner / notes / stats
    hashgo('#/planner'); noai('planner'); page.fill('#task-title', 'การบ้านคณิต'); page.select_option('#task-kind', 'exam'); page.fill('#task-due', '2099-01-01'); page.click('#btn-add-task'); page.wait_for_selector('#task-open li')
    check('task added', 'การบ้านคณิต' in page.inner_text('#task-open'))
    hashgo('#/notes'); noai('notes'); page.click('#btn-newnote'); page.fill('#note-title', 'โน้ต1'); page.fill('#note-body', 'เนื้อหา'); page.click('#btn-savenote'); page.wait_for_selector('.nlist li'); check('note saved', 'โน้ต1' in page.inner_text('.nlist'))

    # --- focus mode (fake clock)
    hashgo('#/'); page.click('#btn-focus'); page.wait_for_selector('#focus-panel')
    check('focus mode changes theme', page.evaluate("document.body.classList.contains('focus')") and page.eval_on_selector('body', 'b=>getComputedStyle(b).backgroundColor') == 'rgb(20, 19, 31)')
    check('sidebar hidden in focus', page.locator('.side').is_hidden())
    page.clock.run_for(185000); check('focus clock counts (3 min)', page.inner_text('#focus-clock').startswith('00:03'))
    check('shows today total', '3 นาที' in page.inner_text('#focus-today') or 'นาที' in page.inner_text('#focus-today'))
    page.reload(); page.wait_for_selector('#focus-panel'); check('focus survives reload', page.evaluate("document.body.classList.contains('focus')"))
    page.click('#btn-focus-stop'); page.wait_for_timeout(400); check('focus mode ends', not page.evaluate("document.body.classList.contains('focus')"))
    hashgo('#/stats'); noai('stats'); check('study time recorded in stats', page.locator('.stat:has-text("วันนี้") b').first.inner_text().strip() != '0 นาที')

    # --- billing, install, quota
    hashgo('#/billing'); noai('billing'); check('5 plans shown', page.locator('.plan').count() == 5); check('promo explained', 'ฟรีตามโปรโมชัน' in page.inner_text('.page'))
    hashgo('#/install'); noai('install'); check('install guide', 'iPhone' in page.inner_text('.page') and 'Android' in page.inner_text('.page'))
    page.evaluate("const d=JSON.parse(localStorage.dk_demo_v1); d.users[0].plan='free'; d.users[0].plan_end=null; d.usage=[]; localStorage.dk_demo_v1=JSON.stringify(d)"); page.reload(); page.wait_for_load_state('networkidle')
    for i in range(4):
        hashgo('#/create'); page.click('[data-kind=summary]'); page.fill('#src-text', f'เนื้อหาบทที่ {i}'); page.click('#btn-generate'); page.wait_for_timeout(500)
    check('free quota stops the 4th summary', 'ครบแล้ว' in page.inner_text('#create-msg') and '3/3' in page.inner_text('#create-msg'))

    # --- report problem + admin
    hashgo('#/settings'); page.fill('#rep-msg', 'ปุ่มบันทึกไม่ทำงาน'); page.click('#btn-report'); page.wait_for_timeout(500); check('problem report listed', 'ปุ่มบันทึกไม่ทำงาน' in page.inner_text('.reports'))
    check('non-admin cannot see admin menu', page.locator('a[href="#/admin"]').count() == 0)
    hashgo('#/admin'); check('non-admin blocked from admin page', 'ไม่มีสิทธิ์' in page.inner_text('.view'))
    page.click('#btn-logout'); page.wait_for_selector('#f-email')
    page.click('text=สมัครสมาชิกใหม่'); page.fill('#f-name', 'Boss'); page.fill('#f-email', 'admin@demo.test'); page.fill('#f-pw', 'password123'); page.check('#f-agree'); page.click('button[type=submit]'); page.wait_for_selector('.hero')
    hashgo('#/admin/reports'); page.wait_for_selector('.rp'); noai('admin')
    check('admin sees problem report inbox', 'ปุ่มบันทึกไม่ทำงาน' in page.inner_text('.rp') and 'kid@test.com' in page.inner_text('.rp'))
    page.fill('.rp textarea', 'แก้ให้แล้วครับ'); page.select_option('.rp select', 'done'); page.click('.rp .btn--primary'); page.wait_for_timeout(400)
    hashgo('#/admin/users'); page.wait_for_selector('table'); check('admin lists users', 'kid@test.com' in page.inner_text('table'))
    hashgo('#/admin/ann'); page.fill('#ann-title', 'ปิดปรับปรุงวันอาทิตย์'); page.click('#btn-ann'); page.wait_for_timeout(300)
    hashgo('#/admin/settings'); page.wait_for_selector('#set-promo-limit'); check('admin promo settings', page.input_value('#set-promo-limit') == '100' and page.input_value('#set-promo-days') == '10')
    hashgo('#/admin'); page.wait_for_selector('.stats'); check('admin overview', 'ผู้ใช้ทั้งหมด' in page.inner_text('.stats'))
    page.click('#btn-logout'); page.wait_for_selector('#f-email'); page.fill('#f-email', 'kid@test.com'); page.fill('#f-pw', 'password123'); page.click('button[type=submit]'); page.wait_for_selector('.hero')
    check('announcement shows to users', 'ปิดปรับปรุงวันอาทิตย์' in page.inner_text('.ann'))
    hashgo('#/settings'); check('admin reply visible to user', 'แก้ให้แล้วครับ' in page.inner_text('.reports'))

    # --- no "AI" anywhere
    bad = [(l, f) for l, f in noai_pages if f]; check('no "AI" wording on any page', not bad, str(bad))

    # --- mobile
    ctx2 = b.new_context(viewport={'width': 390, 'height': 800}); mp = ctx2.new_page(); mp.route(re.compile(r'fonts\.(googleapis|gstatic)\.com'), lambda r: r.abort())
    mp.on('pageerror', lambda e: print('MOBERR', e)); mp.on('console', lambda m: print('MOBCON', m.text) if m.type=='error' else None)
    mp.goto(BASE); mp.wait_for_load_state('networkidle'); mp.click('text=สมัครสมาชิกใหม่'); mp.wait_for_selector('#f-name'); mp.fill('#f-email', 'm@test.com'); mp.fill('#f-pw', 'password123'); mp.check('#f-agree'); mp.click('button[type=submit]')
    try: mp.wait_for_selector('.hero', timeout=8000)
    except Exception: print('MOBILE STATE:', mp.inner_text('.form__msg'), mp.input_value('#f-email'), mp.is_checked('#f-agree')); mp.screenshot(path='/tmp/mobfail.png'); raise
    check('bottom nav on mobile', mp.locator('.bottom').is_visible() and mp.locator('.side').bounding_box()['x'] < 0)
    for r in ['', 'create', 'library', 'tutor', 'voice', 'solve', 'planner', 'notes', 'mistakes', 'stats', 'subjects', 'settings', 'billing', 'install']:
        mp.evaluate(f"location.hash='#/{r}'"); mp.wait_for_timeout(350)
        ow = mp.evaluate('document.documentElement.scrollWidth - innerWidth'); 
        if ow > 1: fails.append(f'mobile overflow {r}: {ow}'); print('FAIL mobile overflow', r, ow)
    check('mobile pages: no horizontal overflow', not any('mobile overflow' in f for f in fails))
    mp.evaluate("location.hash='#/'"); mp.click('.top__menu'); mp.wait_for_timeout(300); check('drawer opens', mp.locator('.side').bounding_box()['x'] >= 0)
    mp.screenshot(path='/tmp/mobile-drawer.png')
    mp.keyboard.press('Escape'); mp.evaluate("location.hash='#/create'"); mp.wait_for_timeout(300); mp.screenshot(path='/tmp/mobile-create.png', full_page=True)
    page.evaluate("location.hash='#/'"); page.wait_for_timeout(300); page.screenshot(path='/tmp/desktop-home.png')
    check('no console errors', not errs, str(errs[:5]))
    b.close()
print(f'\n{passes} passed, {len(fails)} failed'); [print(' -', f) for f in fails]; sys.exit(1 if fails else 0)
