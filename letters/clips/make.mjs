// Short upright videos (1080x1920, with free music, no voice) in our own colours, made from words in clips.json. Free, no account, nothing is published.
// NODE_PATH=$(npm root -g) node letters/clips/make.mjs <out folder> [name] [network]   needs playwright and ffmpeg. One file for each network: only the address at the end differs (`posts.json`), so that we know which post brought a visitor.
// `line` in a scene is written on the sheet of paper, one more with each scene. `to` (lines) is the real address on the envelope at the end; without it the envelope has none.
// The apps lay their own buttons and words over the top 12%, the right 15% and the bottom 20% of the picture (seen on our first post, 2 Jan 2027): every word of ours stays out of there, and the build stops when one does not.
// Every fact comes from a page we read (companies.py, guides.py). No logo, no made-up person, no promise.
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const { chromium } = createRequire(import.meta.url)('playwright');
const here = new URL('.', import.meta.url), [out = '.', only, just] = process.argv.slice(2);
const clips = JSON.parse(readFileSync(new URL('clips.json', here), 'utf8')).filter((c) => !only || c.name === only);
const { networks, posts } = JSON.parse(readFileSync(new URL('../posts.json', here), 'utf8'));
const font = readFileSync(new URL('../young-serif.woff2', here)).toString('base64');
const heron = /HERON = \(?'(<svg.*?<\/svg>)'/s.exec(readFileSync(new URL('../look.py', here), 'utf8'))?.[1] ?? '';
const safe = (s = '') => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/\n/g, '<br>');
const STEPS = 10, FPS = 30;                        // the words slide in over STEPS frames, then stand still

const css = `@font-face{font-family:Y;src:url(data:font/woff2;base64,${font})}*{box-sizing:border-box;margin:0}body{width:1080px;height:1920px;background:#143f3d;color:#fff;font-family:Inter,system-ui,sans-serif;overflow:hidden;position:relative}
.bar{position:absolute;top:236px;left:90px;right:170px;display:flex;gap:12px}.bar i{flex:1;height:10px;border-radius:5px;background:#ffffff33}.bar .on{background:#ff8d66}
.box{position:absolute;left:90px;right:170px;top:282px;opacity:calc(var(--t));transform:translateY(calc((1 - var(--t)) * 70px))}
.tag{display:inline-block;background:#ff8d66;color:#1c1511;font-weight:700;font-size:48px;padding:12px 30px;border-radius:60px;margin-bottom:30px}.big{font:400 116px/1.06 Y,Georgia,serif;font-variant-numeric:lining-nums;margin-bottom:28px}.small{font-size:55px;line-height:1.3;color:#e4efec}
.note{margin-top:24px;font-size:42px;line-height:1.4;color:#ffd9b8}
.env{position:absolute;left:100px;right:180px;top:1020px;height:360px;background:#f4e6cf;border-radius:16px;transform:rotate(-3deg);color:#10302e;font:36px/1.4 Georgia,serif;padding:30px 36px}.env b{position:absolute;left:250px;top:170px;font-weight:400}.env .four{left:170px;top:140px;font-size:34px}.env i{position:absolute;right:36px;top:36px;width:130px;height:150px;border:5px dashed #fff;background:#143f3d;color:#fff;display:grid;place-items:center}.env svg{width:90px;height:90px}
.sheet{position:absolute;left:96px;right:176px;top:900px;height:490px;background:#fff;color:#10302e;border-radius:12px;padding:32px 38px;font:36px/1.35 Georgia,serif;transform:rotate(1.2deg);box-shadow:0 24px 60px #0006}.sheet p{margin-bottom:20px}.sheet p:last-child{margin:0}.sheet p:last-child{opacity:var(--t)}.sheet .new{background:linear-gradient(#ffd9c8,#ffd9c8) no-repeat 0 100%/100% 40%}
.foot{position:absolute;left:90px;right:170px;top:1428px;font-size:28px;line-height:1.35;color:#a9c4bf}`;

