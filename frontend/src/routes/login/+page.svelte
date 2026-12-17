<script lang="ts">
	import { page } from '$app/state';
	import { api } from '#lib/api.js';
	import { t } from '#lib/i18n/index.svelte.js';

	let password = $state('');
	let error = $state('');
	let busy = $state(false);

	let input = $state<HTMLInputElement>();

	// Only paths on this origin, so the login cannot be used to send people elsewhere.
	// Parsing with URL also catches tricks like "/\\evil.example" that browsers treat as "//".
	const next = $derived.by(() => {
		const n = page.url.searchParams.get('next') ?? '/';
		try {
			const url = new URL(n, location.origin);
			return url.origin === location.origin ? url.pathname + url.search + url.hash : '/';
		} catch {
			return '/';
		}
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
			password = '';
		} finally {
			busy = false;
		}
		if (error) input?.focus();
	}
</script>

<div class="mx-auto mt-16 max-w-sm">
	<form class="card space-y-4 p-6" onsubmit={submit}>
		<div class="flex items-center gap-2">
			<img src="/favicon.svg" alt="" width="28" height="28" class="size-7" />
			<h1 class="text-xl font-semibold tracking-tight">{t('login.title')}</h1>
		</div>
		<label class="block text-sm">
			<span class="mb-1 block text-muted">{t('login.password')}</span>
			<!-- svelte-ignore a11y_autofocus -->
			<input
				type="password"
				bind:this={input}
				bind:value={password}
				aria-invalid={error ? true : undefined}
				aria-describedby={error ? 'login-error' : undefined}
				autocomplete="current-password"
				required
				autofocus
				class="input w-full"
			/>
		</label>
		{#if error}<p id="login-error" class="text-sm text-red-700 dark:text-red-400" role="alert">{error}</p>{/if}
		<button class="btn btn-primary w-full" disabled={busy}>{t('login.submit')}</button>
	</form>
</div>
