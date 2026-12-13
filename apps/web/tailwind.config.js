/** All colours map to CSS variables defined in src/styles/tokens.css; no raw hex in components. */
const v = (name) => `var(--${name})`;
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: { 950: v("ink-950"), 900: v("ink-900"), 700: v("ink-700"), 500: v("ink-500") },
        line: v("line"), control: v("control"), canvas: v("canvas"), surface: v("surface"), sunk: v("surface-sunk"),
        blue: { 600: v("blue-600"), 700: v("blue-700"), 50: v("blue-50") },
        green: { 700: v("green-700"), 50: v("green-50") },
        amber: { 700: v("amber-700"), 50: v("amber-50") },
        red: { 700: v("red-700"), 50: v("red-50") },
        text: { DEFAULT: v("text"), 2: v("text-2"), 3: v("text-3") },
      },
      fontFamily: { display: v("font-display"), ui: v("font-ui"), mono: v("font-mono") },
      borderRadius: { sm: "6px", md: "10px", pill: "999px" },
      boxShadow: { e1: "var(--e1)", e2: "var(--e2)" },
      spacing: { 4.5: "18px" },
      transitionDuration: { fast: "120ms", base: "200ms", slow: "360ms" },
      transitionTimingFunction: { out: "cubic-bezier(0.2, 0.8, 0.2, 1)" },
    },
  },
  plugins: [],
};
