import { useEffect, useState } from 'react'
import { AgreementChart } from './AgreementChart'
import { SentenceExplorer } from './SentenceExplorer'
import { LiveDemo } from './LiveDemo'
import type { AgreementReport } from './types'

type Tab = 'overview' | 'explorer' | 'live'

function App() {
  const [tab, setTab] = useState<Tab>('overview')
  const [report, setReport] = useState<AgreementReport | null>(null)

  useEffect(() => {
    fetch(`${import.meta.env.BASE_URL}data/agreement.json`)
      .then((r) => r.json())
      .then(setReport)
  }, [])

  return (
    <div className="min-h-svh" style={{ background: 'var(--page)' }}>
      <div className="max-w-[880px] mx-auto px-6 py-14">
        <p className="text-xs tracking-widest uppercase mb-3" style={{ color: 'var(--text-muted)', fontFamily: 'var(--sans)' }}>
          Human-Centered NLP · Replication study
        </p>
        <h1 className="text-[40px] leading-[1.1] mb-4">
          Does the unit of analysis change which explanations we trust?
        </h1>
        <p className="text-[17px] max-w-[640px] mb-10" style={{ color: 'var(--text-secondary)', fontFamily: 'var(--serif)' }}>
          Three attribution methods rarely agree on which input tokens a model used. This
          study tests whether aggregating their subword scores into words or syntactic
          spans changes how much they agree — in English and German.
        </p>

        <div className="flex gap-6 border-b mb-8" style={{ borderColor: 'var(--gridline)' }}>
          {(['overview', 'explorer', 'live'] as Tab[]).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className="pb-3 text-sm font-medium transition-colors"
              style={{
                fontFamily: 'var(--sans)',
                color: tab === t ? 'var(--text-primary)' : 'var(--text-muted)',
                borderBottom: tab === t ? '2px solid var(--text-primary)' : '2px solid transparent',
              }}
            >
              {t === 'overview' ? 'Overview' : t === 'explorer' ? 'Sentence explorer' : 'Try it yourself'}
            </button>
          ))}
        </div>

        {tab === 'overview' ? (
          <section>
            <h2 className="text-xl mb-1">Mean method agreement by aggregation level</h2>
            <p className="text-sm mb-6" style={{ color: 'var(--text-muted)', fontFamily: 'var(--sans)' }}>
              Spearman correlation between method pairs, averaged within sentence then
              within language. Error bars are 95% bootstrap confidence intervals over
              sentences.
            </p>
            {report ? (
              <AgreementChart overall={report.summary.overall} />
            ) : (
              <p className="text-sm" style={{ color: 'var(--text-muted)' }}>
                Loading…
              </p>
            )}

            {report && (
              <div className="mt-10 text-sm leading-relaxed" style={{ color: 'var(--text-secondary)', fontFamily: 'var(--serif)' }}>
                <p>
                  Agreement rises from subword to word to span level in both languages,
                  with bootstrap intervals supporting the increase at almost every step —
                  consistent with Kamp, Beinborn &amp; Fokkens (2024), who found that
                  attribution-method agreement depends on the unit of comparison.
                </p>
              </div>
            )}
          </section>
        ) : tab === 'explorer' ? (
          <section>
            <h2 className="text-xl mb-1">Sentence explorer</h2>
            <p className="text-sm mb-6" style={{ color: 'var(--text-muted)', fontFamily: 'var(--sans)' }}>
              Pick a sentence and compare how each attribution method distributes
              importance, at subword, word, or syntactic-span level.
            </p>
            <SentenceExplorer />
          </section>
        ) : (
          <section>
            <h2 className="text-xl mb-1">Try it yourself</h2>
            <p className="text-sm mb-6" style={{ color: 'var(--text-muted)', fontFamily: 'var(--sans)' }}>
              Type any sentence and see the model compute attributions live, not from
              the precomputed study data.
            </p>
            <LiveDemo />
          </section>
        )}

        <footer className="mt-16 pt-6 border-t text-xs" style={{ borderColor: 'var(--gridline)', color: 'var(--text-muted)', fontFamily: 'var(--sans)' }}>
          Scoped from a project proposal to the Human-Centered Data Science group,
          University of Göttingen. Code and data on{' '}
          <a
            href="https://github.com/iamvisheshsrivastava/explanation-unit-agreement"
            className="underline"
            style={{ color: 'var(--text-secondary)' }}
          >
            GitHub
          </a>
          .
        </footer>
      </div>
    </div>
  )
}

export default App
