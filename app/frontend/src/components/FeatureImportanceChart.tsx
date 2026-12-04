import type { ImportanciaVariable } from "../types/api";

interface Props {
  items: ImportanciaVariable[];
}

export function FeatureImportanceChart({ items }: Props) {
  const maxVal = Math.max(
    ...items.flatMap((i) => [i.peso_manual, i.shap_medio_normalizado]),
    0.25
  );

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-bento">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-bold text-slate-900">Importancia aprendida vs. peso manual</h3>
          <p className="text-xs text-slate-500">Contraste entre ponderación experta y SHAP global</p>
        </div>
        <div className="flex items-center gap-3 text-[11px] font-semibold">
          <span className="inline-flex items-center gap-1.5 text-emerald-800">
            <span className="h-2.5 w-2.5 rounded-sm bg-emerald-600" /> SHAP medio
          </span>
          <span className="inline-flex items-center gap-1.5 text-slate-600">
            <span className="h-2.5 w-2.5 rounded-sm bg-slate-300" /> Peso manual
          </span>
        </div>
      </div>

      <div className="space-y-3">
        {items.map((item) => (
          <div key={item.variable} className="space-y-1">
            <div className="flex justify-between text-xs">
              <span className="font-medium text-slate-700">{item.etiqueta}</span>
              <span className="tabular-nums text-slate-500">
                SHAP {(item.shap_medio_normalizado * 100).toFixed(0)}% · Manual{" "}
                {(item.peso_manual * 100).toFixed(0)}%
              </span>
            </div>
            <div className="space-y-1">
              <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-emerald-600 transition-all duration-300"
                  style={{ width: `${(item.shap_medio_normalizado / maxVal) * 100}%` }}
                />
              </div>
              <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-slate-400 transition-all duration-300"
                  style={{ width: `${(item.peso_manual / maxVal) * 100}%` }}
                />
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}