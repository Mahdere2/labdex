<script lang="ts">
	import { api, type Change, type Scan } from '#lib/api.js';
	import { i18n, t } from '#lib/i18n/index.svelte.js';

	let changes = $state<Change[]>([]);
	let lastScan = $state<Scan | null>(null);
	let scanning = $state(false);

	const load = () =>
		Promise.all([api.changes(), api.scans()]).then(([c, s]) => {
			changes = c;
			lastScan = s[0] ?? null;
		});
	$effect(() => {
		load();
	});

	async function scan() {
		scanning = true;
		try {
			await api.scan();
			await load();
		} finally {
			scanning = false;
		}
	}

	const color = { added: 'text-emerald-400', removed: 'text-red-400', modified: 'text-amber-400' };
</script>

<div class="mb-6 flex items-center justify-between">
	<h1 class="text-2xl font-semibold">{t('changes.title')}</h1>
	<button
		onclick={scan}
		disabled={scanning}
		class="rounded-md bg-indigo-600 px-3 py-1.5 text-sm disabled:opacity-50"
		>{scanning ? t('changes.scanning') : t('changes.scan_now')}</button
	>
</div>

{#if lastScan && lastScan.errors.length}
	<div class="mb-4 rounded-lg border border-red-900 bg-red-950/40 p-3 text-sm">
		<p class="font-medium text-red-300">
			{t(lastScan.status === 'failed' ? 'changes.scan_failed' : 'changes.scan_partial', {
				id: lastScan.id
			})}
		</p>
		<ul class="mt-1 font-mono text-xs text-red-200">
			{#each lastScan.errors as err, i (i)}<li>{err}</li>{/each}
		</ul>
	</div>
{:else if lastScan}
	<p class="mb-4 text-sm text-zinc-400">
		{t('changes.last_scan', {
			date: new Date(lastScan.started_at).toLocaleString(i18n.locale)
		})}
	</p>
{/if}

<ul class="divide-y divide-zinc-800 rounded-lg border border-zinc-800">
	{#each changes as c, i (i)}
		<li class="p-3 text-sm">
			<span class="mr-2 font-medium {color[c.kind]}">{t(`change.${c.kind}`)}</span>
			<a href="/entity/?id={c.entity.id}" class="hover:underline">{c.entity.name}</a>
			{#each Object.entries(c.diff) as [field, d] (field)}
				<div class="mt-1 ml-6 font-mono text-xs text-zinc-400">
					{field}: {JSON.stringify(d.old)} → {JSON.stringify(d.new)}
				</div>
			{/each}
		</li>
	{:else}
		<li class="p-3 text-sm text-zinc-400">{t('changes.none')}</li>
	{/each}
</ul>
