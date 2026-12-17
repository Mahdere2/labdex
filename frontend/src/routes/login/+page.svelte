<script lang="ts">
	import { page } from '$app/state';
	import { api } from '#lib/api.js';
	import { t } from '#lib/i18n/index.svelte.js';

	let password = $state('');
	let error = $state('');
	let busy = $state(false);

	// Only same-site paths, so the login cannot be used to send people elsewhere.
	const next = $derived.by(() => {
		const n = page.url.searchParams.get('next') ?? '/';
		return n.startsWith('/') && !n.startsWith('//') ? n : '/';
	});

	async function submit(event: SubmitEvent) {
		event.preventDefault();
		busy = true;
		error = '';
		try {
			await api.login(password);
			location.href = next;
		} catch (e) {
			error = e instanceof Error ? e.message : String(e);
		} finally {
			busy = false;
		}
	}
</script>

<div class="mx-auto mt-16 max-w-sm">
	<form class="space-y-4 rounded-lg border border-zinc-800 p-6" onsubmit={submit}>
		<div class="flex items-center gap-2">
			<img src="/favicon.svg" alt="" width="28" height="28" class="size-7" />
			<h1 class="text-xl font-semibold">{t('login.title')}</h1>
		</div>
		<label class="block text-sm">
			<span class="mb-1 block text-zinc-400">{t('login.password')}</span>
			<!-- svelte-ignore a11y_autofocus -->
			<input
				type="password"
				bind:value={password}
				autocomplete="current-password"
				required
				autofocus
				class="w-full rounded-md border border-zinc-700 bg-zinc-900 px-3 py-1.5 text-sm"
			/>
		</label>
		{#if error}<p class="text-sm text-red-400" role="alert">{error}</p>{/if}
		<button class="w-full rounded-md bg-indigo-600 px-3 py-1.5 text-sm disabled:opacity-50" disabled={busy}>{t('login.submit')}</button>
	</form>
</div>
