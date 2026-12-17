/** Light/dark theme: follows the system unless the user picked one in the header. */

export type ThemeMode = "system" | "light" | "dark";

const KEY = "labdex.theme";
const media = () => window.matchMedia("(prefers-color-scheme: dark)");

export const theme = $state<{ mode: ThemeMode }>({ mode: "system" });

function apply() {
  const dark =
    theme.mode === "dark" || (theme.mode === "system" && media().matches);
  document.documentElement.classList.toggle("dark", dark);
  // Keep the browser UI color in step with the theme the page actually shows.
  for (const meta of document.querySelectorAll<HTMLMetaElement>(
    'meta[name="theme-color"]',
  )) {
    meta.content = dark ? "#09090b" : "#fafaf9";
  }
}

let listening = false;

export function initTheme() {
  const stored = localStorage.getItem(KEY);
  theme.mode = stored === "light" || stored === "dark" ? stored : "system";
  apply();
  if (!listening) {
    media().addEventListener("change", apply);
    listening = true;
  }
}

export function cycleTheme() {
  const order: ThemeMode[] = ["system", "light", "dark"];
  theme.mode = order[(order.indexOf(theme.mode) + 1) % order.length];
  if (theme.mode === "system") localStorage.removeItem(KEY);
  else localStorage.setItem(KEY, theme.mode);
  apply();
}
