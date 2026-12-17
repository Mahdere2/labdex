<script lang="ts">
	import { kindStyle } from '#lib/kinds.js';

	let { kind, size = 16 }: { kind: string; size?: number } = $props();
	const style = $derived(kindStyle(kind));
</script>

<svg
	width={size}
	height={size}
	viewBox="0 0 24 24"
	fill="none"
	style:stroke={style.color}
	stroke-width="2"
	stroke-linecap="round"
	stroke-linejoin="round"
	aria-hidden="true"
	class="shrink-0"><path d={style.icon} /></svg
>
