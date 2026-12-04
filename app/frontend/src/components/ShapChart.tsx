import type { ExplicacionShap } from "../types/api";

interface Props {
  shap: ExplicacionShap;
}

export function ShapChart({ shap }: Props) {
  const maxAbs = Math.max(...shap.contribuciones.map((c) => Math.abs(c.shap)), 0.05);

  return (
    <div className="space-y-2.5">
      <p className="text-xs text-slate-500">
        Aporte de cada variable a la probabilidad de clase{" "}
        <span className="font-semibold text-slate-800">{shap.clase_explicada}</span>. A la derecha
        (rojo) aumenta la susceptibilidad; a la izquierda (verde) la reduce.
      </p>

      <div className="space-y-2 pt-1">
        {shap.contribuciones.map((item) => {
          const pct = Math.min(100, (Math.abs(item.shap) / maxAbs) * 100);
          const isPositive = item.shap >= 0;

          return (
            <div key={item.variable} className="grid grid-cols-12 items-center gap-2 text-xs">
              <div className="col-span-5 truncate font-medium text-slate-700" title={item.etiqueta}>
                {item.etiqueta}
              </div>

              {/* Barra divergente centrada */}
              <div className="col-span-5 flex h-5 items-center">
                <div className="flex h-full w-1/2 justify-end border-r border-slate-300 pr-0.5">
                  {!isPositive && (
                    <div
                      className="my-auto h-3.5 rounded-l-sm bg-emerald-500 transition-all duration-300"
                      style={{ width: `${pct}%` }}
                    />
                  )}
                </div>
                <div className="flex h-full w-1/2 justify-start pl-0.5">
                  {isPositive && (
                    <div
                      className="my-auto h-3.5 rounded-r-sm bg-red-500 transition-all duration-300"
                      style={{ width: `${pct}%` }}
                    />
                  )}
                </div>
              </div>

              <div
                className={`col-span-2 text-right font-bold tabular-nums ${
                  isPositive ? "text-red-600" : "text-emerald-600"
                }`}
              >
                {isPositive ? `+${item.shap.toFixed(2)}` : item.shap.toFixed(2)}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}