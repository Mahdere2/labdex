<script lang="ts">
	import type { Finding } from '#lib/api.js';
	import { t } from '#lib/i18n/index.svelte.js';

	let { findings, showEntity = true }: { findings: Finding[]; showEntity?: boolean } = $props();

	const badge = {
		high: 'border-red-300 bg-red-50 text-red-800 dark:border-red-800 dark:bg-red-950/60 dark:text-red-300',
		medium: 'border-amber-300 bg-amber-50 text-amber-800 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-300',
		low: 'border-line-strong bg-surface-2 text-muted'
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
