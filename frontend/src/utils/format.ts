export function formatConfidence(score: number): string {
  return `${Math.round(score * 100)}%`
}
