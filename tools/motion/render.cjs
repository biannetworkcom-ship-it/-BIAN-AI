// Render BIAN motion Reel frames with headless Chromium (Playwright). Ported from Base44.
// usage: node render.cjs POST_JSON WORK_DIR frames [FPS]      -> WORK_DIR/frames/000001.jpg ...
//        node render.cjs POST_JSON WORK_DIR cover OUT.jpg       -> hook still (cover)
//        node render.cjs POST_JSON WORK_DIR stills t1,t2,...   -> WORK_DIR/still_<t>.jpg
// Always writes WORK_DIR/timeline.json ({T, cues}).
let pw; try { pw = require('playwright'); } catch (e) { pw = require('playwright-core'); }
const { chromium } = pw;
const fs = require('fs'), path = require('path');
const [post, work, mode, arg4] = process.argv.slice(2);
const HERE = __dirname;
(async () => {
  fs.mkdirSync(work, { recursive: true });
  const tpl = fs.readFileSync(path.join(HERE, 'template.html'), 'utf8')
    .split('{{FONT_DIR}}').join('file://' + path.resolve(HERE, '..', 'fonts'))
    .split('{{LOGO}}').join('file://' + path.resolve(HERE, '..', 'logo.png'))
    .split('{{POST}}').join(fs.readFileSync(post, 'utf8'));
  const page_html = path.join(work, 'page.html');
  fs.writeFileSync(page_html, tpl);
  const opts = { args: ['--no-sandbox', '--disable-gpu'] };
  if (process.env.CHROMIUM_PATH) opts.executablePath = process.env.CHROMIUM_PATH;
  const browser = await chromium.launch(opts);
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  await page.goto('file://' + page_html);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(400);
  await page.evaluate(() => window.layoutFix());
  const TL = await page.evaluate(() => window.TL);
  fs.writeFileSync(path.join(work, 'timeline.json'), JSON.stringify(TL));
  if (mode === 'cover') {           // node render.cjs POST WORK cover OUT.jpg  -> hook frame used as cover / slide 1
    await page.evaluate(t => window.frame(t), await page.evaluate(() => window.COVER_T || 2.5));
    await page.screenshot({ path: arg4, type: 'jpeg', quality: 90 });
    console.log('COVER_DONE ' + arg4);
  } else if (mode === 'stills') {
    for (const t of arg4.split(',').map(Number)) {
      await page.evaluate(t => window.frame(t), t);
      await page.screenshot({ path: path.join(work, `still_${t}.jpg`), type: 'jpeg', quality: 80 });
    }
  } else {
    const fps = +(arg4 || 30);
    const dir = path.join(work, 'frames'); fs.mkdirSync(dir, { recursive: true });
    const N = Math.ceil(TL.T * fps);
    for (let i = 0; i < N; i++) {
      const f = path.join(dir, String(i + 1).padStart(6, '0') + '.jpg');
      if (fs.existsSync(f)) continue;
      await page.evaluate(t => window.frame(t), i / fps);
      await page.screenshot({ path: f + '.tmp', type: 'jpeg', quality: 90 });
      fs.renameSync(f + '.tmp', f);
    }
    console.log(`FRAMES_DONE ${N}`);
  }
  await browser.close();
})();
