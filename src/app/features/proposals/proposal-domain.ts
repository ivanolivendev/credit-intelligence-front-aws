import { Proposal } from './proposal.types';
export function canAnalyze(p: Proposal): boolean { return p.extractionStatus === 'COMPLETED' && p.analysisStatus === 'NOT_STARTED' && !!p.extractedData && Object.values(p.extractedData).every((v) => typeof v === 'number' && Number.isFinite(v) && v >= 0); }
export function canDecide(p: Proposal): boolean { return p.extractionStatus === 'COMPLETED' && !!p.dossier && ('capacity' in p.dossier) && ('debtToIncomeRatio' in p.dossier) && p.decision === null; }
export function formatRatio(value: string | undefined): string { return value === undefined ? 'Indisponível' : new Intl.NumberFormat('pt-BR', {style:'percent', maximumFractionDigits:2}).format(Number(value)); }
