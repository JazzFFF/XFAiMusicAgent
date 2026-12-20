type Props = {
  title: string;
  hint: string;
};

export function PlaceholderPage({ title, hint }: Props) {
  return (
    <div className="panel">
      <h1>{title}</h1>
      <p className="sub">{hint}</p>
      <p className="sub">对齐视觉：docs/design/2026-07-17-XFAiMusicAgent/mocks/index.html</p>
    </div>
  );
}
