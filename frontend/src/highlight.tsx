import type { AggregatedSentence } from './types'

type Units =
  | AggregatedSentence['levels']['subword']['units']
  | AggregatedSentence['levels']['word']['units']
  | AggregatedSentence['levels']['span']['units']

export function wordColorIntensities(units: Units, scores: number[]): Map<number, number> {
  const maxAbs = Math.max(...scores.map((s) => Math.abs(s)), 1e-9)
  const colors = new Map<number, number>()
  units.forEach((unit, i) => {
    const intensity = Math.abs(scores[i]) / maxAbs
    let indices: number[] = []
    if (typeof unit === 'number') indices = [unit]
    else if ('word_index' in unit) indices = [unit.word_index]
    else if ('scored_word_indices' in unit) indices = unit.scored_word_indices
    indices.forEach((idx) => colors.set(idx, Math.max(colors.get(idx) ?? 0, intensity)))
  })
  return colors
}

export function HighlightedSentence({ text, colors }: { text: string; colors: Map<number, number> }) {
  const words = text.trim().split(/\s+/)
  return (
    <p className="leading-loose text-[15px]">
      {words.map((word, i) => {
        const intensity = colors.get(i) ?? 0
        return (
          <span
            key={i}
            className="inline-block mr-1 mb-1 px-1.5 py-0.5 rounded"
            style={{ background: `rgba(42, 120, 214, ${intensity.toFixed(2)})` }}
          >
            {word}
          </span>
        )
      })}
    </p>
  )
}
