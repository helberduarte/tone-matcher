// Espelho tipado do formato JSON que a webapp_api já devolve — só tipagem,
// nunca lógica. As pydantic models de origem estão em
// src/tone_matcher/models/schemas.py (PedalPatch) e
// src/keyboard_engine/models/schemas.py (KeyboardPatchMatch/EffectsGuide).

export type Instrument = 'guitar' | 'bass' | 'keyboard'

export interface PedalBlock {
  block_id: string
  enabled: boolean
  params: Record<string, number | string>
}

export interface PedalPatch {
  device: string
  blocks: PedalBlock[]
  confidence_score: number
  warning: string | null
}

export interface KeyboardMatch {
  sf2_path: string
  bank: number
  program: number
  preset_name: string
  confidence_score: number
  warning: string | null
}

export interface EffectsGuide {
  reverb_type: string
  reverb_decay_s: number
  reverb_mix_pct: number
  low_cut_hz: number
  high_cut_hz: number
  comp_threshold_db: number
  comp_ratio: number
  comp_attack_ms: number
  comp_release_ms: number
  comp_character: string
  notes: string
}

export interface KeyboardPatch {
  match: KeyboardMatch
  effects_guide: EffectsGuide
}

export type PatchResponse = PedalPatch | KeyboardPatch

export function isKeyboardPatch(patch: PatchResponse): patch is KeyboardPatch {
  return 'match' in patch
}

// Mesmos parâmetros do POST /match da webapp_api (Sprint 11), que por sua
// vez espelham `tone-matcher --instrument ... --youtube/--input --start --end`.
export interface MatchRequest {
  instrument: Instrument
  youtube_url?: string
  input_path?: string
  start?: string
  end?: string
}

export interface MatchResponse {
  result: PatchResponse
  warning: string | null
}
