interface Props {
  matrix: number[][];
  modelLabel: string;
}

const CLASSES = ["Baja", "Media", "Alta"];

export function ConfusionMatrix({ matrix, modelLabel }: Props) {
  const maxVal = Math.max(...matrix.flat(), 1);

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-bento">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-bold text-slate-900">Matriz de confusión · {modelLabel}</h3>
        <span className="text-[11px] font-medium text-slate-500">Filas: Real · Cols: Predicha</span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-center text-xs">
          <thead>
            <tr>
              <th className="p-2 text-left text-slate-400">Real \ Pred.</th>
              {CLASSES.map((c) => (
                <th key={c} className="p-2 font-semibold text-slate-700">
                  Pred. {c}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {matrix.map((row, rIdx) => (
              <tr key={rIdx} className="border-t border-slate-100">
                <td className="p-2 text-left font-semibold text-slate-700">Real {CLASSES[rIdx]}</td>
                {row.map((val, cIdx) => {
                  const isDiag = rIdx === cIdx;
                  const alpha = 0.12 + (val / maxVal) * 0.45;
                  return (
                    <td key={cIdx} className="p-1.5">
                      <div
                        className={`rounded-lg py-2.5 text-sm font-bold tabular-nums ${
                          isDiag ? "text-emerald-950 ring-1 ring-emerald-300/80" : "text-slate-700"
                        }`}
                        style={{
                          backgroundColor: isDiag
                            ? `rgba(16, 185, 129, ${alpha})`
                            : val > 0
                              ? `rgba(245, 158, 11, ${alpha * 0.65})`
                              : "#F8FAFC",
                        }}
                      >
                        {val}
                      </div>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}