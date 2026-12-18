import { defineConfig } from "vite";
import tailwindcss from "@tailwindcss/vite";

// Same-origin requests; the browser never receives database/provider credentials.
const origin = process.env.INVESTIGATOR_API_ORIGIN || "http://127.0.0.1:8001";
const target = new URL(origin);
if (
  target.protocol !== "http:" ||
  target.hostname !== "127.0.0.1" ||
  target.username ||
  target.password ||
  target.pathname !== "/" ||
  target.search ||
  target.hash
) {
  throw new Error("INVESTIGATOR_API_ORIGIN must be an HTTP 127.0.0.1 origin");
}
const proxy = Object.fromEntries(
  ["/api", "/healthz", "/readyz"].map((path) => [
    path,
    { target: target.origin },
  ]),
);
export default defineConfig({
  plugins: [tailwindcss()],
  server: { port: 5173, strictPort: true, proxy },
  preview: { port: 5173, strictPort: true, proxy },
});
