import { useEffect, useRef, useState } from "react";
import { Bot, Send, X } from "lucide-react";
import { preguntarAsistente } from "../api/client";

interface Mensaje {
  rol: "usuario" | "asistente";
  texto: string;
  herramientas?: string[];
}

const SUGERENCIAS = [
  "¿Por qué esta unidad tiene ese riesgo?",
  "¿Cuáles son las 5 unidades más peligrosas?",
  "¿Qué tan confiable es el modelo?",
  "¿Cómo está la alerta por lluvia hoy?",
];

// Markdown mínimo: **negrita**, títulos ### y viñetas, sin HTML del modelo.
function Texto({ texto }: { texto: string }) {
  return (
    <div className="space-y-1">
      {texto.split("\n").map((linea, i) => {
        const limpia = linea.replace(/^#{1,4}\s*/, "").replace(/^\s*[*-]\s+/, "• ");
        if (!limpia.trim() || /^-{3,}$/.test(limpia.trim())) return null;
        const partes = limpia.split(/\*\*(.+?)\*\*/g);
        return (
          <p key={i} className={linea.startsWith("#") ? "pt-1 font-bold" : ""}>
            {partes.map((p, j) => (j % 2 ? <b key={j}>{p}</b> : <span key={j}>{p.replace(/\*/g, "")}</span>))}
          </p>
        );
      })}
    </div>
  );
}

export function Asistente({ idUnidad }: { idUnidad: number | null }) {
  const [abierto, setAbierto] = useState(false);
  const [mensajes, setMensajes] = useState<Mensaje[]>([]);
  const [entrada, setEntrada] = useState("");
  const [pensando, setPensando] = useState(false);
  const fondo = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    fondo.current?.scrollIntoView({ behavior: "smooth" });
  }, [mensajes, pensando]);

  const enviar = async (texto: string) => {
    const pregunta = texto.trim();
    if (!pregunta || pensando) return;
    const historial = mensajes.map(({ rol, texto: t }) => ({ rol, texto: t }));
    setMensajes((m) => [...m, { rol: "usuario", texto: pregunta }]);
    setEntrada("");
    setPensando(true);
    try {
      const r = await preguntarAsistente({ pregunta, id_unidad: idUnidad, historial });
      setMensajes((m) => [...m, { rol: "asistente", texto: r.respuesta, herramientas: r.herramientas_usadas }]);
    } catch (e) {
      setMensajes((m) => [...m, { rol: "asistente", texto: `No pude responder: ${(e as Error).message}` }]);
    } finally {
      setPensando(false);
    }
  };

  if (!abierto) {
    return (
      <button
        onClick={() => setAbierto(true)}
        className="fixed bottom-5 right-5 z-40 inline-flex items-center gap-2 rounded-full bg-emerald-700 px-4 py-3 text-sm font-semibold text-white shadow-lg hover:bg-emerald-800"
      >
        <Bot className="h-5 w-5" />
        Pregúntale al SIAT
      </button>
    );
  }

  return (
    <div className="fixed bottom-5 right-5 z-40 flex h-[560px] w-[380px] max-w-[calc(100vw-2.5rem)] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl">
      <div className="flex items-center justify-between bg-emerald-800 px-4 py-3 text-white">
        <div>
          <p className="text-sm font-bold">Asistente SIAT</p>
          <p className="text-[10px] text-emerald-100">Gemini · responde con los datos del sistema</p>
        </div>
        <button onClick={() => setAbierto(false)} className="rounded-lg p-1 hover:bg-emerald-700" title="Cerrar">
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="flex-1 space-y-3 overflow-y-auto p-4 text-sm">
        {mensajes.length === 0 && (
          <div className="space-y-2">
            <p className="text-xs text-slate-500">
              Pregunta sobre el riesgo de una unidad, el modelo o la lluvia. Si tienes una unidad abierta, puedes decir
              "esta unidad".
            </p>
            {SUGERENCIAS.map((s) => (
              <button
                key={s}
                onClick={() => enviar(s)}
                className="block w-full rounded-xl border border-slate-200 px-3 py-2 text-left text-xs text-slate-700 hover:bg-slate-50"
              >
                {s}
              </button>
            ))}
          </div>
        )}
        {mensajes.map((m, i) => (
          <div key={i} className={m.rol === "usuario" ? "flex justify-end" : ""}>
            <div
              className={`max-w-[90%] rounded-2xl px-3 py-2 text-[13px] leading-relaxed ${
                m.rol === "usuario" ? "bg-emerald-700 text-white" : "bg-slate-100 text-slate-800"
              }`}
            >
              {m.rol === "usuario" ? m.texto : <Texto texto={m.texto} />}
              {!!m.herramientas?.length && (
                <p className="mt-1.5 text-[10px] text-slate-400">Consultó: {m.herramientas.join(", ")}</p>
              )}
            </div>
          </div>
        ))}
        {pensando && <p className="text-xs text-slate-400">Consultando los datos…</p>}
        <div ref={fondo} />
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          enviar(entrada);
        }}
        className="flex gap-2 border-t border-slate-200 p-3"
      >
        <input
          value={entrada}
          onChange={(e) => setEntrada(e.target.value)}
          maxLength={1000}
          placeholder="Escribe tu pregunta"
          className="flex-1 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm outline-none focus:border-emerald-600"
        />
        <button
          type="submit"
          disabled={pensando || !entrada.trim()}
          className="rounded-xl bg-emerald-700 p-2 text-white hover:bg-emerald-800 disabled:opacity-40"
        >
          <Send className="h-4 w-4" />
        </button>
      </form>
      <p className="px-3 pb-2 text-[9px] text-slate-400">
        Herramienta académica, no es una alerta oficial. En una emergencia llama al 123.
      </p>
    </div>
  );
}
