interface Props { message?: string }

export default function LoadingState({ message = 'Loading…' }: Props) {
  return (
    <div className="loading-wrap">
      <div className="spinner" />
      <span>{message}</span>
    </div>
  )
}
