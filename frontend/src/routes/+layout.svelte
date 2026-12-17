<script lang="ts">
	import './layout.css';
	import { page } from '$app/state';
	import type { LayoutProps } from './$types';
	import { api, type AuthInfo } from '#lib/api.js';
	import { i18n, languages, setLocale, t } from '#lib/i18n/index.svelte.js';

	let { children }: LayoutProps = $props();

	const links = [
		{ href: '/', key: 'nav.inventory' },
		{ href: '/topology/', key: 'nav.topology' },
		{ href: '/changes/', key: 'nav.changes' },
		{ href: '/runbooks/', key: 'nav.runbooks' },
		{ href: '/security/', key: 'nav.security' }
	];

	let auth = $state<AuthInfo | null>(null);
	const onLogin = $derived(page.url.pathname.startsWith('/login'));
	$effect(() => {
		api
			.me()
			.then((a) => {
				auth = a;
				if (a.mode === 'password' && a.user === null && !location.pathname.startsWith('/login')) {
					location.href = `/login/?next=${encodeURIComponent(location.pathname + location.search)}`;
				}
			})
			.catch(() => {
				// The pages show their own load errors; the header just stays without a user.
			});
	});

	async function logout() {
		await api.logout();
		location.href = '/login/';
	}
</script>

<svelte:head>
	<title>Labdex</title>
</svelte:head>

<div class="min-h-screen bg-zinc-950 text-zinc-100">
	<header
		class="flex flex-wrap items-center gap-x-8 gap-y-2 border-b border-zinc-800 px-4 py-3 sm:px-6"
	>
		<a href="/" class="flex items-center gap-2 text-lg font-semibold tracking-tight">
			<img src="/favicon.svg" alt="" width="24" height="24" class="size-6" />
			Labdex
		</a>
		{#if !onLogin}
		<nav class="flex flex-wrap gap-1 text-sm">
			{#each links as link (link.href)}
				<a
					href={link.href}
					class="rounded-md px-3 py-1.5 hover:bg-zinc-800"
					class:bg-zinc-800={page.url.pathname === link.href}>{t(link.key)}</a
				>
			{/each}
		</nav>
		<a
			href="/api/export.zip"
			download
			title={t('nav.export_hint')}
			class="ml-auto rounded-md px-3 py-1.5 text-sm hover:bg-zinc-800">{t('nav.export')}</a
		>
		{/if}
		<select
			aria-label={t('nav.language')}
			value={i18n.locale}
			onchange={(e) => setLocale(e.currentTarget.value)}
			class="rounded-md border border-zinc-700 bg-zinc-900 px-2 py-1 text-sm"
			class:ml-auto={onLogin}
		>
			{#each languages as lang (lang.code)}
				<option value={lang.code}>{lang.name}</option>
			{/each}
		</select>
		{#if auth?.mode === 'password' && auth.user && !onLogin}
			<button onclick={logout} class="rounded-md px-3 py-1.5 text-sm hover:bg-zinc-800"
				>{t('login.logout')}</button
			>
		{:else if auth?.mode === 'proxy' && auth.user}
			<span class="text-xs text-zinc-400">{auth.user}</span>
		{/if}
	</header>
	<main class="mx-auto max-w-6xl p-6">
		{#if auth?.mode === 'proxy' && auth.user === null}
			<p class="mb-4 rounded-md border border-amber-700 bg-amber-950 p-3 text-sm text-amber-200" role="alert">
				{t('login.proxy_required')}
			</p>
		{/if}
		{@render children()}
	</main>
</div>
