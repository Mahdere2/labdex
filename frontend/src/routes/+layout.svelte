<script lang="ts">
	import './layout.css';
	import { page } from '$app/state';
	import type { LayoutProps } from './$types';
	import { i18n, languages, setLocale, t } from '#lib/i18n/index.svelte.js';

	let { children }: LayoutProps = $props();

	const links = [
		{ href: '/', key: 'nav.inventory' },
		{ href: '/topology/', key: 'nav.topology' },
		{ href: '/changes/', key: 'nav.changes' },
		{ href: '/runbooks/', key: 'nav.runbooks' },
		{ href: '/security/', key: 'nav.security' }
	];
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
		<select
			aria-label={t('nav.language')}
			value={i18n.locale}
			onchange={(e) => setLocale(e.currentTarget.value)}
			class="rounded-md border border-zinc-700 bg-zinc-900 px-2 py-1 text-sm"
		>
			{#each languages as lang (lang.code)}
				<option value={lang.code}>{lang.name}</option>
			{/each}
		</select>
	</header>
	<main class="mx-auto max-w-6xl p-6">
		{@render children()}
	</main>
</div>
