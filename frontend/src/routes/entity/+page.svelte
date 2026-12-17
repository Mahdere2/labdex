<script lang="ts">
	import { page } from '$app/state';
	import { api, type EntityDetail } from '#lib/api.js';
	import FindingList from '#lib/components/FindingList.svelte';
	import { i18n, t } from '#lib/i18n/index.svelte.js';
	import DiffView from '#lib/components/DiffView.svelte';
	import {
		composeError,
		fieldLabel,
		formatValue,
		isEmpty,
		isSection,
		kindLabel,
		relationLabel,
		sectionLabel
	} from '#lib/format.js';

	type Row = Record<string, unknown>;

	const id = $derived(Number(page.url.searchParams.get('id')));
	let detail = $state<EntityDetail | null>(null);
	let note = $state('');
	let saved = $state(false);

	$effect(() => {
		api.entity(id).then((d) => {
			detail = d;
			note = d.note;
		});
	});

	async function save() {
		await api.saveNote(id, note);
		saved = true;
		setTimeout(() => (saved = false), 1500);
	}

	const isObject = (v: unknown): v is Row =>
		typeof v === 'object' && v !== null && !Array.isArray(v);
	const isTable = (v: unknown): v is Row[] =>
		Array.isArray(v) && v.length > 0 && v.every(isObject);

	// Nested sections (Docker containers) become blocks; flat attributes go into one block.
	const sections = $derived.by(() => {
		if (!detail) return [];
		const attrs = detail.attributes;
		const flat: Row = {};
		const out: [string, Row][] = [];
		for (const [k, v] of Object.entries(attrs)) {
			if (isObject(v) && isSection(k)) out.push([k, v]);
			else flat[k] = v;
		}
		if (Object.keys(flat).length) out.push(["details", flat]);
		return out
			.map(([k, v]) => [k, Object.entries(v).filter(([f, x]) => !isEmpty(x) && f !== 'env_filtered')] as const)
			.filter(([, fields]) => fields.length > 0);
	});

	const envUnfiltered = $derived(
		(detail?.attributes.config as Row | undefined)?.env_filtered === false
	);
	const label = fieldLabel;
	let runbookHosts = $state<number[]>([]);
	$effect(() => {
		api
			.runbooks()
			.then((books) => (runbookHosts = books.map((b) => b.id)))
			.catch(() => (runbookHosts = [])); // the link is optional; the page shows its own errors
	});
	// Derived from the entity on screen, so the link never points at the previous one.
	const hasRunbook = $derived(detail !== null && runbookHosts.includes(detail.entity.id));
	const changeColor = {
		added: 'text-emerald-400',
		removed: 'text-red-400',
		modified: 'text-amber-400'
	};
</script>

