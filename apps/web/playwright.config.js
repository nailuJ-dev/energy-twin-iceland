import {defineConfig} from '@playwright/test';
export default defineConfig({
  testDir:'./e2e',use:{baseURL:'http://127.0.0.1:8080',trace:'retain-on-failure'},
  timeout:30000,retries:0,workers:1
  // P0.1 E2E must run against an actual, prestarted Rust binary + SQLite.
  // A mock server is forbidden. See scripts/smoke_p01.sh.
});
