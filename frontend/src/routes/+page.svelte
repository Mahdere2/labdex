<script lang="ts">
	import { api, type Entity } from '#lib/api.js';
	import KindIcon from '#lib/components/KindIcon.svelte';
	import { kindLabel } from '#lib/format.js';
	import { t } from '#lib/i18n/index.svelte.js';
	import { KIND_ORDER } from '#lib/kinds.js';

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

	const rank = (kind: string) => {
		const i = KIND_ORDER.indexOf(kind);
		return i === -1 ? KIND_ORDER.length : i;
	};

	const groups = $derived.by(() => {
		const q = query.trim().toLowerCase();
		const map = new Map<string, Entity[]>();
		for (const e of entities) {
			if (q && !e.name.toLowerCase().includes(q) && !e.source.toLowerCase().includes(q)) continue;
			map.set(e.kind, [...(map.get(e.kind) ?? []), e]);
		}
		return [...map.entries()]
			.sort(([a], [b]) => rank(a) - rank(b))
			.map(([kind, items]) => [kind, items.sort((a, b) => a.name.localeCompare(b.name))] as const);
	});
</script>

<div class="mb-6 flex flex-wrap items-center justify-between gap-4">
	<div>
		<h1 class="text-2xl font-semibold tracking-tight">{t('inventory.title')}</h1>
		{#if loaded && entities.length}
			<p class="text-sm text-muted">{t('inventory.count', { count: entities.length })}</p>
		{/if}
	</div>
	<a
		href="/api/export/rackula.zip"
		download
		title={t('inventory.rackula_hint')}
		class="ml-auto rounded-md px-3 py-1.5 text-sm text-muted hover:bg-surface-2 hover:text-fg"
		>{t('inventory.rackula')}</a
	>
	<input
		type="search"
		bind:value={query}
		placeholder={t('inventory.search')}
		aria-label={t('inventory.search')}
		class="input w-full sm:w-64"
	/>
</div>

{#if error}
	<p
		class="card border-red-300 text-sm text-red-700 dark:border-red-900 dark:text-red-300"
		role="alert"
	>
		{error}
	</p>
{:else if !loaded}
	<div class="grid gap-4 md:grid-cols-2" aria-busy="true">
		{#each [0, 1, 2, 3] as i (i)}
			<div class="card h-32 animate-pulse bg-surface-2"></div>
		{/each}
		<span class="sr-only">{t('inventory.loading')}</span>
	</div>
{:else if entities.length === 0}
	<div class="card py-12 text-center">
		<img src="/favicon.svg" alt="" width="40" height="40" class="mx-auto mb-3 size-10 opacity-80" />
		<p class="text-muted">{t('inventory.empty')}</p>
	</div>
{:else if groups.length === 0}
	<p class="text-sm text-muted">{t('inventory.no_match', { query })}</p>
{:else}
	<div class="grid items-start gap-4 md:grid-cols-2">
		{#each groups as [kind, items] (kind)}
			<section class="card">
				<h2 class="card-title flex items-center gap-2">
					<KindIcon {kind} size={14} />
					{kindLabel(kind)}
					<span class="ml-auto rounded-full bg-surface-2 px-2 py-0.5 text-[11px] text-muted"
						>{items.length}</span
					>
				</h2>
				<ul class="-mx-2 space-y-0.5">
					{#each items as e (e.id)}
						<li>
							<a
								href="/entity/?id={e.id}"
								class="flex items-center gap-2 rounded-md px-2 py-1.5 text-sm hover:bg-surface-2"
							>
								<span class="truncate">{e.name}</span>
								<span class="ml-auto shrink-0 text-xs text-subtle">{e.source}</span>
							</a>
						</li>
					{/each}
				</ul>
			</section>
		{/each}
	</div>
{/if}
