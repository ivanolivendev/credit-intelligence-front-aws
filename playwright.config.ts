import { defineConfig } from '@playwright/test';
export default defineConfig({testDir:'tests',testMatch:'**/e2e/**/*.spec.ts', timeout:30000, use:{baseURL:'http://127.0.0.1:4200', viewport:{width:1440,height:900}, trace:'off'}, webServer:{command:'npm run start -- --host 127.0.0.1',url:'http://127.0.0.1:4200',reuseExistingServer:true,timeout:120000}});
