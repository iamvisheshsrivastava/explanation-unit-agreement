import { useEffect, useState } from 'react'
import { AgreementChart } from './AgreementChart'
import { SentenceExplorer } from './SentenceExplorer'
import type { AgreementReport } from './types'

const labels: Record<string, string> = { gradient_saliency: 'Saliency', integrated_gradients: 'Gradient path*', perturbation: 'Perturbation' }
const fmt = (v: number | null) => v == null ? 'N/A' : v.toFixed(3)

export default function App() {
  const [tab, setTab] = useState('overview')
  const [report, setReport] = useState<AgreementReport | null>(null)
  const [pair, setPair] = useState('all')
  const [error, setError] = useState('')
  useEffect(() => {
    const controller = new AbortController()
    fetch(`${import.meta.env.BASE_URL}data/agreement.json`, { signal: controller.signal })
      .then(r => { if (!r.ok) throw new Error('Analysis could not be loaded.'); return r.json() })
      .then(setReport).catch(e => { if (e.name !== 'AbortError') setError(e.message) })
    return () => controller.abort()
  }, [])
  const pairs = [...new Set(report?.summary.by_pair.map(r => `${r.method_a}|${r.method_b}`) ?? [])]
  const chart = pair === 'all' ? report?.summary.overall : report?.summary.by_pair.filter(r => `${r.method_a}|${r.method_b}` === pair)
  const count = new Set(report?.sentence_results.map(r => r.sentence_id)).size
  return <div className="app-shell">
    <header className="site-nav"><a href="#" className="brand"><span className="brand-mark">∑</span> Explanation Units <span className="status">In progress</span></a><a href="https://github.com/iamvisheshsrivastava/explanation-unit-agreement">Source code ↗</a></header>
    <main>
      <section className="hero">
        <div><p className="eyebrow">MULTILINGUAL NLP · MODEL INTERPRETABILITY</p><h1>Same model.<br />Different explanations.<br /><em>Does scale matter?</em></h1><p className="hero-copy">Explore how the unit of comparison changes agreement between attribution methods. From subwords to syntactic spans, in English and German.</p><div className="hero-actions"><button className="primary" onClick={() => {setTab('explorer'); document.getElementById('workspace')?.scrollIntoView({behavior:'smooth'})}}>Explore the evidence</button><a href="#methodology">Read the method</a></div></div>
        <div className="hero-visual" aria-label="Illustration of aggregation from subwords to words to syntactic spans"><div className="visual-label">A CHANGE OF RESOLUTION</div><div className="token-demo"><span>The</span><span className="heat1">chas</span><span className="heat2">##ed</span><span>mouse</span></div><div className="connector">↓ sum subword scores</div><div className="token-demo"><span>The</span><span className="heat3">chased</span><span>mouse</span></div><div className="connector">↓ group syntactic spans</div><div className="span-demo">a syntactic unit <span>Σ attribution</span></div><p>Illustration only · scores below come from the saved study.</p></div>
      </section>
      <div className="metric-strip"><div><strong>{count || '—'}</strong><span>sentences in the snapshot</span></div><div><strong>EN / DE</strong><span>two language conditions</span></div><div><strong>3 × 3</strong><span>methods × resolutions</span></div><div><strong>{report?.summary.bootstrap.n_resamples.toLocaleString() ?? '—'}</strong><span>sentence bootstrap resamples</span></div></div>
      <section id="workspace" className="workspace">
        <div className="section-heading"><div><p className="eyebrow">THE ANALYSIS WORKSPACE</p><h2>Look closer at agreement.</h2></div><div className="tabs" role="group" aria-label="Analysis view">{['overview','explorer'].map(t => <button key={t} aria-pressed={tab === t} className={tab === t ? 'active' : ''} onClick={() => setTab(t)}>{t === 'overview' ? 'Study overview' : 'Sentence explorer'}</button>)}</div></div>
        {error && <p role="alert" className="notice">{error} <button onClick={() => location.reload()}>Retry</button></p>}
        {tab === 'overview' ? <>
          <div className="panel"><div className="section-heading"><div><h3>Agreement across resolutions</h3><p className="muted">Mean Spearman ρ · {(report?.summary.bootstrap.confidence ?? .95) * 100}% sentence-bootstrap intervals</p></div><label className="control">Compare methods<select value={pair} onChange={e => setPair(e.target.value)}><option value="all">All method pairs</option>{pairs.map(p => <option key={p} value={p}>{p.split('|').map(m => labels[m]).join(' / ')}</option>)}</select></label></div>{chart ? <AgreementChart overall={chart} /> : !error && <p role="status">Loading analysis…</p>}</div>
          <div className="section-heading subsection"><div><p className="eyebrow">MATCHED SENTENCES · ALL METHOD PAIRS</p><h3>Does aggregation increase agreement?</h3></div><a className="text-link" href={`${import.meta.env.BASE_URL}data/agreement.json`} download="agreement.json">Download analysis JSON</a></div>
          <div className="change-grid">{report?.summary.changes.filter(r => r.from_level !== 'subword' || r.to_level !== 'span').map(r => <article className="change-card" key={`${r.language}${r.from_level}`}><span className={`language-tag ${r.language}`}>{r.language === 'en' ? 'English' : 'German'}</span><h4>{r.from_level} → {r.to_level}</h4><strong>{r.mean != null && r.mean > 0 ? '+' : ''}{fmt(r.mean)}</strong><p>CI [{fmt(r.ci_low)}, {fmt(r.ci_high)}]</p><span className={`evidence ${r.ci_low != null && r.ci_low > 0 ? 'supported' : ''}`}>{r.mean == null ? 'Insufficient data' : r.ci_low != null && r.ci_low > 0 ? 'Increase supported' : r.ci_high != null && r.ci_high < 0 ? 'Decrease supported' : 'Direction uncertain'}</span><small>{r.n_valid}/{r.n_total} matched sentences</small></article>)}</div>
        </> : <SentenceExplorer report={report} />}
      </section>
      <section id="methodology" className="methodology"><div><p className="eyebrow">REPRODUCIBLE BY DESIGN</p><h2>From token scores<br />to a testable comparison.</h2><p className="muted">A masked-language-model experiment using multilingual BERT. Each method explains the original token's logit at a masked position.</p><a className="text-link" href="https://huggingface.co/spaces/iamvisheshsrivastava/explanation-unit-agreement-api">Open the optional live sandbox ↗</a></div><div className="method-steps"><article><h3>Attribute</h3><p>Gradient saliency, a gradient-path magnitude variant*, and token perturbation score the same context subwords.</p></article><article><h3>Aggregate</h3><p>Sum aligned subwords into whitespace words, then short spaCy noun chunks and contiguous verb subtrees. The target contributes no score.</p><code>A(u) = Σ a(t), t ∈ u</code></article><article><h3>Compare</h3><p>Compute rank correlation for each method pair. Bootstrap sentences, and compare levels on matched sentences and method pairs.</p><code>ρ = corr(rank(A), rank(B))</code></article></div></section>
      <aside className="research-note"><strong>A pilot, with visible limitations.</strong><p>*The stored “integrated_gradients” field uses averaged gradient norms multiplied by embedding-distance norms. It is not standard coordinate-wise Integrated Gradients; these results are exploratory pending a corrected rerun. Spans overlap, often leaving only 2–3 units. Higher agreement does not establish explanation faithfulness. The live sandbox uses DistilBERT and may be quota-limited.</p></aside>
    </main><footer><span>Explanation Unit Agreement · An ongoing NLP experiment</span><a href="https://github.com/iamvisheshsrivastava/explanation-unit-agreement">Code, data & reproducibility ↗</a></footer>
  </div>
}
