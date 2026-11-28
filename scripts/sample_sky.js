// Freeze the website's sky for the profile's top panel: writes scripts/sky.json.
//
//   node scripts/sample_sky.js <website-url>      (needs Playwright with Chromium)
//
// Opens the website's home at 1440 x 900, empties the hero's words and the bar's links so the stars fill the room
// they leave (the name stays, with the room the site gives it), rests the pointer at the crop's centre so the site's
// gravity lens forms there (stars.js: the point-mass lens map pushes nearby stars out to an Einstein ring), waits for
// the springs to settle, and keeps stars.js's own sample() of every star and thread in a 600 x 260 crop at the sky
// box's top-left corner. Coordinates are in the crop's pixels.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const W = 600, H = 260, LX = 300, LY = 130;
const r2 = v => Math.round(v * 100) / 100;
const SITE = process.argv[2];
if (!SITE) { console.error('usage: node scripts/sample_sky.js <website-url>'); process.exit(2); }
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1440, height: 900 }, colorScheme: 'light', deviceScaleFactor: 2 });
  await p.goto(SITE, { waitUntil: 'networkidle' });
  await p.waitForTimeout(1500);
  const box = await p.evaluate(() => {
    const hero = document.querySelector('.hero');
    hero.innerHTML = `<div style="height:${hero.getBoundingClientRect().height}px"></div>`;
    document.querySelectorAll('.bar > :not(.site)').forEach(e => { e.style.visibility = 'hidden'; e.innerHTML = ''; });
    __stars.remeasure();
    return __softSky.box;
  });
  await p.waitForTimeout(4000);
  const ox = box.left, oy = box.top;
  for (let k = 0; k <= 10; k++) { await p.mouse.move(ox + LX - 40 + 4 * k, oy + LY - 20 + 2 * k); await p.waitForTimeout(40); }
  await p.waitForTimeout(4500);
  const smp = await p.evaluate(() => new Promise(r => { __stars.sample(); requestAnimationFrame(() => requestAnimationFrame(() => r(__stars.sample()))); }));
  const c = await p.evaluate(() => __stars.canvas.getBoundingClientRect().toJSON());
  const sx = c.x - ox, sy = c.y - oy;
  const stars = smp.stars.map(s => [r2(s.x + sx), r2(s.y + sy), r2(s.size), Math.round(s.alpha * 1000) / 1000, Math.round(s.hue * 1e4) / 1e4, s.clear])
    .filter(s => s[0] > -6 && s[0] < W + 6 && s[1] > -6 && s[1] < H + 6 && s[3] > .01 && s[5] > 0).map(s => s.slice(0, 5));
  const web = smp.web.map(w => [r2(w[0] + sx), r2(w[1] + sy), r2(w[2] + sx), r2(w[3] + sy), Math.round(w[4] * 1e4) / 1e4, w[5]])
    .filter(w => Math.min(w[0], w[2]) < W + 4 && Math.max(w[0], w[2]) > -4 && Math.min(w[1], w[3]) < H + 4 && Math.max(w[1], w[3]) > -4);
  const out = { source: "the website's home sky, stars.js sample() with the gravity lens resting at the crop's centre",
    crop: { x: ox, y: oy, w: W, h: H }, lens: { x: LX, y: LY }, E: r2(smp.shape.E), stars, web };
  fs.writeFileSync(path.join(__dirname, 'sky.json'), JSON.stringify(out));
  console.log('stars', stars.length, 'threads', web.length, 'lens E', out.E);
  await b.close();
})();
