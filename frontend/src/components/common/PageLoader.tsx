export function PageLoader() {
  return (
    <div
      role="status"
      aria-label="Loading workspace"
      className="flex min-h-64 items-center justify-center p-8"
    >
      <div className="flex items-center gap-3 text-xs font-medium text-ink-secondary">
        <span className="h-4 w-4 animate-spin rounded-full border-2 border-navy border-t-transparent" />
        <span>Loading RuralFreight module...</span>
      </div>
    </div>
  );
}
