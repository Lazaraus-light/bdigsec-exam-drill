import sys, asyncio, json
from playwright.async_api import async_playwright
path = sys.argv[1]
MOCK = """
window.__store = {};
const mk = p => ({ id: p.split('/').pop(), path: p,
  async set(d){ window.__store[p] = JSON.parse(JSON.stringify(d)); },
  async get(){ const v = window.__store[p]; return { id: p.split('/').pop(), exists: !!v, data: () => v, metadata:{} }; },
  async delete(){ delete window.__store[p]; } });
const db = { doc: mk, collection: c => ({ async get(){ const n = c.split('/').length + 1;
  const docs = Object.keys(window.__store).filter(k => k.startsWith(c + '/') && k.split('/').length === n).map(k => ({ id: k.split('/').pop(), exists: true, data: () => window.__store[k] }));
  return { docs, size: docs.length, empty: !docs.length }; } }) };
window.claude = { use: async n => n === 'db' ? db : n === 'user' ? { id: async () => 'u1' } : null };
"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        ctx = await b.new_context(viewport={'width':1280,'height':900})
        await ctx.add_init_script(MOCK)
        pg = await ctx.new_page()
        errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://'+path); await pg.wait_for_timeout(600)
        # official practice: answer 3
        for i in range(3):
            await pg.keyboard.press('1'); await pg.click('#next')
        # predicted exam
        await pg.click('[data-set=predicted]'); await pg.click('#start')
        print('pred cells', await pg.locator('.cell').count(), '| info:', await pg.inner_text('#poolinfo'))
        await pg.screenshot(path='p_pred.png')
        for i in range(25):
            await pg.keyboard.press('2'); await pg.click('#next')
        await pg.wait_for_timeout(300)
        print('results:', (await pg.inner_text('#results'))[:160].replace('\n',' | '))
        # review a written question feedback
        await pg.click('.cell >> nth=1'); await pg.wait_for_timeout(100)
        print('fb:', (await pg.inner_text('.fb'))[:300].replace('\n',' | '))
        await pg.screenshot(path='p_fb.png')
        store = await pg.evaluate('window.__store')
        print('db docs:', len(store), sorted(store)[:4])
        rd = [v for k,v in store.items() if k.count('/')==3]
        print('round docs:', [(r['set'], r['mode'], r['answered'], r['correct'], len(r['events']), bool(r['finishedAt'])) for r in rd])
        # history
        await pg.click('#tab-history'); await pg.wait_for_timeout(300)
        print('status:', await pg.inner_text('#hstatus'))
        print('stats:', (await pg.inner_text('#hstats')).replace('\n',' '))
        await pg.screenshot(path='p_hist.png', full_page=True)
        await pg.click('#copylog'); await pg.wait_for_timeout(200)
        print('SUMMARY:\n' + (await pg.input_value('#dump'))[:900])
        await pg.click('#drillweak'); await pg.wait_for_timeout(200)
        print('drill:', await pg.inner_text('#poolinfo'))
        # reload -> history persisted
        pg2 = await ctx.new_page(); await pg2.goto('file://'+path+'#history'); await pg2.wait_for_timeout(600)
        print('after reload stats:', (await pg2.inner_text('#hstats')).replace('\n',' '))
        # no-claude fallback
        c2 = await b.new_context(viewport={'width':390,'height':844}); m = await c2.new_page()
        m.on('pageerror', lambda e: errs.append(str(e)))
        await m.goto('file://'+path); await m.wait_for_timeout(400)
        await m.click('[data-set=predicted]'); await m.click('#start'); await m.keyboard.press('1')
        print('phone sw', await m.evaluate('document.documentElement.scrollWidth'))
        await m.screenshot(path='p_phone.png')
        await m.goto('file://'+path+'#history'); await m.wait_for_timeout(500)
        print('phone hist status:', await m.inner_text('#hstatus'), '| sw', await m.evaluate('document.documentElement.scrollWidth'))
        print('ERRORS:', errs)
        await b.close()
asyncio.run(main())
