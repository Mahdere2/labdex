<script lang="ts">
	import type { Finding } from '#lib/api.js';
	import { t } from '#lib/i18n/index.svelte.js';

	let { findings, showEntity = true }: { findings: Finding[]; showEntity?: boolean } = $props();

	const badge = {
		high: 'border-red-800 bg-red-950/60 text-red-300',
		medium: 'border-amber-800 bg-amber-950/60 text-amber-300',
		low: 'border-zinc-700 bg-zinc-900 text-zinc-300'
	};
</script>

<ul class="space-y-2 text-sm">
	{#each findings as f, i (i)}
		<li class="flex items-start gap-3">
			<span class="mt-0.5 shrink-0 rounded border px-1.5 text-xs {badge[f.severity]}"
				>{t(`security.severity.${f.severity}`)}</span
			>
			<span>
				{#if showEntity}
					<a href="/entity/?id={f.entity.id}" class="font-medium hover:underline"
						>{f.entity.name}</a
					>:
				{/if}
				{t(`security.kind.${f.kind}`, f.params)}
			</span>
		</li>
	{/each}
</ul>
