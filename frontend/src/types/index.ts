export type RoleName = 'super_admin' | 'gov_analyst' | 'employer' | 'training_institute' | 'student';

export interface User {
  id: number;
  email: string;
  full_name: string;
  role_name: RoleName;
  role_display_name: string;
  organization?: string | null;
  state: string;
  district: string;
  is_active: boolean;
  permissions: string[];
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface JobSkillTag {
  name: string;
  confidence: number;
  is_verified: boolean;
}

export interface JobPosting {
  id: number;
  title: string;
  company: string;
  industry: string;
  state: string;
  district: string;
  min_salary: number;
  max_salary: number;
  experience_min: number;
  experience_max: number;
  qualification: string;
  description: string;
  openings_count: number;
  source_type: string;
  posted_year: number;
  posted_month: number;
  skills: JobSkillTag[];
}

export interface ExtractedSkillItem {
  name: string;
  category: string;
  sector: string;
  confidence: number;
  method: string;
  matched_phrase: string;
}

export interface NLPExtractResponse {
  technical_skills: ExtractedSkillItem[];
  soft_skills: ExtractedSkillItem[];
  qualifications: string[];
  experience: string;
  job_roles: string[];
  industry_sectors: string[];
  related_skills: string[];
  engine_metadata: {
    spacy_pipeline: string;
    tfidf_semantic_matching: boolean;
    total_extracted: number;
  };
}

export interface ModelMetric {
  model_name: string;
  mae: number;
  rmse: number;
  predicted_end_demand: number;
  growth_pct: number;
  supports_ci: boolean;
}

export interface ForecastResponse {
  scope: string;
  state: string;
  district: string;
  industry: string;
  skill_name: string;
  horizon_years: number;
  best_model: string;
  current_demand: number;
  predicted_demand: number;
  growth_pct: number;
  trend: string;
  ci_lower: number;
  ci_upper: number;
  model_comparison: ModelMetric[];
  historical_series: { period: string; actual_demand: number; supply: number }[];
  forecast_series: {
    period: string;
    predicted_demand: number;
    linear_regression: number;
    random_forest: number;
    xgboost: number;
    arima: number;
    ci_lower: number;
    ci_upper: number;
  }[];
  explanation: {
    why: string;
    influencing_factors: { factor: string; weight_pct: number }[];
    driving_skills: string[];
    historical_window: string;
    limitations: string[];
    data_source: string;
    updated_at: string;
  };
  provenance_label: string;
}

export interface DistrictMapPoint {
  id: number;
  state: string;
  district: string;
  region: string;
  latitude: number;
  longitude: number;
  is_featured: boolean;
  industrial_cluster?: string;
  job_demand: number;
  workforce_supply: number;
  skill_shortage: number;
  severity: string;
  top_emerging_skills: { name: string; gap: number; growth: number }[];
  industries: string[];
  recommended_training: { id: number; title: string; sector: string; priority: string; capacity: number }[];
  provenance: string;
}
