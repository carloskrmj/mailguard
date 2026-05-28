export interface PhaseStep {
  prompt: string;
  titulo?: string;
  [key: string]: unknown;
}

export interface Phase {
  nome_fase?: string;
  [stepKey: string]: PhaseStep | string | undefined;
}

export interface PhasesResult {
  [phaseKey: string]: Phase | unknown;
}

export interface PhasesResponse {
  result: PhasesResult | null;
  phases: Record<string, Phase>;
  ordered_phase_keys: string[];
}

export interface SmsRules {
  starts_with_prefix?: boolean;
  ends_with_optout?: boolean;
  has_accents?: boolean;
  contains_only_allowed_variables?: boolean;
  contains_link_tag?: boolean;
  within_total_limit?: boolean;
  body_estimated_chars?: number;
  body_budget?: number;
  body_text_budget_if_link?: number;
  [key: string]: unknown;
}

export interface SmsPayload {
  text: string;
  char_count: number;
  max_chars: number;
  status?: string;
  source?: string;
  generated_at?: string;
  rules: SmsRules;
}

export interface ScoreCategory {
  key: string;
  label: string;
  score: number;
  max: number;
  notes?: string;
}

export interface ScoreEvidence {
  source?: string;
  source_type?: string;
  page?: number | null;
  snippet?: string;
  url?: string;
  doi?: string;
}

export interface ScoreJustification {
  category_key: string;
  reason: string;
  evidence?: ScoreEvidence[];
  evidence_missing?: boolean;
}

export interface TemplateScore {
  template_hash: string;
  total: number;
  max_total: number;
  percentage: number;
  categories: ScoreCategory[];
  justifications?: ScoreJustification[];
  overall_notes?: string;
  knowledge?: {
    local_pdf_dir?: string;
    local_pdf_count?: number;
    fallback_articles_used?: boolean;
  };
  status: 'generated' | 'error' | 'not_generated' | string;
  error?: string;
  evaluated_at?: string;
  model?: string;
}

export interface HtmlPayload {
  html: string;
  subject?: string;
  content?: string;
  title?: string;
  cta_text?: string;
  phase_key: string;
  phase_name: string;
  step_key: string;
  sms_text: string;
  sms: SmsPayload;
  template_score: TemplateScore;
  uploaded_html_filename?: string;
  pipeline?: {
    stages?: Array<{ stage: string; status: string; artifacts: string[] }>;
    reprocessable?: Record<string, boolean>;
  };
}

export interface CreativeVariant {
  variant_index: number;
  variant_label: string;
  approach?: string;
  html: string;
  cta_text?: string;
  template_score?: TemplateScore;
  header_url?: string | null;
  header_filename?: string;
  header_error?: string;
  header_category?: string;
  header_used_references?: number;
  header_width?: number;
  header_height?: number;
}

export const EMPTY_TEMPLATE_SCORE: TemplateScore = {
  template_hash: '',
  total: 0,
  max_total: 25,
  percentage: 0,
  categories: [
    { key: 'clareza', label: 'Clareza', score: 0, max: 5 },
    { key: 'estrutura', label: 'Estrutura', score: 0, max: 5 },
    { key: 'copy', label: 'Copy', score: 0, max: 5 },
    { key: 'cta', label: 'CTA', score: 0, max: 5 },
    { key: 'conversao', label: 'Conversão', score: 0, max: 5 },
  ],
  status: 'not_generated',
};
