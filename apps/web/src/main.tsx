import React from "react";
import ReactDOM from "react-dom/client";
import { App } from "./app/App";
import { IS_MOCK } from "./lib/mode";
import "./styles/base.css";

async function boot() {
  if (IS_MOCK) {
    const { worker } = await import("./mocks/browser");
    await worker.start({ onUnhandledFrame: "bypass" });
  }
  ReactDOM.createRoot(document.getElementById("root")!).render(<React.StrictMode><App /></React.StrictMode>);
}
void boot();
