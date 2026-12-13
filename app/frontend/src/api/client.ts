// frontend/src/api/client.ts
import type {
  ActivacionOut,
  CargaIniciada,
  CargaOut,
  ClustersOut,
  ColeccionEventos,
  ColeccionUnidades,
  EntrenamientoIn,
  EntrenamientoOut,
  FichaUnidad,
  ImportanciaVariable,
  ImportacionAmbee,
  ListaReportes,
  LoginIn,
  ReentrenamientoOut,
  ReporteCiudadano,
  ReporteCiudadanoIn,
  MonitoreoOut,
  ParametrosAlerta,
  SimulacionLluviaOut,
  ModeloOut,
  SeriePrecipitacion,
  SimulacionIn,
  SimulacionOut,
  TipoCarga,
  TipoReporte,
  TokenOut,
} from "../types/api";
import {
  MOCK_CLUSTERS,
  MOCK_EVENTOS,
  MOCK_FICHAS,
  MOCK_IMPORTANCIA,
  MOCK_MODELOS,
  MOCK_SERIE_LLUVIA,
  MOCK_UNIDADES,
} from "./mockData";

const API_BASE = import.meta.env.VITE_API_URL ?? "/api";
const ALLOW_FALLBACK = import.meta.env.VITE_ALLOW_MOCK_FALLBACK !== "false";
const TOKEN_KEY = "siat_pamplona_token";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function getStoredToken(): TokenOut | null {
  try {
    const raw = localStorage.getItem(TOKEN_KEY);
    return raw ? (JSON.parse(raw) as TokenOut) : null;
  } catch {
    return null;
  }
}

export function setStoredToken(token: TokenOut | null) {
  if (!token) localStorage.removeItem(TOKEN_KEY);
  else localStorage.setItem(TOKEN_KEY, JSON.stringify(token));
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const session = getStoredToken();
  const headers = new Headers(init.headers);
  if (!(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (session?.access_token) {
    headers.set("Authorization", `Bearer ${session.access_token}`);
  }

  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      if (body?.detail) {
        detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
      }
    } catch {
      // sin JSON
    }
    if (res.status === 401 && path !== "/auth/login") {
      setStoredToken(null);
    }
    throw new ApiError(res.status, detail);
  }
  return (await res.json()) as T;
}

function shouldFallback(err: unknown): boolean {
  return ALLOW_FALLBACK && !(err instanceof ApiError);
}

