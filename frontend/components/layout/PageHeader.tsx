export function PageHeader({ title, description, children }: { title: string; description?: string; children?: React.ReactNode }) {
  return <header className="mb-5 flex flex-wrap items-end justify-between gap-3"><div><h1 className="text-2xl font-semibold">{title}</h1>{description && <p className="text-mute">{description}</p>}</div>{children}</header>;
}
