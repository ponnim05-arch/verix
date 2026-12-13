import js from "@eslint/js";
import reactHooks from "eslint-plugin-react-hooks";
import tseslint from "typescript-eslint";

export default tseslint.config(
  { ignores: ["dist", "src/lib/api-types.ts"] },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  {
    plugins: { "react-hooks": reactHooks },
    rules: {
      ...reactHooks.configs.recommended.rules,
      // CLAUDE.md rule 9 / UI spec 15: no raw hex colours in components.
      "no-restricted-syntax": ["error", { selector: "Literal[value=/#[0-9a-fA-F]{3,8}\\b/]", message: "Use design tokens, not raw hex colours." }],
    },
  },
);