// --- Auth ---
export async function login(payload: LoginIn): Promise<TokenOut> {
  const token = await request<TokenOut>("/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  setStoredToken(token);
  return token;
}

// --- Unidades y Eventos ---
export async function getUnidades(): Promise<ColeccionUnidades> {
  try {
    return await request<ColeccionUnidades>("/unidades");
  } catch (err) {
    if (!shouldFallback(err)) throw err;
    return MOCK_UNIDADES;
  }
}

export async function getEventos(): Promise<ColeccionEventos> {
  try {
    return await request<ColeccionEventos>("/eventos");
  } catch (err) {
    if (!shouldFallback(err)) throw err;
    return MOCK_EVENTOS;
  }
}

export async function getFichaUnidad(id: number): Promise<FichaUnidad> {
  try {
    return await request<FichaUnidad>(`/unidades/${id}`);
  } catch (err) {
    if (!shouldFallback(err)) throw err;
    return MOCK_FICHAS[id] ?? MOCK_FICHAS[2];
  }
}

// --- Modelos (consulta pública; entrenar y activar piden analista) ---
export async function getModelos(): Promise<ModeloOut[]> {
  try {
    return await request<ModeloOut[]>("/modelos");
  } catch (err) {
    if (!shouldFallback(err)) throw err;
    return MOCK_MODELOS;
  }
}

export async function getImportanciaVariables(idModelo: number): Promise<ImportanciaVariable[]> {
  try {
    return await request<ImportanciaVariable[]>(`/modelos/${idModelo}/importancia`);
  } catch (err) {
    if (!shouldFallback(err)) throw err;
    return MOCK_IMPORTANCIA;
  }
}

export async function entrenarModelos(payload: EntrenamientoIn): Promise<EntrenamientoOut> {
  return await request<EntrenamientoOut>("/modelos/entrenar", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function activarModelo(id: number): Promise<ActivacionOut> {
  return await request<ActivacionOut>(`/modelos/${id}/activar`, { method: "PUT" });
}

// --- Carga y validación con polling (SOLO_ANALISTA) ---
export async function subirArchivo(tipo: TipoCarga, file: File): Promise<CargaIniciada> {
  const fd = new FormData();
  fd.append("tipo", tipo);
  fd.append("archivo", file);
  return await request<CargaIniciada>("/datos/carga", { method: "POST", body: fd });
}

export async function getEstadoCarga(id: number): Promise<CargaOut> {
  return await request<CargaOut>(`/datos/carga/${id}`);
}

export async function esperarValidacionCarga(
  idTarea: number,
  onUpdate?: (carga: CargaOut) => void
): Promise<CargaOut> {
  for (let intento = 0; intento < 20; intento++) {
    const estado = await getEstadoCarga(idTarea);
    onUpdate?.(estado);
    if (estado.estado === "completada" || estado.estado === "con_errores") {
      return estado;
    }
    await new Promise((r) => setTimeout(r, 700));
  }
  return await getEstadoCarga(idTarea);
}

// --- Simulación (pública) ---
export async function simularEscenario(payload: SimulacionIn): Promise<SimulacionOut> {
  return await request<SimulacionOut>("/prediccion/simular", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

// --- Alerta por lluvia (público) ---
export async function getParametrosAlerta(): Promise<ParametrosAlerta> {
  return await request<ParametrosAlerta>("/alerta/parametros");
}

export async function simularLluvia(payload: {
  lluvia_24h_mm: number;
  lluvia_30d_mm: number;
  clase_susceptibilidad?: string | null;
}): Promise<SimulacionLluviaOut> {
  return await request<SimulacionLluviaOut>("/alerta/simular", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function getMonitoreo(forzar = false): Promise<MonitoreoOut> {
  return await request<MonitoreoOut>(`/alerta/monitoreo${forzar ? "?forzar=true" : ""}`);
}

// --- Reportes ciudadanos ---
export async function enviarReporteCiudadano(payload: ReporteCiudadanoIn): Promise<ReporteCiudadano> {
  return await request<ReporteCiudadano>("/reportes-ciudadanos", { method: "POST", body: JSON.stringify(payload) });
}

export async function getReportesCiudadanos(estado?: string): Promise<ListaReportes> {
  return await request<ListaReportes>(`/reportes-ciudadanos${estado ? `?estado=${estado}` : ""}`);
}

export async function revisarReporte(id: number, aprobar: boolean, nota?: string): Promise<ReporteCiudadano> {
  return await request<ReporteCiudadano>(`/reportes-ciudadanos/${id}/${aprobar ? "aprobar" : "rechazar"}`, {
    method: "POST",
    body: JSON.stringify({ nota: nota || null }),
  });
}

export async function importarAmbee(): Promise<ImportacionAmbee> {
  return await request<ImportacionAmbee>("/reportes-ciudadanos/importar-ambee", { method: "POST" });
}

export async function reentrenarConReportes(): Promise<ReentrenamientoOut> {
  return await request<ReentrenamientoOut>("/reportes-ciudadanos/reentrenar", { method: "POST" });
}

// --- Asistente (público) ---
export async function preguntarAsistente(payload: {
  pregunta: string;
  id_unidad: number | null;
  historial: Array<{ rol: "usuario" | "asistente"; texto: string }>;
}): Promise<{ respuesta: string; herramientas_usadas: string[] }> {
  return await request("/asistente", { method: "POST", body: JSON.stringify(payload) });
}

// --- Agrupamiento (público) ---
export async function getClusters(): Promise<ClustersOut> {
  try {
    return await request<ClustersOut>("/clusters");
  } catch (err) {
    if (!shouldFallback(err)) throw err;
    return MOCK_CLUSTERS;
  }
}

// --- Series de tiempo (público) ---
export async function getSeriePrecipitacion(codigo = "16015020"): Promise<SeriePrecipitacion> {
  try {
    return await request<SeriePrecipitacion>(`/estaciones/${codigo}/precipitacion?agregacion=mensual`);
  } catch (err) {
    if (!shouldFallback(err)) throw err;
    return MOCK_SERIE_LLUVIA;
  }
}

// --- Reportes (públicos) ---
export async function descargarReporte(tipo: TipoReporte, _idUnidad?: number) {
  const session = getStoredToken();
  const res = await fetch(`${API_BASE}/reportes/${tipo}`, {
    headers: session?.access_token ? { Authorization: `Bearer ${session.access_token}` } : {},
  });

  if (res.status === 501 && tipo === "pdf") {
    // El backend aún retorna 501 para PDF; abrimos impresión del navegador como alternativa
    window.print();
    return;
  }

  if (!res.ok) {
    throw new ApiError(res.status, `No se pudo generar el reporte (${res.status})`);
  }

  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `siat-pamplona.${tipo}`;
  a.click();
  URL.revokeObjectURL(url);
}