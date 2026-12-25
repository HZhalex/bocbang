import type { ModelState } from '../../domain/types'
import { MODEL_FAILURE, size } from '../../domain/words'

export function Welcome() {
  return (
    <div className="welcome">
      <h2>
        <span>Đưa file ghi âm tiếng Anh vào,</span> <span>nhận lại văn bản</span>
      </h2>
      <p>
        Kéo thả bao nhiêu file cũng được, vào bất cứ đâu trong cửa sổ này. Máy tự làm lần lượt từng
        file, bạn cứ để đó và làm việc khác.
      </p>
      <p>Nhận MP3, M4A, WAV, FLAC, OGG, AAC, WMA. Mọi thứ nằm trong máy bạn, không gửi đi đâu.</p>
    </div>
  )
}

export function ModelSetup({ model, onRetry }: { model: ModelState; onRetry: () => void }) {
  if (model.phase === 'ready') return null
  const failed = model.phase === 'failed'
  return (
    <section className="setup" aria-label="Chuẩn bị lần đầu">
      <div>
        <h3>{failed ? 'Chưa tải xong bộ nhận giọng nói' : 'Đang tải bộ nhận giọng nói'}</h3>
        <p role={failed ? 'alert' : undefined}>
          {failed
            ? MODEL_FAILURE[model.failure ?? 'unknown']
            : model.phase === 'verifying'
              ? 'Đã tải xong, đang kiểm tra lại.'
              : 'Chỉ tải một lần này, sau đó dùng không cần mạng. Bạn có thể thêm file ngay bây giờ.'}
        </p>
      </div>
      <div className="setup-side">
        <progress
          max={model.totalBytes}
          value={model.phase === 'verifying' ? model.totalBytes : model.receivedBytes}
          aria-label="Tiến độ tải"
        />
        <span>
          {size(model.receivedBytes)} trong {size(model.totalBytes)}
        </span>
        {failed && (
          <button type="button" className="button go" onClick={onRetry}>
            Tải tiếp
          </button>
        )}
      </div>
    </section>
  )
}
