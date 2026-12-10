import { useState, type FormEvent } from "react";
import { ArrowRight, Lock, Mail, Mountain, ShieldCheck } from "lucide-react";
import { login } from "../api/client";
import type { TokenOut } from "../types/api";

interface Props {
  onSuccess: (token: TokenOut) => void;
  onCancel?: () => void;
}

export function LoginPage({ onSuccess, onCancel }: Props) {
  const [correo, setCorreo] = useState("analista@siat.local");
  const [clave, setClave] = useState("analista123");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const token = await login({ correo, clave });
      onSuccess(token);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo iniciar sesión.");
    } finally {
      setLoading(false);
    }
  };

  const quickLogin = (email: string, pass:string) => {
    setCorreo(email);
    setClave(pass);
  };

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden bg-forest-950 px-4 py-12">
      {/* Resplandor ambiental */}
      <div className="pointer-events-none absolute -left-32 -top-32 h-96 w-96 rounded-full bg-emerald-500/20 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-32 -right-32 h-96 w-96 rounded-full bg-teal-500/15 blur-3xl" />

      <div className="relative grid w-full max-w-4xl overflow-hidden rounded-3xl border border-white/10 bg-white/5 shadow-2xl backdrop-blur-xl md:grid-cols-2">
        {/* Panel informativo */}
        <div className="flex flex-col justify-between bg-gradient-to-br from-forest-900 to-forest-950 p-8 text-white">
          <div>
            <div className="inline-flex items-center gap-2.5 rounded-full border border-emerald-400/25 bg-emerald-400/10 px-3 py-1 text-xs font-semibold text-emerald-300">
              <Mountain className="h-3.5 w-3.5" />
              Subcuenca Monteadentro · Pamplona
            </div>
            <h1 className="mt-5 text-3xl font-extrabold tracking-tight">SIAT-Pamplona</h1>
            <p className="mt-3 text-sm leading-relaxed text-emerald-100/75">
              Sistema inteligente basado en aprendizaje automático y explicabilidad SHAP para
              estimar la susceptibilidad a avenidas torrenciales en microcuencas de alta montaña.
            </p>
          </div>

          <div className="mt-8 space-y-2.5 rounded-2xl border border-white/10 bg-white/5 p-4 text-xs text-emerald-100/80">
            <div className="flex items-center gap-2 font-semibold text-emerald-300">
              <ShieldCheck className="h-4 w-4" />
              Acceso rápido por rol (entorno de pruebas)
            </div>
            <div className="flex flex-wrap gap-2 pt-1">
              <button
                type="button"
                onClick={() => quickLogin("analista@siat.local", "analista123")}
                className="rounded-lg bg-white/10 px-2.5 py-1.5 font-medium hover:bg-emerald-500/25"
              >
              Analista (analista123)
              </button>
              <button
              type="button"
              onClick={() => quickLogin("consulta@siat.local", "consulta123")}
              className="rounded-lg bg-white/10 px-2.5 py-1.5 font-medium hover:bg-emerald-500/25"
              >
              Consulta (consulta123)
              </button>
              <button
              type="button"
              onClick={() => quickLogin("admin@siat.local", "admin123")}
              className="rounded-lg bg-white/10 px-2.5 py-1.5 font-medium hover:bg-emerald-500/25"
              >
              Admin (admin123)
              </button>
            </div>
          </div>
        </div>

        {/* Formulario de acceso */}
        <div className="bg-white p-8 sm:p-10">
          <h2 className="text-xl font-extrabold text-slate-900">Iniciar sesión</h2>
          <p className="mt-1 text-xs text-slate-500">
            Autenticación JWT conectada al servicio <code className="font-mono">/api/auth/login</code>
          </p>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Correo institucional
              </label>
              <div className="relative mt-1.5">
                <Mail className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400" />
                <input
                  type="email"
                  required
                  minLength={3}
                  value={correo}
                  onChange={(e) => setCorreo(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2.5 pl-10 pr-3 text-sm text-slate-900 outline-none transition focus:border-emerald-600 focus:bg-white focus:ring-2 focus:ring-emerald-500/20"
                  placeholder="usuario@pamplona.gov.co"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Contraseña</label>
              <div className="relative mt-1.5">
                <Lock className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400" />
                <input
                  type="password"
                  required
                  minLength={1}
                  value={clave}
                  onChange={(e) => setClave(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2.5 pl-10 pr-3 text-sm text-slate-900 outline-none transition focus:border-emerald-600 focus:bg-white focus:ring-2 focus:ring-emerald-500/20"
                  placeholder="••••••••"
                />
              </div>
            </div>

            {error && (
              <p className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs font-medium text-red-700">
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={loading}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-forest-900 px-4 py-3 text-sm font-bold text-white shadow-lg shadow-forest-900/20 transition hover:bg-forest-800 disabled:opacity-60"
            >
              {loading ? "Validando credenciales..." : "Ingresar al sistema"}
              <ArrowRight className="h-4 w-4" />
            </button>
            {onCancel && (
              <button
                type="button"
                onClick={onCancel}
                className="w-full rounded-xl px-4 py-2 text-xs font-semibold text-slate-500 transition hover:bg-slate-100 hover:text-slate-700"
              >
                Volver a la consulta pública
              </button>
            )}
          </form>
        </div>
      </div>
    </div>
  );
}