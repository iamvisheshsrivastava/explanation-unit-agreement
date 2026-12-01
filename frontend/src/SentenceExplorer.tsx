import { useEffect, useMemo, useState } from 'react'
import type { AggregatedSentence, AgreementReport, Level, Method, SentenceIndexEntry } from './types'
import { wordColorIntensities, HighlightedSentence } from './highlight'
const LEVELS: Level[] = ['subword', 'word', 'span']
const LABEL: Record<Method,string> = {gradient_saliency:'Gradient saliency', integrated_gradients:'Gradient path*', perturbation:'Perturbation'}
export function SentenceExplorer({report}: {report: AgreementReport | null}) {
  const [index,setIndex] = useState<SentenceIndexEntry[]>([])
  const [language,setLanguage] = useState('en')
  const [sentenceId,setSentenceId] = useState('')
  const [query,setQuery] = useState('')
  const [level,setLevel] = useState<Level>('span')
  const [sentence,setSentence] = useState<AggregatedSentence | null>(null)
  const [error,setError] = useState('')
  useEffect(() => {
    const controller = new AbortController()
    fetch(`${import.meta.env.BASE_URL}data/index.json`,{signal:controller.signal}).then(r => {if(!r.ok) throw Error('Sentence index unavailable.');return r.json()}).then((data:SentenceIndexEntry[]) => {setIndex(data);setSentenceId(data.find(d=>d.language==='en')?.sentence_id ?? data[0]?.sentence_id ?? '')}).catch(e=>{if(e.name!=='AbortError')setError(e.message)})
    return ()=>controller.abort()
  },[])
  useEffect(()=>{
    if(!sentenceId)return
    const controller=new AbortController()
    setSentence(null);setError('')
    fetch(`${import.meta.env.BASE_URL}data/aggregated/${sentenceId}.json`,{signal:controller.signal}).then(r=>{if(!r.ok)throw Error('Sentence scores unavailable.');return r.json()}).then(setSentence).catch(e=>{if(e.name!=='AbortError')setError(e.message)})
    return ()=>controller.abort()
  },[sentenceId])
  const options=useMemo(()=>index.filter(d=>d.language===language && `${d.sentence_id} ${d.text}`.toLowerCase().includes(query.toLowerCase())),[index,language,query])
  const ready=sentence?.sentence_id===sentenceId ? sentence : null
  const text=index.find(d=>d.sentence_id===sentenceId)?.text ?? ''
  const words=text.trim().split(/\s+/)
  const data=ready?.levels[level]
  const methods=data ? Object.keys(data.scores) as Method[] : []
  const rows=report?.sentence_results.filter(r=>r.sentence_id===sentenceId && r.level===level) ?? []
  const labelUnit=(i:number)=>{const u=data!.units[i];return typeof u==='number' ? words[u] : 'subword' in u ? u.subword : u.text}
  const download=()=>{
    const blob=new Blob([JSON.stringify({text,...ready},null,2)],{type:'application/json'})
    const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=`${sentenceId}.json`;a.click();URL.revokeObjectURL(url)
  }
  return <div className="panel explorer">
    <div className="explorer-controls"><label className="control">Language<select value={language} onChange={e=>{setLanguage(e.target.value);setQuery('');setSentenceId(index.find(d=>d.language===e.target.value)?.sentence_id ?? '')}}><option value="en">English</option><option value="de">German</option></select></label><label className="control search">Search sentences<input placeholder="Search text or sentence ID" value={query} onChange={e=>setQuery(e.target.value)} /></label><label className="control">Sentence<select value={options.some(d=>d.sentence_id===sentenceId)?sentenceId:''} onChange={e=>setSentenceId(e.target.value)}><option value="" disabled>{options.length ? 'Select a sentence' : 'No matches'}</option>{options.map(d=><option key={d.sentence_id} value={d.sentence_id}>{d.sentence_id}</option>)}</select></label></div>
    <div className="section-heading"><div className="tabs" role="group" aria-label="Aggregation level">{LEVELS.map(l=><button key={l} aria-pressed={level===l} className={level===l?'active':''} onClick={()=>setLevel(l)}>{l}</button>)}</div><button disabled={!ready} className="text-link" onClick={download}>Download sentence JSON</button></div>
    {error && <p role="alert" className="notice">{error}</p>}
    {!ready && !error && <p role="status">Loading aligned scores…</p>}
    {ready && data && <><div className="sentence-context"><span className="eyebrow">{sentenceId} · {data.units.length} {level} units</span><p>{text}</p></div><div className="method-grid">{methods.map(method=>{
      const scores=data.scores[method];const ranked=scores.map((value,i)=>({value,i})).sort((a,b)=>Math.abs(b.value)-Math.abs(a.value)).slice(0,5)
      return <article className="attribution-card" key={method}><h3>{LABEL[method]}</h3><HighlightedSentence text={text} colors={wordColorIntensities(data.units,scores)} /><div className="top-units"><span className="eyebrow">TOP UNITS · RAW SCORES</span>{ranked.map(({value,i})=><div key={i} className="rank-row"><span title={labelUnit(i)}>{labelUnit(i)}</span><b>{value.toPrecision(3)}</b></div>)}{!ranked.length && <p>No eligible spans.</p>}</div></article>
    })}</div><div className="pair-strip">{rows.map(r=><div key={`${r.method_a}${r.method_b}`}><span>{LABEL[r.method_a]} / {LABEL[r.method_b]}</span><strong>ρ {r.rho==null?'undefined':r.rho.toFixed(3)}</strong></div>)}</div><p className="muted">Heatmaps normalize each method independently. Overlapping spans use the maximum intensity per word; subword view also projects onto whole words. Use top-unit scores to inspect the actual units. The masked word receives no score.</p></>}
  </div>
}
