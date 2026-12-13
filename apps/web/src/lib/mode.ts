/** `mock` is the default so an unconfigured build can never be mistaken for live results (NFR-7). */
export const API_MODE: "mock" | "live" = import.meta.env.VITE_API_MODE === "live" ? "live" : "mock";
export const IS_MOCK = API_MODE === "mock";
