/** Color and icon per entity kind, shared by the inventory, entity pages and the topology. */

type KindStyle = { color: string; icon: string };

// Icons: 24x24 stroke paths (lucide-style), drawn with stroke="currentColor".
const ICONS = {
  server: "M3 4h18v6H3zM3 14h18v6H3zM7 7h.01M7 17h.01",
  monitor: "M3 4h18v12H3zM8 20h8M12 16v4",
  box: "M21 8 12 3 3 8v8l9 5 9-5zM3 8l9 5 9-5M12 13v8",
  layers: "M12 3 2 8l10 5 10-5zM2 13l10 5 10-5M2 18l10 5 10-5",
  terminal: "M4 17l6-5-6-5M12 19h8",
  cube: "M16.5 9.4 7.5 4.2M21 16V8l-9-5-9 5v8l9 5zM3.3 7 12 12l8.7-5M12 22V12",
  gear: "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z",
  globe:
    "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18",
  files:
    "M15 2H8a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7zM15 2v5h5M4 6v14a2 2 0 0 0 2 2h10",
  hash: "M4 9h16M4 15h16M10 3 8 21M16 3l-2 18",
  plug: "M12 22v-5M9 8V2M15 8V2M18 8v5a6 6 0 0 1-12 0V8z",
  dot: "M12 12h.01",
};

export const KINDS: Record<string, KindStyle> = {
  node: { color: "#6366f1", icon: ICONS.server },
  vm: { color: "#0ea5e9", icon: ICONS.monitor },
  lxc: { color: "#14b8a6", icon: ICONS.box },
  docker_host: { color: "#2563eb", icon: ICONS.layers },
  linux_host: { color: "#f43f5e", icon: ICONS.terminal },
  container: { color: "#22c55e", icon: ICONS.cube },
  service: { color: "#84cc16", icon: ICONS.gear },
  domain: { color: "#f59e0b", icon: ICONS.globe },
  compose_project: { color: "#a855f7", icon: ICONS.files },
  dns_record: { color: "#06b6d4", icon: ICONS.hash },
  dhcp_lease: { color: "#64748b", icon: ICONS.plug },
};

/** Order of kinds in the inventory and the legend: infrastructure first, names last. */
export const KIND_ORDER = Object.keys(KINDS);

export const kindStyle = (kind: string): KindStyle =>
  KINDS[kind] ?? { color: "#71717a", icon: ICONS.dot };
