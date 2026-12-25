import { useRef } from 'react'

const AUDIO = '.mp3,.m4a,.wav,.flac,.ogg,.oga,.opus,.aac,.wma,.webm,.amr,.aiff,.aif,.mka,audio/*'

export function DropButton({ onFiles }: { onFiles: (files: File[]) => void }) {
  const input = useRef<HTMLInputElement>(null)
  return (
    <>
      <button type="button" className="drop" onClick={() => input.current?.click()}>
        <strong>Thả các file audio vào đây</strong>
        <span>hoặc bấm để chọn nhiều file cùng lúc</span>
      </button>
      <input
        ref={input}
        type="file"
        multiple
        hidden
        accept={AUDIO}
        aria-label="Chọn file audio"
        onChange={(event) => {
          onFiles([...(event.target.files ?? [])])
          // Otherwise choosing the same file again would do nothing.
          event.target.value = ''
        }}
      />
    </>
  )
}
