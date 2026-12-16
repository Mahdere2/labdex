/**
 * Tiny i18n layer. Messages live in ./messages/<code>.json; en.json is the source of truth.
 * Lookup order: chosen language -> English -> the key itself, so nothing ever renders empty.
 */
import en from "./messages/en.json";
import de from "./messages/de.json";

type Messages = { [key: string]: string | Messages };

export const languages = [
  { code: "en", name: "English" },
  { code: "de", name: "Deutsch" },
] as const;

const catalogs: Record<string, Messages> = { en, de };
const STORAGE_KEY = "labdex.locale";

function detect(): string {
  const stored = localStorage.getItem(STORAGE_KEY);
  if (stored && stored in catalogs) return stored;
  for (const tag of navigator.languages ?? [navigator.language]) {
    const code = tag.toLowerCase().split("-")[0];
    if (code in catalogs) return code;
  }
  return "en";
}

export const i18n = $state({
  locale: typeof window === "undefined" ? "en" : detect(),
});

if (typeof document !== "undefined") document.documentElement.lang = i18n.locale;

export function setLocale(code: string) {
  i18n.locale = code in catalogs ? code : "en";
  localStorage.setItem(STORAGE_KEY, i18n.locale);
  document.documentElement.lang = i18n.locale;
}

function lookup(messages: Messages | undefined, key: string): string | undefined {
  let node: string | Messages | undefined = messages;
  for (const part of key.split(".")) {
    if (typeof node !== "object" || node === null) return undefined;
    node = node[part];
  }
  return typeof node === "string" ? node : undefined;
}

/** True if English has this key; used where a missing label should fall back to raw data. */
export function has(key: string): boolean {
  return lookup(en, key) !== undefined;
}

/** Translate `key`, replacing `{name}` placeholders with `params.name`. */
export function t(key: string, params: Record<string, string | number> = {}): string {
  const text = lookup(catalogs[i18n.locale], key) ?? lookup(en, key) ?? key;
  return text.replace(/\{(\w+)\}/g, (m, name) => (name in params ? String(params[name]) : m));
}
