// The stage uses the same colour tokens as the page (src/styles.css).
const css = getComputedStyle(document.documentElement);
const token = (name: string) => css.getPropertyValue(name).trim();

export const ACCENT = token("--color-accent");
export const FAULT = token("--color-fault");
export const GROUND = token("--color-line");
