import { useRef, useState } from 'react'

interface Props {
  onFile: (file: File) => void
  disabled?: boolean
}

const ACCEPTED = '.pdf,.png,.jpg,.jpeg,.csv'
const TYPES = ['PDF', 'PNG', 'JPG', 'JPEG', 'CSV']

export default function UploadBox({ onFile, disabled }: Props) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [drag, setDrag] = useState(false)

  const handle = (file: File | null | undefined) => {
    if (file && !disabled) onFile(file)
  }

  return (
    <div
      className={`upload-zone${drag ? ' drag-over' : ''}`}
      onClick={() => !disabled && inputRef.current?.click()}
      onDragOver={e => { e.preventDefault(); setDrag(true) }}
      onDragLeave={() => setDrag(false)}
      onDrop={e => { e.preventDefault(); setDrag(false); handle(e.dataTransfer.files[0]) }}
    >
      <div className="upload-zone-icon">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
          <path strokeLinecap="round" strokeLinejoin="round"
            d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
        </svg>
      </div>
      <div className="upload-zone-title">
        {drag ? 'Drop to upload' : 'Drop invoice here or click to browse'}
      </div>
      <div className="upload-zone-sub">Max 10 MB per file</div>
      <div className="upload-types">
        {TYPES.map(t => <span key={t} className="upload-type-tag">{t}</span>)}
      </div>
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPTED}
        style={{ display: 'none' }}
        onChange={e => handle(e.target.files?.[0])}
        disabled={disabled}
      />
    </div>
  )
}
