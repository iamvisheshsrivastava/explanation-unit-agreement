import { useState } from 'react'
import type { AggregatedSentence, Language, Level, Method } from './types'
import { wordColorIntensities, HighlightedSentence } from './highlight'

const LEVELS: Level[] = ['subword', 'word', 'span']
const METHOD_LABEL: Record<Method, string> = {
  gradient_saliency: 'Gradient saliency',
  integrated_gradients: 'Integrated Gradients',
  perturbation: 'Perturbation',
}

const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8711'

const EXAMPLES: Record<Language, string> = {
  en: 'The committee postponed its decision until the following week.',
  de: 'Die Stadt plant ein neues Fahrradwegenetz für das kommende Jahr.',
}

type ApiResult = { record: { text: string; masked_word_index: number }; aggregated: AggregatedSentence }

export function LiveDemo() {
  const [language, setLanguage] = useState<Language>('en')
  const [text, setText] = useState(EXAMPLES.en)
  const [level, setLevel] = useState<Level>('span')
  const [result, setResult] = useState<ApiResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function run() {
    setLoading(true)
    setError(null)
    try {
      const res = await fetch(`${API_URL}/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text, language }),
      })
      if (!res.ok) {
        const body = await res.json().catch(() => ({ detail: res.statusText }))
        throw new Error(body.detail ?? 'request failed')
      }
      setResult(await res.json())
    } catch (e) {
      setError(e instanceof Error ? e.message : 'something went wrong')
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  const methods = result ? (Object.keys(result.aggregated.levels.subword.scores) as Method[]) : []

  return (
    <div>
      <div className="flex flex-wrap gap-4 mb-4 items-end">
        <label className="flex flex-col gap-1 text-sm" style={{ color: 'var(--text-secondary)' }}>
          Language
          <select
            value={language}
            onChange={(e) => {
              const lang = e.target.value as Language
              setLanguage(lang)
              setText(EXAMPLES[lang])
              setResult(null)
            }}
            className="border rounded px-2 py-1.5 text-sm"
            style={{ borderColor: 'var(--border-hairline)', background: 'var(--surface-1)', color: 'var(--text-primary)' }}
          >
            <option value="en">English</option>
            <option value="de">German</option>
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

      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        rows={2}
        className="w-full border rounded px-3 py-2 text-[15px] mb-3"
        style={{ borderColor: 'var(--border-hairline)', background: 'var(--surface-1)', color: 'var(--text-primary)', fontFamily: 'var(--serif)' }}
      />

      <button
        onClick={run}
        disabled={loading}
        className="text-sm px-4 py-2 rounded font-medium mb-2"
        style={{ background: 'var(--text-primary)', color: 'var(--surface-1)', opacity: loading ? 0.6 : 1 }}
      >
        {loading ? 'Running the model…' : 'Analyze'}
      </button>

      <p className="text-xs mb-6" style={{ color: 'var(--text-muted)' }}>
        Runs a real multilingual masked-language model on your sentence, live — no caching, 3–20
        words, English or German. The live demo uses a lighter model (DistilBERT multilingual) for
        speed; the study's own results further down used the larger mBERT-base.
      </p>

      {error && (
        <p className="text-sm mb-4" style={{ color: 'var(--series-de)' }}>
          {error}
        </p>
      )}

      {result && (
        <div>
          <p className="text-sm mb-4" style={{ color: 'var(--text-secondary)' }}>
            Masked word:{' '}
            <strong>{result.record.text.split(' ')[result.record.masked_word_index]}</strong>{' '}
            — darker highlight = higher importance for predicting it back.
          </p>
          <div className="grid gap-5" style={{ gridTemplateColumns: `repeat(${methods.length}, minmax(0, 1fr))` }}>
            {methods.map((method) => {
              const levelData = result.aggregated.levels[level]
              const colors = wordColorIntensities(levelData.units as never, levelData.scores[method])
              return (
                <div key={method} className="rounded-lg border p-4" style={{ borderColor: 'var(--border-hairline)', background: 'var(--surface-1)' }}>
                  <h3 className="text-sm font-medium mb-2" style={{ fontFamily: 'var(--sans)', color: 'var(--text-primary)' }}>
                    {METHOD_LABEL[method]}
                  </h3>
                  <HighlightedSentence text={result.record.text} colors={colors} />
                </div>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}
