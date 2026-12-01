import { useEffect, useMemo, useState } from 'react'
import type { AggregatedSentence, Level, Method, SentenceIndexEntry } from './types'

const LEVELS: Level[] = ['subword', 'word', 'span']
const METHOD_LABEL: Record<Method, string> = {
  gradient_saliency: 'Gradient saliency',
  integrated_gradients: 'Integrated Gradients',
  perturbation: 'Perturbation',
}

function wordColorIntensities(
  units: AggregatedSentence['levels']['subword']['units'] | AggregatedSentence['levels']['word']['units'] | AggregatedSentence['levels']['span']['units'],
  scores: number[],
): Map<number, number> {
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

function HighlightedSentence({ text, colors }: { text: string; colors: Map<number, number> }) {
  const words = text.split(' ')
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

export function SentenceExplorer() {
  const [index, setIndex] = useState<SentenceIndexEntry[]>([])
  const [language, setLanguage] = useState<string>('en')
  const [sentenceId, setSentenceId] = useState<string>('')
  const [level, setLevel] = useState<Level>('span')
  const [sentence, setSentence] = useState<AggregatedSentence | null>(null)

  useEffect(() => {
    fetch(`${import.meta.env.BASE_URL}data/index.json`)
      .then((r) => r.json())
      .then((data: SentenceIndexEntry[]) => {
        setIndex(data)
        const first = data.find((d) => d.language === 'en')
        if (first) setSentenceId(first.sentence_id)
      })
  }, [])

  useEffect(() => {
    if (!sentenceId) return
    fetch(`${import.meta.env.BASE_URL}data/aggregated/${sentenceId}.json`)
      .then((r) => r.json())
      .then(setSentence)
  }, [sentenceId])

  const sentenceIds = useMemo(
    () => index.filter((d) => d.language === language).map((d) => d.sentence_id),
    [index, language],
  )

  const methods = sentence ? (Object.keys(sentence.levels.subword.scores) as Method[]) : []

  return (
    <div>
      <div className="flex flex-wrap gap-4 mb-5">
        <label className="flex flex-col gap-1 text-sm" style={{ color: 'var(--text-secondary)' }}>
          Language
          <select
            value={language}
            onChange={(e) => {
              setLanguage(e.target.value)
              const first = index.find((d) => d.language === e.target.value)
              if (first) setSentenceId(first.sentence_id)
            }}
            className="border rounded px-2 py-1.5 text-sm"
            style={{ borderColor: 'var(--border-hairline)', background: 'var(--surface-1)', color: 'var(--text-primary)' }}
          >
            <option value="en">English</option>
            <option value="de">German</option>
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sm" style={{ color: 'var(--text-secondary)' }}>
          Sentence
          <select
            value={sentenceId}
            onChange={(e) => setSentenceId(e.target.value)}
            className="border rounded px-2 py-1.5 text-sm min-w-[140px]"
            style={{ borderColor: 'var(--border-hairline)', background: 'var(--surface-1)', color: 'var(--text-primary)' }}
          >
            {sentenceIds.map((id) => (
              <option key={id} value={id}>
                {id}
              </option>
            ))}
          </select>
        </label>
        <div className="flex flex-col gap-1 text-sm" style={{ color: 'var(--text-secondary)' }}>
          Aggregation level
          <div className="flex gap-1.5 mt-0.5">
            {LEVELS.map((l) => (
              <button
                key={l}
                onClick={() => setLevel(l)}
                className="text-sm px-3 py-1.5 rounded border capitalize transition-colors"
                style={{
                  borderColor: 'var(--border-hairline)',
                  background: level === l ? 'var(--text-primary)' : 'var(--surface-1)',
                  color: level === l ? 'var(--surface-1)' : 'var(--text-secondary)',
                }}
              >
                {l}
              </button>
            ))}
          </div>
        </div>
      </div>

      {sentence && (
        <div className="grid gap-5" style={{ gridTemplateColumns: `repeat(${methods.length}, minmax(0, 1fr))` }}>
          {methods.map((method) => {
            const levelData = sentence.levels[level]
            const colors = wordColorIntensities(levelData.units as never, levelData.scores[method])
            return (
              <div key={method} className="rounded-lg border p-4" style={{ borderColor: 'var(--border-hairline)', background: 'var(--surface-1)' }}>
                <h3 className="text-sm font-medium mb-2" style={{ fontFamily: 'var(--sans)', color: 'var(--text-primary)' }}>
                  {METHOD_LABEL[method]}
                </h3>
                <HighlightedSentence text={sentenceText(index, sentenceId)} colors={colors} />
              </div>
            )
          })}
        </div>
      )}

      <p className="text-xs mt-4" style={{ color: 'var(--text-muted)' }}>
        Darker fill = higher |attribution score| at this aggregation level. The masked word carries no score and is never highlighted.
      </p>
    </div>
  )
}

function sentenceText(index: SentenceIndexEntry[], sentenceId: string): string {
  return index.find((d) => d.sentence_id === sentenceId)?.text ?? ''
}
