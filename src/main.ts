import { bootstrapApplication } from '@angular/platform-browser';
import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { provideRouter } from '@angular/router';
import { AppComponent, routes } from './app/app.component'; import { loadRuntimeConfig } from './app/core/config';
import { apiInterceptor } from './app/core/api.interceptor';
void loadRuntimeConfig().then(()=>bootstrapApplication(AppComponent, {providers: [provideRouter(routes), provideHttpClient(withInterceptors([apiInterceptor]))]})).catch(()=>bootstrapApplication(AppComponent,{providers:[provideRouter(routes),provideHttpClient(withInterceptors([apiInterceptor]))]}));
