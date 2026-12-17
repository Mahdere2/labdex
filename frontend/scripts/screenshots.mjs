// Takes screenshots of the main pages of a running Labdex (demo data) for pull requests.
// Usage: node scripts/screenshots.mjs <base-url> <out-dir>
import { mkdir } from 'node:fs/promises';
import { chromium } from 'playwright';

const [base = 'http://127.0.0.1:8000', out = 'screenshots'] = process.argv.slice(2);
await mkdir(out, { recursive: true });

const entities = await (await fetch(`${base}/api/entities`)).json();
const find = (kind, name) => entities.find((e) => e.kind === kind && (!name || e.name === name));
const container = find('container', 'immich-server') ?? find('container');

const pages = [
	['inventory', '/'],
	['topology', '/topology/'],
	['changes', '/changes/'],
	...(container ? [['container', `/entity/?id=${container.id}`]] : [])
];

const browser = await chromium.launch();
for (const scheme of ['dark', 'light']) {
	const page = await browser.newPage({
		viewport: { width: 1280, height: 800 },
		deviceScaleFactor: 1,
		colorScheme: scheme
	});
	for (const [name, path] of pages) {
		await page.goto(base + path, { waitUntil: 'networkidle' });
		await page.waitForTimeout(500); // topology layout and fitView
		await page.screenshot({ path: `${out}/${name}-${scheme}.png` });
		console.log(`${name}-${scheme}.png`);
	}
	await page.close();
}
await browser.close();
