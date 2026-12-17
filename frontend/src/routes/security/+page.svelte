<script lang="ts">
	import { api, type Finding } from '#lib/api.js';
	import FindingList from '#lib/components/FindingList.svelte';
	import { t } from '#lib/i18n/index.svelte.js';

	let findings = $state<Finding[] | null>(null);
	let error = $state('');

	$effect(() => {
		api
			.security()
			.then((f) => (findings = f))
			.catch((e: Error) => (error = e.message));
	});
</script>

<h1 class="mb-2 text-2xl font-semibold tracking-tight">{t('security.title')}</h1>
<p class="mb-6 text-sm text-muted">{t('security.intro')}</p>

{#if error}
	<p class="text-sm text-red-700 dark:text-red-400">{t('security.load_failed', { error })}</p>
{:else if findings}
	<section class="card">
		{#if findings.length}
			<FindingList {findings} />
		{:else}
			<p class="text-sm text-muted">{t('security.none')}</p>
		{/if}
	</section>
{/if}
