import { useMemo, useState } from 'react'
import type { Language, Level, OverallRow } from './types'

const LEVELS: Level[] = ['subword', 'word', 'span']
const LEVEL_LABEL: Record<Level, string> = { subword: 'Subword', word: 'Word', span: 'Span' }
const LANG_LABEL: Record<Language, string> = { en: 'English', de: 'German' }
const LANG_COLOR: Record<Language, string> = { en: 'var(--series-en)', de: 'var(--series-de)' }

const WIDTH = 640
const HEIGHT = 360
const MARGIN = { top: 16, right: 16, bottom: 36, left: 44 }
const BAR_WIDTH = 24
const BAR_GAP = 2

export function AgreementChart({ overall }: { overall: OverallRow[] }) {
  const [hovered, setHovered] = useState<OverallRow | null>(null)
  const [showTable, setShowTable] = useState(false)

  const languages = useMemo(
    () => Array.from(new Set(overall.map((r) => r.language))).sort() as Language[],
    [overall],
  )
  const lookup = useMemo(() => {
    const map = new Map<string, OverallRow>()
    overall.forEach((r) => map.set(`${r.language}|${r.level}`, r))
    return map
  }, [overall])

  const plotW = WIDTH - MARGIN.left - MARGIN.right
  const plotH = HEIGHT - MARGIN.top - MARGIN.bottom
  const yMax = 1
  const yMin = -1
  const yScale = (v: number) => plotH - ((v - yMin) / (yMax - yMin)) * plotH

  const groupWidth = plotW / LEVELS.length
  const barsPerGroup = languages.length
  const totalBarsWidth = barsPerGroup * BAR_WIDTH + (barsPerGroup - 1) * BAR_GAP

  return (
    <div>
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-4">
          {languages.map((lang) => (
            <div key={lang} className="flex items-center gap-2 text-sm" style={{ color: 'var(--text-secondary)' }}>
              <span className="inline-block w-3 h-3 rounded-sm" style={{ background: LANG_COLOR[lang] }} />
              {LANG_LABEL[lang]}
            </div>
          ))}
        </div>
        <button
          onClick={() => setShowTable((v) => !v)}
          className="text-xs px-2.5 py-1 rounded border transition-colors"
          style={{ borderColor: 'var(--border-hairline)', color: 'var(--text-secondary)' }}
        >
          {showTable ? 'Show chart' : 'Show table'}
        </button>
      </div>

      {showTable ? (
        <table className="w-full text-sm tabular-nums">
          <thead>
            <tr style={{ color: 'var(--text-muted)' }} className="text-left border-b" >
              <th className="font-normal py-2">Language</th>
              <th className="font-normal py-2">Level</th>
              <th className="font-normal py-2 text-right">Mean ρ</th>
              <th className="font-normal py-2 text-right">CI low</th>
              <th className="font-normal py-2 text-right">CI high</th>
              <th className="font-normal py-2 text-right">n</th>
            </tr>
          </thead>
          <tbody>
            {overall.map((row) => (
              <tr key={`${row.language}-${row.level}`} className="border-b" style={{ borderColor: 'var(--gridline)' }}>
                <td className="py-2">{LANG_LABEL[row.language]}</td>
                <td className="py-2 capitalize">{row.level}</td>
                <td className="py-2 text-right">{row.mean?.toFixed(3) ?? '—'}</td>
                <td className="py-2 text-right">{row.ci_low?.toFixed(3) ?? '—'}</td>
                <td className="py-2 text-right">{row.ci_high?.toFixed(3) ?? '—'}</td>
                <td className="py-2 text-right">{row.n_valid}/{row.n_total}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <div className="chart-layout">
          <svg className="agreement-svg" viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label="Mean attribution-method agreement by aggregation level and language">
            <g transform={`translate(${MARGIN.left},${MARGIN.top})`}>
              {[-1, -0.5, 0, 0.5, 1].map((tick) => (
                <g key={tick}>
                  <line
                    x1={0}
                    x2={plotW}
                    y1={yScale(tick)}
                    y2={yScale(tick)}
                    stroke="var(--gridline)"
                    strokeWidth={1}
                  />
                  <text x={-10} y={yScale(tick)} dy={4} textAnchor="end" fontSize={11} fill="var(--text-muted)">
                    {tick.toFixed(2)}
                  </text>
                </g>
              ))}
              <line x1={0} x2={0} y1={0} y2={plotH} stroke="var(--baseline)" strokeWidth={1} />
              <line x1={0} x2={plotW} y1={plotH} y2={plotH} stroke="var(--baseline)" strokeWidth={1} />

              {LEVELS.map((level, gi) => {
                const groupX = gi * groupWidth + groupWidth / 2 - totalBarsWidth / 2
                return (
                  <g key={level}>
                    <text
                      x={gi * groupWidth + groupWidth / 2}
                      y={plotH + 22}
                      textAnchor="middle"
                      fontSize={12}
                      fill="var(--text-secondary)"
                    >
                      {LEVEL_LABEL[level]}
                    </text>
                    {languages.map((lang, li) => {
                      const row = lookup.get(`${lang}|${level}`)
                      const mean = row?.mean ?? 0
                      const barX = groupX + li * (BAR_WIDTH + BAR_GAP)
                      const barY = Math.min(yScale(mean), yScale(0))
                      const barH = Math.abs(yScale(0) - yScale(mean))
                      const isHovered = hovered === row
                      return (
                        <g
                          key={lang}
                          tabIndex={0}
                          role="img"
                          aria-label={`${LANG_LABEL[lang]}, ${level}: ${row?.mean?.toFixed(3) ?? 'unavailable'}`}
                          onFocus={() => row && setHovered(row)}
                          onBlur={() => setHovered(null)}
                          onMouseEnter={() => row && setHovered(row)}
                          onMouseLeave={() => setHovered(null)}
                          style={{ cursor: row ? 'pointer' : 'default' }}
                        >
                          <rect x={barX} y={0} width={BAR_WIDTH} height={plotH} fill="transparent" />
                          {row?.mean != null && (
                            <>
                              <rect
                                x={barX}
                                y={barY}
                                width={BAR_WIDTH}
                                height={barH}
                                rx={4}
                                fill={LANG_COLOR[lang]}
                                opacity={isHovered ? 1 : 0.88}
                              />
                              {row.ci_low != null && row.ci_high != null && (
                                <g stroke="var(--text-primary)" strokeWidth={1}>
                                  <line x1={barX + BAR_WIDTH / 2} x2={barX + BAR_WIDTH / 2} y1={yScale(row.ci_low)} y2={yScale(row.ci_high)} />
                                  <line x1={barX + BAR_WIDTH / 2 - 4} x2={barX + BAR_WIDTH / 2 + 4} y1={yScale(row.ci_low)} y2={yScale(row.ci_low)} />
                                  <line x1={barX + BAR_WIDTH / 2 - 4} x2={barX + BAR_WIDTH / 2 + 4} y1={yScale(row.ci_high)} y2={yScale(row.ci_high)} />
                                </g>
                              )}
                            </>
                          )}
                        </g>
                      )
                    })}
                  </g>
                )
              })}
            </g>
          </svg>

          <div
            className="min-w-[180px] rounded-lg border px-4 py-3 text-sm"
            style={{ borderColor: 'var(--border-hairline)', background: 'var(--surface-1)' }}
          >
            {hovered ? (
              <div>
                <div className="font-medium mb-1">
                  {LANG_LABEL[hovered.language]} · {LEVEL_LABEL[hovered.level]}
                </div>
                <div className="tabular-nums" style={{ color: 'var(--text-secondary)' }}>
                  mean ρ = {hovered.mean?.toFixed(3)}
                </div>
                <div className="tabular-nums text-xs mt-0.5" style={{ color: 'var(--text-muted)' }}>
                  CI [{hovered.ci_low?.toFixed(3)}, {hovered.ci_high?.toFixed(3)}]
                </div>
                <div className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>
                  {hovered.n_valid} / {hovered.n_total} sentences
                </div>
              </div>
            ) : (
              <div style={{ color: 'var(--text-muted)' }}>Hover a bar for details.</div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
