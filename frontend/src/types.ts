// Shared types mirroring the FastAPI backend responses.

export interface Totals {
  calories: number;
  protein_g: number;
  carbs_g: number;
  fat_g: number;
  fiber_g: number;
}

export interface Goal {
  daily_calories: number;
  daily_protein: number;
  diet: string;
}

export interface JournalEntry {
  food: string;
  servings: number;
  calories: number;
  protein_g: number;
  carbs_g: number;
  fat_g: number;
  fiber_g: number;
}

export interface DailySummary {
  date: string;
  meals_logged: number;
  totals: Totals;
  goal: Goal;
  remaining_calories: number;
  remaining_protein_g: number;
  entries: JournalEntry[];
}

export interface TraceStep {
  step: number;
  tool: string;
  arguments: Record<string, unknown>;
  result: unknown;
}

export interface AgentResponse {
  reply: string;
  vision: string | null;
  audio: string | null;
  trace: TraceStep[];
  rounds: number;
  mode?: string;
  truncated?: boolean;
  summary?: DailySummary;
  error?: string;
}

export interface HealthStatus {
  ollama_ok: boolean;
  model: string;
  detail: string;
  audio_ok: boolean;
  audio_detail: string;
}
