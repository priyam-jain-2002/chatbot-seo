import { defineConfig } from "astro/config";
import sitemap from "@astrojs/sitemap";

export default defineConfig({
  site: "https://www.example-shop.test",
  trailingSlash: "never",
  build: { format: "file" },
  integrations: [sitemap()],
});
