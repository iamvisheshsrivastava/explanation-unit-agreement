const SPACE_EMBED_URL = 'https://iamvisheshsrivastava-explanation-unit-agreement-api.hf.space'

export function LiveDemo() {
  return (
    <div>
      <p className="text-sm mb-4" style={{ color: 'var(--text-secondary)' }}>
        This runs the real model live, hosted on{' '}
        <a href={SPACE_EMBED_URL} className="underline" style={{ color: 'var(--text-secondary)' }}>
          Hugging Face Spaces
        </a>
        . Type a sentence, pick a language and aggregation level, and click Analyze.
      </p>
      <iframe
        src={SPACE_EMBED_URL}
        title="Explanation Unit Agreement -- live demo"
        className="w-full rounded-lg border"
        style={{ borderColor: 'var(--border-hairline)', height: 720 }}
      />
    </div>
  )
}
