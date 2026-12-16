<script lang="ts">
	import type { FieldDiff } from '#lib/api.js';
	import { t } from '#lib/i18n/index.svelte.js';

	let { diff }: { diff: Record<string, FieldDiff> } = $props();

	const show = (v: unknown) =>
		v === null || v === undefined || v === ''
			? '–'
			: typeof v === 'string'
				? v
				: JSON.stringify(v);
	const lineClass = (line: string) =>
		line.startsWith('+')
			? 'text-emerald-400'
			: line.startsWith('-')
				? 'text-red-400'
				: line.startsWith('@@')
					? 'text-zinc-500'
					: 'text-zinc-400';
</script>

<dl class="space-y-1 font-mono text-xs">
	{#each Object.entries(diff) as [field, d] (field)}
		<div>
			<dt class="text-zinc-400">{field}</dt>
			<dd class="ml-4 break-all">
				{#if d.lines}
					<pre class="overflow-x-auto rounded border border-zinc-800 bg-zinc-900 p-2">{#each d.lines as line, i (i)}<span
								class={lineClass(line)}>{line}</span
							>{'\n'}{/each}</pre>
				{:else if d.added || d.removed}
					{#each d.removed ?? [] as v, i (i)}
						<div class="text-red-400">− {show(v)}</div>
					{/each}
					{#each d.added ?? [] as v, i (i)}
						<div class="text-emerald-400">+ {show(v)}</div>
					{/each}
					{#if !d.added?.length && !d.removed?.length}
						<div class="text-zinc-400">{t('diff.reordered')}</div>
					{/if}
				{:else}
					<span class="text-red-400 line-through decoration-red-400/50">{show(d.old)}</span>
					<span class="text-zinc-500">→</span>
					<span class="text-emerald-400">{show(d.new)}</span>
				{/if}
			</dd>
		</div>
	{/each}
</dl>
