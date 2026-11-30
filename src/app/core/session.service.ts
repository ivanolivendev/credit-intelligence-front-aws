import { Injectable, signal } from '@angular/core'; import { UserManager, WebStorageStateStore } from 'oidc-client-ts'; import { config } from './config';
@Injectable({providedIn: 'root'})
export class SessionService {
  readonly accessToken = signal<string | null>(null); readonly role = signal<'analyst' | 'admin' | null>(null);
  private get manager():UserManager{return new UserManager({authority:config.issuer, metadata:{issuer:config.issuer,authorization_endpoint:`${config.hostedUiUrl}/oauth2/authorize`,token_endpoint:`${config.hostedUiUrl}/oauth2/token`,userinfo_endpoint:`${config.hostedUiUrl}/oauth2/userInfo`,end_session_endpoint:`${config.hostedUiUrl}/logout`,jwks_uri:`${config.issuer}/.well-known/jwks.json`},client_id:config.clientId,redirect_uri:config.redirectUri,post_logout_redirect_uri:config.logoutUri,response_type:'code',scope:'openid email profile',userStore:new WebStorageStateStore({store:sessionStorage}),monitorSession:false,automaticSilentRenew:false});}
  async login(): Promise<void> { if (!config.hostedUiUrl || !config.clientId) throw new Error('Configuração de autenticação indisponível.'); await this.manager.signinRedirect(); }
  async completeCallback(): Promise<void> { const user=await this.manager.signinRedirectCallback(); this.accessToken.set(user.access_token); const groups=user.profile['cognito:groups']; this.role.set(Array.isArray(groups) && groups.includes('admin') ? 'admin' : 'analyst'); }
  async logout(): Promise<void> { this.clear(); const url=new URL('/logout',config.hostedUiUrl);url.searchParams.set('client_id',config.clientId);url.searchParams.set('logout_uri',config.logoutUri);location.assign(url.toString()); }
  clear(): void { this.accessToken.set(null); this.role.set(null); }
}
