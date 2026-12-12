interface Props {
  message: string
}

export function SetupBanner({ message }: Props) {
  return (
    <div className="setup-banner" role="alert">
      {message}
    </div>
  )
}
