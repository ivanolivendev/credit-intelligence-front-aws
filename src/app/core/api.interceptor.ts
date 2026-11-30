import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { config } from './config';
import { SessionService } from './session.service';
export const apiInterceptor: HttpInterceptorFn = (request, next) => { const token = inject(SessionService).accessToken(); const isApi = !!config.apiBaseUrl && request.url.startsWith(config.apiBaseUrl); return next(isApi && token ? request.clone({setHeaders: {Authorization: `Bearer ${token}`, 'X-Correlation-Id': crypto.randomUUID()}}) : request); };