{#if detail}
	<p class="text-sm text-zinc-400">{kindLabel(detail.entity.kind)}</p>
	<div class="mb-6 flex flex-wrap items-baseline justify-between gap-4">
		<h1 class="text-2xl font-semibold">{detail.entity.name}</h1>
		{#if hasRunbook}
			<a href="/runbook/?id={detail.entity.id}" class="text-sm text-indigo-400 hover:underline"
				>{t('entity.runbook')}</a
			>
		{/if}
	</div>

	<div class="grid gap-6 lg:grid-cols-[2fr_1fr]">
		<div class="space-y-4">
			{#each sections as [key, fields] (key)}
				<section class="rounded-lg border border-zinc-800 p-4">
					<h2 class="mb-3 text-sm font-medium text-zinc-400">
						{sectionLabel(key)}
					</h2>
					<dl class="grid grid-cols-[11rem_1fr] gap-x-4 gap-y-2 text-sm">
						{#each fields as [field, value] (field)}
							<dt class="text-zinc-400">{label(field)}</dt>
							<dd class="min-w-0">
								{#if field === 'files' && Array.isArray(value)}
									<div class="space-y-3">
										{#each value as file, i (i)}
											<div>
												<p class="mb-1 font-mono text-xs text-zinc-400">{file.path}</p>
												{#if file.content}
													<pre
														class="overflow-x-auto rounded-md border border-zinc-800 bg-zinc-900 p-3 font-mono text-xs leading-relaxed">{file.content}</pre>
												{:else}
													<p class="text-xs text-amber-400">
														{composeError(file.error)}
													</p>
												{/if}
											</div>
										{/each}
									</div>
								{:else if isTable(value)}
									<table class="w-full text-left font-mono text-xs">
										<thead class="text-zinc-500">
											<tr>
												{#each Object.keys(value[0]) as col (col)}
													<th class="pr-4 pb-1 font-normal">{label(col)}</th>
												{/each}
											</tr>
										</thead>
										<tbody>
											{#each value as row, i (i)}
												<tr>
													{#each Object.entries(row) as [col, cell] (col)}
														<td class="pr-4 break-all">{formatValue(col, cell)}</td>
													{/each}
												</tr>
											{/each}
										</tbody>
									</table>
								{:else if isObject(value)}
									<dl class="grid grid-cols-[auto_1fr] gap-x-3 font-mono text-xs">
										{#each Object.entries(value) as [k, v] (k)}
											<dt class="text-zinc-400">{k}</dt>
											<dd class="break-all">{formatValue(k, v)}</dd>
										{/each}
									</dl>
									{#if field === 'env' && envUnfiltered}
										<p class="mt-1 text-xs text-amber-400">
											{t('entity.env_unfiltered')}
										</p>
									{/if}
								{:else}
									<span class="font-mono break-all">{formatValue(field, value)}</span>
								{/if}
							</dd>
						{/each}
					</dl>
				</section>
			{/each}
			{#if detail.compose_service}
				{@const cs = detail.compose_service}
				<section class="rounded-lg border border-zinc-800 p-4">
					<div class="mb-3 flex items-baseline justify-between gap-4">
						<h2 class="text-sm font-medium text-zinc-400">{t('entity.compose_definition')}</h2>
						<a href="/entity/?id={cs.project.id}" class="text-xs text-indigo-400 hover:underline"
							>{t('entity.full_file', { name: cs.project.name })}</a
						>
					</div>
					{#each cs.blocks as b (b.path)}
						{#if cs.blocks.length > 1}
							<p class="mb-1 font-mono text-xs text-zinc-400">{b.path}</p>
						{/if}
						<pre
							class="mb-3 overflow-x-auto rounded-md border border-zinc-800 bg-zinc-900 p-3 font-mono text-xs leading-relaxed">{b.yaml}</pre>
					{:else}
						<p class="text-xs text-amber-400">{composeError(cs.reason ?? '')}</p>
					{/each}
				</section>
			{/if}
		</div>

		<div class="space-y-6">
			{#if detail.findings.length}
				<section class="rounded-lg border border-amber-900/60 p-4">
					<h2 class="mb-3 text-sm font-medium text-zinc-400">{t('security.title')}</h2>
					<FindingList findings={detail.findings} showEntity={false} />
				</section>
			{/if}
			{#if detail.related.length}
				<section class="rounded-lg border border-zinc-800 p-4">
					<h2 class="mb-3 text-sm font-medium text-zinc-400">{t('entity.related')}</h2>
					<dl class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
						{#each detail.related as r, i (i)}
							<dt class="text-zinc-400">{relationLabel(r.type, r.direction)}</dt>
							<dd>
								<a href="/entity/?id={r.entity.id}" class="hover:underline">{r.entity.name}</a>
								<span class="text-xs text-zinc-500"
									>{kindLabel(r.entity.kind)}</span
								>
							</dd>
						{/each}
					</dl>
				</section>
			{/if}
			<section class="rounded-lg border border-zinc-800 p-4">
				<h2 class="mb-3 text-sm font-medium text-zinc-400">{t('entity.notes')}</h2>
				<textarea
					bind:value={note}
					rows="8"
					class="w-full rounded-md border border-zinc-700 bg-zinc-900 p-2 font-mono text-sm"
				></textarea>
				<button onclick={save} class="mt-2 rounded-md bg-indigo-600 px-3 py-1.5 text-sm"
					>{saved ? t('entity.saved') : t('entity.save')}</button
				>
			</section>
			<section class="rounded-lg border border-zinc-800 p-4">
				<h2 class="mb-3 text-sm font-medium text-zinc-400">{t('entity.history')}</h2>
				<ol class="space-y-3 text-sm">
					{#each detail.changes as c, i (i)}
						<li>
							<p>
								<span class="font-medium {changeColor[c.kind]}">{t(`change.${c.kind}`)}</span>
								<a href="/changes/?scan={c.scan_id}" class="text-zinc-400 hover:underline"
									>{t('entity.history_scan', {
										id: c.scan_id,
										date: new Date(c.scan_started_at).toLocaleString(i18n.locale)
									})}</a
								>
							</p>
							{#if c.kind === 'modified'}
								<div class="mt-1"><DiffView diff={c.diff} /></div>
							{/if}
						</li>
					{/each}
				</ol>
			</section>
		</div>
	</div>
{/if}
