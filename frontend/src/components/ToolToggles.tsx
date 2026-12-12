interface Props {
  webSearch: boolean
  fileSearch: boolean
  hasFiles: boolean
  onWebSearch: (on: boolean) => void
  onFileSearch: (on: boolean) => void
}

function Toggle(props: {
  label: string
  hint: string
  checked: boolean
  disabled?: boolean
  onChange: (on: boolean) => void
}) {
  return (
    <label className={`toggle${props.disabled ? ' toggle--disabled' : ''}`}>
      <span className="toggle__text">
        <span className="toggle__label">{props.label}</span>
        <span className="toggle__hint">{props.hint}</span>
      </span>
      <input
        type="checkbox"
        role="switch"
        checked={props.checked && !props.disabled}
        disabled={props.disabled}
        onChange={(e) => props.onChange(e.target.checked)}
      />
      <span className="toggle__track" aria-hidden="true" />
    </label>
  )
}

export function ToolToggles({ webSearch, fileSearch, hasFiles, onWebSearch, onFileSearch }: Props) {
  return (
    <section className="side-section" aria-labelledby="tools-heading">
      <h2 id="tools-heading" className="side-heading">Answer from</h2>
      <Toggle
        label="Web search"
        hint="Live results from the web"
        checked={webSearch}
        onChange={onWebSearch}
      />
      <Toggle
        label="My documents"
        hint={hasFiles ? 'Files in the knowledge base' : 'Upload a file to turn this on'}
        checked={fileSearch}
        disabled={!hasFiles}
        onChange={onFileSearch}
      />
    </section>
  )
}
