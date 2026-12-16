<script lang="ts">
	import { api, type RunbookSummary } from '#lib/api.js';
	import { kindLabel } from '#lib/format.js';
	import { t } from '#lib/i18n/index.svelte.js';

	let books = $state<RunbookSummary[]>([]);
	let loaded = $state(false);
	let error = $state('');

	$effect(() => {
		api
			.runbooks()
			.then((b) => {
				books = b;
				loaded = true;
			})
			.catch((e) => (error = String(e)));
	});
</script>

<h1 class="mb-2 text-2xl font-semibold">{t('runbook.title')}</h1>
<p class="mb-6 max-w-3xl text-sm text-zinc-400">{t('runbook.intro')}</p>

{#if error}<p class="text-red-400">{error}</p>{/if}
{#if loaded && books.length === 0}
	<p class="text-zinc-400">{t('runbook.empty')}</p>
{/if}

<ul class="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
	{#each books as b (b.id)}
		<li>
			<a
				href="/runbook/?id={b.id}"
				class="block rounded-lg border border-zinc-800 p-4 hover:border-zinc-600"
			>
				<p class="text-xs text-zinc-500">{kindLabel(b.kind)}</p>
				<p class="text-lg font-medium">{b.name}</p>
				<p class="mt-1 text-sm text-zinc-400">
					{t('runbook.steps', { count: b.steps })} ·
					<span class:text-amber-400={b.open_tasks > 0}
						>{t('runbook.open_tasks', { count: b.open_tasks })}</span
					>
				</p>
			</a>
		</li>
	{/each}
</ul>
