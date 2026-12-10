import type { Dataset } from '../types/api';

interface DatasetSelectorProps {
  datasets: Dataset[];
  selectedId: number | null;
  onChange: (id: number) => void;
}

export function DatasetSelector({ datasets, selectedId, onChange }: DatasetSelectorProps) {
  if (datasets.length === 0) {
    return (
      <span className="text-xs text-amber-600 dark:text-amber-400">
        No datasets uploaded yet
      </span>
    );
  }

  return (
    <select
      aria-label="Select dataset"
      value={selectedId ?? ''}
      onChange={(e) => onChange(Number(e.target.value))}
      className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-800 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
    >
      {datasets.map((ds) => (
        <option key={ds.id} value={ds.id}>
          {ds.name} ({ds.row_count ?? 0} rows)
        </option>
      ))}
    </select>
  );
}
