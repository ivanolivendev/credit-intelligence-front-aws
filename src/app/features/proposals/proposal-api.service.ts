import { HttpClient } from '@angular/common/http'; import { Injectable, inject } from '@angular/core'; import { Observable } from 'rxjs'; import { config } from '../../core/config'; import { PageResult, Proposal, ExtractedData } from './proposal.types';
@Injectable({providedIn: 'root'}) export class ProposalApi {
  private readonly http = inject(HttpClient); private readonly base = `${config.apiBaseUrl}/proposals`;
  list(page = 0, size = 20): Observable<PageResult> { return this.http.get<PageResult>(this.base, {params: {page, size}}); }
  get(id: string): Observable<Proposal> { return this.http.get<Proposal>(`${this.base}/${encodeURIComponent(id)}`); }
  createUpload(fileName: string): Observable<{proposalId:string; uploadUrl:string; expiresInSeconds:number}> { return this.http.post<{proposalId:string; uploadUrl:string; expiresInSeconds:number}>(`${this.base}/uploads`, {fileName, contentType:'application/pdf'}); }
  putPdf(url: string, file: Blob): Observable<unknown> { return this.http.put(url, file, {headers:{'Content-Type':'application/pdf'}, responseType:'text'}); }
  submit(id: string): Observable<unknown> { return this.http.post(`${this.base}/${encodeURIComponent(id)}/submit`, null); }
  analyze(id: string, data: Required<ExtractedData>): Observable<unknown> { return this.http.post(`${this.base}/${encodeURIComponent(id)}/analyze`, data); }
  bureau(id: string, cpf: string): Observable<unknown> { return this.http.post(`${this.base}/${encodeURIComponent(id)}/bureau`, {cpf}); }
  decide(id: string, decision: 'APPROVED'|'REJECTED'): Observable<unknown> { return this.http.post(`${this.base}/${encodeURIComponent(id)}/decision`, {decision}); }
  archive(id: string, reason: string): Observable<unknown> { return this.http.post(`${this.base}/${encodeURIComponent(id)}/archive`, {reason}); }
}