const browser = await chromium.launch(), page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
mkdirSync(out, { recursive: true });
for (const clip of clips) for (const [network, number] of Object.entries(networks).filter(([n]) => !just || n === just)) {
  const address = `letterheron.com/${posts.find((p) => p.id === clip.name).code}${number}`, name = `${clip.name}-${network}`;
  const work = mkdtempSync(join(tmpdir(), 'clip-')), list = [];
  for (const [i, s] of clip.scenes.entries()) {
    await page.setContent(`<style>${css}</style><div class="bar">${clip.scenes.map((_, n) => `<i class="${n <= i ? 'on' : ''}"></i>`).join('')}</div><div class="box"><div class="tag">${safe(s.tag)}</div><div class="big">${safe(s.big === 'letterheron.com/' ? address.replace('/', '\n/') : s.big)}</div><div class="small">${safe(s.small)}</div>${s.note ? `<div class="note">${safe(s.note)}</div>` : ''}</div>`
      + (s.envelope ? `<div class="env">Your name<br>Your address${clip.to ? `<b${clip.to.length > 3 ? ' class="four"' : ''}>${clip.to.map(safe).join('<br>')}</b>` : ''}<i>${heron}</i></div>` : '') + (!s.envelope && clip.scenes.some((x) => x.line) ? `<div class="sheet">${clip.scenes.slice(0, i + 1).filter((x) => x.line).map((x, n, all) => `<p><span class="${x === s && n === all.length - 1 ? 'new' : ''}">${safe(x.line)}</span></p>`).join('') || '<p></p>'}</div>` : '') + `<div class="foot">${safe(clip.source)}</div>`);
    await page.evaluate(() => document.fonts.ready);
    await page.evaluate(() => { const big = document.querySelector('.big'); for (let n = 116; n > 76 && big.scrollWidth > 820; n -= 4) big.style.fontSize = `${n - 4}px`; });
    const wide = await page.evaluate(() => {
      const ends = (q) => document.querySelector(q)?.getBoundingClientRect(), sheet = document.querySelector('.sheet');
      return [...document.querySelectorAll('.box *, .sheet p, .foot')].some((x) => x.scrollWidth > x.clientWidth + 1 && x.clientWidth) || [...document.querySelectorAll('.box *')].some((x) => x.getBoundingClientRect().right > 918)
        || ends('.box').bottom > (ends('.env')?.top ?? ends('.sheet')?.top ?? 1410) - 8 || (sheet && sheet.scrollHeight > sheet.clientHeight) || ends('.foot').bottom > 1536;
    });
    if (wide) throw new Error(`${clip.name}, scene ${i + 1}: the words do not fit`);
    for (let n = 1; n <= STEPS; n++) {
      await page.evaluate((t) => document.body.style.setProperty('--t', String(1 - (1 - t) ** 3)), i === 0 ? 1 : n / STEPS);       // the first picture is complete at once: it is also the cover
      const file = join(work, `${i}-${n}.png`);
      await page.screenshot({ path: file });
      list.push(`file '${file}'`, `duration ${n < STEPS ? 1 / FPS : s.seconds - (STEPS - 1) / FPS}`);
      if (i === 0) { list[list.length - 1] = `duration ${s.seconds}`; break; }
    }
  }
  list.push(list.at(-2));
  writeFileSync(join(work, 'list.txt'), list.join('\n'));
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', join(work, 'list.txt'), '-vf', `fps=${FPS},format=yuv420p`, '-c:v', 'libx264', '-preset', 'slower', '-crf', '26', join(work, 'silent.mp4')]);
  // "Pickled Pink", Kevin MacLeod, CC0 (wo34-video/letterheron-v4.2-credits.md): a soft start and a two second fade at the end.
  const long = Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', join(work, 'silent.mp4')]));
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', join(work, 'silent.mp4'), '-i', fileURLToPath(new URL('../../docs/requests/wo34-video/pickled-pink.mp3', here)), '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
    '-af', `atrim=0:${long},loudnorm=I=-16:TP=-1.5,afade=t=in:d=0.15,afade=t=out:st=${long - 2}:d=2`, '-ar', '48000', '-c:a', 'aac', '-b:a', '160k', '-t', `${long}`, '-movflags', '+faststart', join(out, `${name}.mp4`)]);
  rmSync(work, { recursive: true });
  console.log(`${name}.mp4  ${clip.scenes.reduce((a, s) => a + s.seconds, 0).toFixed(1)} s`);
}
await browser.close();
