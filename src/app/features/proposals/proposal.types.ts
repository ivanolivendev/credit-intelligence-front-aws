export type ExtractionStatus = 'NOT_STARTED' | 'PENDING' | 'COMPLETED' | 'FAILED'; export type AnalysisStatus = ExtractionStatus;
export interface ProposalSummary { id: string; status: 'DRAFT'|'PENDING'|'COMPLETED'; extractionStatus: ExtractionStatus; analysisStatus: AnalysisStatus; decision: 'APPROVED'|'REJECTED'|null; createdAt?: string; }
export interface ExtractedData { monthlyIncome: number | null; monthlyExpenses: number | null; monthlyObligations: number | null; requestedInstallment: number | null; }
export interface Dossier { capacity?: string; debtToIncomeRatio?: string; disposableIncome?: string; explanationStatus?: 'PENDING'|'AVAILABLE'|'UNAVAILABLE'; explanation?: string; }
export interface Proposal extends ProposalSummary { extractedData: ExtractedData | null; dossier: Dossier | null; bureau: {status: 'AVAILABLE'; reference: string} | null; extractionErrorCode?: string; }
export interface PageResult { items: ProposalSummary[]; page: number; size: number; totalElements: number; totalPages: number; }
