<script lang="ts">
	import { api, type Finding } from '#lib/api.js';
	import FindingList from '#lib/components/FindingList.svelte';
	import { t } from '#lib/i18n/index.svelte.js';

	let findings = $state<Finding[] | null>(null);

	$effect(() => {
		api.security().then((f) => (findings = f));
	});
</script>

<h1 class="mb-2 text-2xl font-semibold">{t('security.title')}</h1>
<p class="mb-6 text-sm text-zinc-400">{t('security.intro')}</p>

{#if findings}
	<section class="rounded-lg border border-zinc-800 p-4">
		{#if findings.length}
			<FindingList {findings} />
		{:else}
			<p class="text-sm text-zinc-400">{t('security.none')}</p>
		{/if}
	</section>
{/if}
