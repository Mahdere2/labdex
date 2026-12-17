<script lang="ts">
	import { api, type Entity } from '#lib/api.js';
	import { kindLabel } from '#lib/format.js';
	import { t } from '#lib/i18n/index.svelte.js';

	let entities = $state<Entity[]>([]);
	let query = $state('');
	let error = $state('');
	let loaded = $state(false);

	$effect(() => {
		api
			.entities()
			.then((e) => {
				entities = e;
				loaded = true;
			})
			.catch((e) => (error = String(e)));
	});

	const groups = $derived.by(() => {
		const q = query.toLowerCase();
		const map = new Map<string, Entity[]>();
		for (const e of entities.filter((e) => e.name.toLowerCase().includes(q))) {
			map.set(e.kind, [...(map.get(e.kind) ?? []), e]);
		}
		return [...map.entries()];
	});
</script>

<div class="mb-6 flex flex-wrap items-center justify-between gap-4">
	<h1 class="text-2xl font-semibold">{t('inventory.title')}</h1>
	<a
		href="/api/export/rackula.zip"
		download
		title={t('inventory.rackula_hint')}
		class="ml-auto rounded-md px-3 py-1.5 text-sm text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100"
		>{t('inventory.rackula')}</a
	>
	<input
		bind:value={query}
		placeholder={t('inventory.search')}
		class="w-full min-w-0 rounded-md border border-zinc-700 bg-zinc-900 px-3 py-1.5 text-sm sm:w-64"
	/>
</div>

{#if error}<p class="text-red-400">{error}</p>{/if}
{#if loaded && entities.length === 0}
	<p class="text-zinc-400">{t('inventory.empty')}</p>
{/if}

<div class="grid gap-6 md:grid-cols-2">
	{#each groups as [kind, items] (kind)}
		<section class="rounded-lg border border-zinc-800 p-4">
			<h2 class="mb-3 text-sm font-medium text-zinc-400">
				{kindLabel(kind)} · {items.length}
			</h2>
			<ul class="space-y-1">
				{#each items as e (e.id)}
					<li>
						<a href="/entity/?id={e.id}" class="block rounded px-2 py-1 hover:bg-zinc-800">
							{e.name}
							<span class="text-xs text-zinc-500">{e.source}</span>
						</a>
					</li>
				{/each}
			</ul>
		</section>
	{/each}
</div>
