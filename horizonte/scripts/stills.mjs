// node scripts/stills.mjs CARPETA 100 200 ...  -> fotogramas sueltos para revisar
import {bundle} from '@remotion/bundler';
import {openBrowser, renderStill, selectComposition} from '@remotion/renderer';
import path from 'node:path';

const [dir, ...frames] = process.argv.slice(2);
const exe = process.env.REMOTION_BROWSER_EXECUTABLE ?? null;
const serveUrl = await bundle({entryPoint: path.resolve('src/index.ts')});
const browser = await openBrowser('chrome', {browserExecutable: exe});
const opts = {serveUrl, puppeteerInstance: browser, browserExecutable: exe};
const composition = await selectComposition({...opts, id: 'IdaYVuelta'});
for (const f of frames) {
	await renderStill({
		...opts,
		composition,
		frame: Number(f),
		scale: 1 / 3,
		imageFormat: 'jpeg',
		output: path.join(dir, `r_${f.padStart(4, '0')}.jpg`),
	});
}

await browser.close({silent: true});
