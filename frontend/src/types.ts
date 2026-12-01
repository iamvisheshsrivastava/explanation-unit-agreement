export type Language = 'en' | 'de'
export type Level = 'subword' | 'word' | 'span'
export type Method = 'gradient_saliency' | 'integrated_gradients' | 'perturbation'

export interface OverallRow {
  language: Language
  level: Level
  mean: number | null
  ci_low: number | null
  ci_high: number | null
  n_valid: number
  n_total: number
}

export interface ChangeRow {
  language: Language
  from_level: Level
  to_level: Level
  mean: number | null
  ci_low: number | null
  ci_high: number | null
  n_valid: number
  n_total: number
}

export interface PairRow extends OverallRow { method_a: Method; method_b: Method }
export interface SentenceRow { sentence_id: string; language: Language; level: Level; method_a: Method; method_b: Method; rho: number | null; n_units: number }

export interface AgreementReport {
  sentence_results: SentenceRow[]
  summary: {
    by_pair: PairRow[]
    overall: OverallRow[]
    changes: ChangeRow[]
    bootstrap: { n_resamples: number; confidence: number; seed: number }
  }
  settings: { max_span_words: number; input_dir: string }
}

export interface SubwordUnit {
  subword: string
  word_index: number
}

export interface SpanUnit {
  word_indices: number[]
  text: string
  kinds: string[]
  scored_word_indices: number[]
}

export interface AggregatedSentence {
  sentence_id: string
  language: Language
  levels: {
    subword: { units: SubwordUnit[]; scores: Record<Method, number[]> }
    word: { units: number[]; scores: Record<Method, number[]> }
    span: { units: SpanUnit[]; scores: Record<Method, number[]> }
  }
}

export interface SentenceIndexEntry {
  sentence_id: string
  language: Language
  text: string
}
