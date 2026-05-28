import axios from 'axios';
import type {
  CreativeVariant,
  HtmlPayload,
  PhasesResponse,
  PhaseStep,
  ScoreCategory,
  ScoreJustification,
  SmsPayload,
  TemplateScore,
} from './types';

const http = axios.create({
  baseURL: '/api',
  timeout: 240_000,
});

export async function getPhases(): Promise<PhasesResponse> {
  const { data } = await http.get<PhasesResponse>('/phases');
  return data;
}

export async function uploadDocx(file: File, model: string): Promise<PhasesResponse> {
  const form = new FormData();
  form.append('file', file);
  form.append('model', model);
  const { data } = await http.post<PhasesResponse>('/phases/generate', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

export async function generateTemplate(args: {
  phase_key: string;
  phase_name: string;
  step_key: string;
  step_prompt: string;
  model: string;
  generate_subject: boolean;
}): Promise<HtmlPayload> {
  const { data } = await http.post<HtmlPayload>('/steps/template', args);
  return data;
}

export async function regenerateScore(
  payload: Partial<HtmlPayload>,
  model: string
): Promise<TemplateScore> {
  const { data } = await http.post<TemplateScore>('/steps/score', { payload, model });
  return data;
}

export async function regenerateSms(
  payload: Partial<HtmlPayload>,
  model: string
): Promise<SmsPayload> {
  const { data } = await http.post<SmsPayload>('/steps/sms', { payload, model });
  return data;
}

export async function generateCreativeVariants(args: {
  phase_key: string;
  phase_name: string;
  step_key: string;
  step_payload: PhaseStep;
  user_direction: string;
  model: string;
  score_categories?: ScoreCategory[];
  score_justifications?: ScoreJustification[];
}): Promise<CreativeVariant[]> {
  const { data } = await http.post<{ variants: CreativeVariant[] }>(
    '/steps/creative-variants',
    args
  );
  return data.variants;
}

export interface SmsAnalysis {
  char_count: number;
  max_chars: number;
  status?: string;
  source?: string;
  generated_at?: string;
  rules: Record<string, unknown>;
}

export async function analyzeSms(text: string): Promise<SmsAnalysis> {
  const { data } = await http.post<SmsAnalysis>('/sms/analyze', { text });
  return data;
}

export async function getSmsPreviewHtml(text: string): Promise<string> {
  const { data } = await http.post<{ html: string }>('/sms/preview-html', { text });
  return data.html;
}

export interface FilenamesResponse {
  email_filename: string;
  sms_filename: string;
  creative_filename_prefix: string;
}

export async function getFilenames(args: {
  phase_key: string;
  phase_name: string;
  step_key: string;
  uploaded_html_filename?: string;
}): Promise<FilenamesResponse> {
  const { data } = await http.post<FilenamesResponse>('/utils/filenames', args);
  return data;
}

export async function extractSubject(html: string): Promise<string> {
  const { data } = await http.post<{ subject: string }>('/utils/extract-subject', { html });
  return data.subject;
}

export async function fixHtml(html: string, model: string): Promise<string> {
  const { data } = await http.post<{ html: string }>('/utils/fix-html', { html, model });
  return data.html;
}

export type HeaderCategory = 'mba' | 'pos';

export interface HeaderAsset {
  name: string;
  url: string;
}

export async function listHeaders(category: HeaderCategory): Promise<HeaderAsset[]> {
  const { data } = await http.get<{ category: HeaderCategory; items: HeaderAsset[] }>(
    '/headers',
    { params: { category } }
  );
  return data.items;
}

export interface SfmcFolder {
  id: number;
  name: string;
  parentId: number | null;
}

export interface SfmcFoldersResponse {
  parent_id: number;
  folders: SfmcFolder[];
}

export async function listSfmcFolders(parentId?: number | null): Promise<SfmcFoldersResponse> {
  const { data } = await http.get<SfmcFoldersResponse>('/sfmc/folders', {
    params: parentId != null ? { parent_id: parentId } : undefined,
  });
  return data;
}

export interface SfmcUploadResponse {
  asset_id: number;
  asset_name: string;
  customer_key: string;
}

export async function uploadHtmlToSfmc(args: {
  asset_name: string;
  html_content: string;
  folder_id?: number | null;
  subject_line?: string;
  description?: string;
}): Promise<SfmcUploadResponse> {
  const { data } = await http.post<SfmcUploadResponse>('/sfmc/upload', args);
  return data;
}
