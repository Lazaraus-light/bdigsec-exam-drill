import sys, asyncio
from playwright.async_api import async_playwright
path = sys.argv[1]
MOCK = open('/home/claude/scripts/test2.py').read().split('MOCK = """')[1].split('"""')[0]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        ctx = await b.new_context(viewport={'width':1280,'height':900}); await ctx.add_init_script(MOCK)
        pg = await ctx.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        # seed an old-format round referencing a retired id to check history copes
        await pg.goto('file://'+path); await pg.wait_for_timeout(500)
        for setname in ['kahoot','older','predicted']:
            await pg.click(f'[data-set={setname}]'); await pg.click('[data-mode=practice]'); await pg.click('[data-set=%s]' % setname) if False else None
            await pg.click('#shuf') if setname=='kahoot' else None   # kahoot in original order
            await pg.click('#start'); n = await pg.locator('.cell').count()
            print(setname, 'cells', n, '|', (await pg.inner_text('#pinfo'))[:90].replace('\n',' '))
            for i in range(n):
                await pg.keyboard.press('1'); await pg.wait_for_timeout(20)
                if i == 5 and setname=='kahoot':
                    print('  K6 fb:', (await pg.inner_text('.fb'))[:120].replace('\n',' '))
                if i == 13 and setname=='kahoot':
                    print('  K14 fb:', (await pg.inner_text('.fb'))[:260].replace('\n',' '))
                    await pg.screenshot(path='t_k14.png')
                await pg.click('#next')
            await pg.wait_for_timeout(200)
            print('  result:', (await pg.inner_text('#results'))[:90].replace('\n',' | '))
            if setname=='kahoot': await pg.click('#shuf')
        await pg.click('#tab-history'); await pg.wait_for_timeout(300)
        print('stats:', (await pg.inner_text('#hstats')).replace('\n',' '))
        print('kinds:', (await pg.inner_text('#hkinds')).replace('\n',' | '))
        await pg.click('#copylog'); await pg.wait_for_timeout(200)
        txt = await pg.input_value('#dump'); print('summary has K-6 wrong?', 'K-6 ' in txt, '| lines', len(txt.splitlines()))
        m = await (await b.new_context(viewport={'width':390,'height':844})).new_page(); m.on('pageerror', lambda e: errs.append(str(e)))
        await m.goto('file://'+path); await m.wait_for_timeout(300); await m.click('[data-set=kahoot]'); await m.click('#start'); await m.keyboard.press('3')
        print('phone sw', await m.evaluate('document.documentElement.scrollWidth')); await m.screenshot(path='t_phone.png')
        print('ERRORS', errs); await b.close()
asyncio.run(main())
