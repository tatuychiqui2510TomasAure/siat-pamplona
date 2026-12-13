import {
  Activity,
  Cpu,
  ClipboardCheck,
  Database,
  Megaphone,
  FileText,
  LogIn,
  LogOut,
  Map as MapIcon,
  Mountain,
  SlidersHorizontal,
  X,
} from "lucide-react";
import type { Rol } from "../types/api";

export type ViewId = "mapa" | "ficha" | "modelos" | "datos" | "simulador" | "reportar" | "revision";

interface NavItem {
  id: ViewId;
  num: string;
  label: string;
  icon: typeof MapIcon;
  roles: (Rol | "publico")[];
}

const NAV_ITEMS: NavItem[] = [
  { id: "mapa", num: "01", label: "Mapa", icon: MapIcon, roles: ["publico", "admin", "analista", "consulta"] },
  { id: "ficha", num: "02", label: "Ficha de unidad", icon: FileText, roles: ["publico", "admin", "analista", "consulta"] },
  { id: "modelos", num: "03", label: "Modelos", icon: Cpu, roles: ["publico", "admin", "analista", "consulta"] },
  { id: "datos", num: "04", label: "Datos", icon: Database, roles: ["analista"] },
  { id: "simulador", num: "05", label: "Simulador", icon: SlidersHorizontal, roles: ["publico", "admin", "analista", "consulta"] },
  { id: "reportar", num: "06", label: "Reportar evento", icon: Megaphone, roles: ["publico", "admin", "analista", "consulta"] },
  { id: "revision", num: "07", label: "Revisión de reportes", icon: ClipboardCheck, roles: ["analista"] },
];

interface Props {
  activeView: ViewId;
  onSelect: (view: ViewId) => void;
  rol: Rol | null;
  nombre: string | null;
  onLogout: () => void;
  onLogin: () => void;
  openMobile: boolean;
  onCloseMobile: () => void;
}

export function Sidebar({
  activeView,
  onSelect,
  rol,
  nombre,
  onLogout,
  onLogin,
  openMobile,
  onCloseMobile,
}: Props) {
  const allowed = NAV_ITEMS.filter((i) => i.roles.includes(rol ?? "publico"));

  return (
    <>
      {openMobile && (
        <div
          className="fixed inset-0 z-40 bg-black/50 backdrop-blur-sm lg:hidden"
          onClick={onCloseMobile}
        />
      )}
      <aside
        className={`fixed inset-y-0 left-0 z-50 flex w-64 flex-col bg-forest-900 text-white transition-transform duration-200 lg:static lg:translate-x-0 ${
          openMobile ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        {/* Identidad institucional */}
        <div className="flex items-center justify-between border-b border-white/10 px-5 py-5">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-400 to-teal-600 shadow-lg shadow-emerald-950/50">
              <Mountain className="h-5 w-5 text-forest-950" />
            </div>
            <div>
              <h1 className="text-base font-bold tracking-tight text-white">SIAT-Pamplona</h1>
              <p className="text-[10px] font-semibold uppercase tracking-widest text-emerald-300/80">
                Avenidas Torrenciales
              </p>
            </div>
          </div>
          <button
            onClick={onCloseMobile}
            className="rounded-lg p-1 text-slate-400 hover:bg-white/10 hover:text-white lg:hidden"
            aria-label="Cerrar menú"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Navegación principal */}
        <nav className="flex-1 space-y-1.5 px-3 py-5">
          <p className="px-3 pb-2 text-[10px] font-semibold uppercase tracking-widest text-emerald-200/50">
            Módulos del sistema
          </p>
          {allowed.map((item) => {
            const Icon = item.icon;
            const active = activeView === item.id;
            return (
              <button
                key={item.id}
                onClick={() => {
                  onSelect(item.id);
                  onCloseMobile();
                }}
                className={`group flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-medium transition-all ${
                  active
                    ? "bg-white/15 text-white shadow-inner ring-1 ring-white/15"
                    : "text-emerald-100/70 hover:bg-white/5 hover:text-white"
                }`}
              >
                <span
                  className={`flex h-6 w-6 items-center justify-center rounded-md text-[11px] font-bold tabular-nums transition-colors ${
                    active
                      ? "bg-emerald-400 text-forest-950"
                      : "bg-white/5 text-emerald-200/70 group-hover:bg-white/10"
                  }`}
                >
                  {item.num}
                </span>
                <Icon className="h-4 w-4 shrink-0 opacity-90" />
                <span className="truncate">{item.label}</span>
              </button>
            );
          })}
        </nav>

        {/* Estado territorial & Perfil */}
        <div className="space-y-3 border-t border-white/10 p-4">
          <div className="rounded-xl bg-forest-800/80 p-3 ring-1 ring-white/10">
            <div className="flex items-center gap-2 text-xs font-semibold text-emerald-300">
              <Activity className="h-3.5 w-3.5" />
              <span>Monteadentro · EPSG:9377</span>
            </div>
            <p className="mt-1 text-[11px] leading-relaxed text-emerald-100/65">
              Pamplona, Norte de Santander. Datos validados con modelo espacial.
            </p>
          </div>

          {!rol ? (
            <button
              onClick={onLogin}
              className="flex w-full items-center justify-between gap-2 rounded-xl bg-black/20 px-3 py-2.5 text-left transition hover:bg-black/30"
            >
              <div className="min-w-0">
                <p className="truncate text-xs font-semibold text-white">Consulta pública</p>
                <p className="text-[10px] font-medium uppercase tracking-wider text-emerald-300">
                  Iniciar sesión para entrenar
                </p>
              </div>
              <LogIn className="h-4 w-4 text-emerald-100/70" />
            </button>
          ) : (
          <div className="flex items-center justify-between gap-2 rounded-xl bg-black/20 px-3 py-2.5">
            <div className="min-w-0">
              <p className="truncate text-xs font-semibold text-white">{nombre}</p>
              <p className="text-[10px] font-medium uppercase tracking-wider text-emerald-300">
                Rol: {rol}
              </p>
            </div>
            <button
              onClick={onLogout}
              title="Cerrar sesión"
              className="rounded-lg p-1.5 text-emerald-100/60 transition hover:bg-white/10 hover:text-red-300"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
          )}
        </div>
      </aside>
    </>
  );
}