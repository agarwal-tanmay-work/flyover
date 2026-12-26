/** Live checks, on both kinds of server.
 *
 * On a laptop the server keeps every check, and this page asks how far it is. A server in the cloud
 * keeps nothing: it sends progress and result in one long answer, and this tab keeps them.
 */

export interface Job { id: string; state: "waiting" | "running" | "done" | "failed"; step: string; done: number; of: number; message: string }
export interface Question { lat: number; lon: number; date: string | null; name: string }

interface Line extends Partial<Job> { road?: { id: string }; pictures?: Record<string, string | null>; ways?: unknown[] }
interface Kept { job: Job; result?: unknown; hear: Set<() => void>; stop: AbortController }

const kept = new Map<string, Kept>();
const pictures = new Map<string, string>();
const AT_ONCE = 3; // places measured side by side, each by its own copy of the server

/** The address of a road's pictures: a file of the site, or a picture that came with a live result. */
export const picture = (part: "chips" | "strips", id: string) => pictures.get(`${part}/${id}`) ?? `/data/${part}/${id}.webp`;

export interface Server { ok: boolean; stream: boolean }
let asked: Promise<Server> | undefined;
export const server = () =>
  (asked ??= fetch("/api/health").then((r) => (r.ok ? r.json() : Promise.reject(new Error()))).then((h) => ({ ok: h.ok === true, stream: h.stream === true })).catch(() => { asked = undefined; return { ok: false, stream: false }; }));

const post = (path: string, body: unknown, signal?: AbortSignal) => fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal });

async function reason(reply: Response): Promise<Error> {
  const body = await reply.json().catch(() => ({}));
  return new Error(typeof body.detail === "string" ? body.detail : "Please check the places and the dates.");
}

/** Read one long answer line by line. */
async function follow(reply: Response, hear: (line: Line) => void): Promise<Line> {
  const reader = reply.body!.pipeThrough(new TextDecoderStream()).getReader();
  let rest = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) throw new Error("The connection broke off. Please try again.");
    const parts = (rest + value).split("\n\n");
    rest = parts.pop()!;
    for (const part of parts) {
      if (!part.startsWith("data: ")) continue;
      const line = JSON.parse(part.slice(6)) as Line;
      if (line.state === "done" || line.state === "failed") return line;
      hear(line);
    }
  }
}

function blob(base64: string): string {
  const bytes = Uint8Array.from(atob(base64), (c) => c.charCodeAt(0));
  return URL.createObjectURL(new Blob([bytes], { type: "image/webp" }));
}

/** Start a check. Returns its number once the server has accepted it. */
export async function begin(places: Question[], stream: boolean): Promise<string> {
  if (!stream) {
    const reply = await post("/api/checks", { ...places[0], also: places.slice(1) });
    if (!reply.ok) throw await reason(reply);
    return (await reply.json()).id;
  }
  const id = `live-${Math.random().toString(36).slice(2, 12)}`;
  const own: Kept = { job: { id, state: "waiting", step: "", done: 0, of: 1, message: "" }, hear: new Set(), stop: new AbortController() };
  const tell = (change: Partial<Job>) => { own.job = { ...own.job, ...change }; own.hear.forEach((f) => f()); };
  const fail = (error: unknown) => { if (!own.stop.signal.aborted) tell({ state: "failed", message: error instanceof TypeError ? "The connection broke off. Please try again." : (error as Error).message }); };
  const many = places.length > 1;
  const open = async (place: Question) => {
    const reply = await post("/api/stream", { ...place, part: many }, own.stop.signal);
    if (!reply.ok) throw await reason(reply);
    return reply;
  };
  const first = await open(places[0]);
  kept.set(id, own);
  if (!many) {
    follow(first, tell).then((line) => {
      if (line.state === "failed") { tell({ state: "failed", message: line.message }); return; }
      for (const [part, data] of Object.entries(line.pictures ?? {})) if (data) pictures.set(`${part}/${id}`, blob(data));
      own.result = { ...line.road, id };
      tell({ state: "done" });
    }).catch(fail);
    return id;
  }
  const answers: { name: string; ways: unknown[] }[] = [];
  const skipped: { name: string; why: string }[] = [];
  let next = 0;
  let over = 0;
  const worker = async () => {
    while (next < places.length) {
      const i = next++;
      const line = await (i === 0 ? Promise.resolve(first) : open(places[i])).then((reply) => follow(reply, tell)).catch((error: Error) => ({ state: "failed", message: error.message }) as Line);
      if (own.stop.signal.aborted) return;
      if (line.ways) answers[i] = { name: places[i].name || `Place ${i + 1}`, ways: line.ways };
      else skipped.push({ name: places[i].name || `Place ${i + 1}`, why: line.message ?? "" });
      over += 1;
      tell({ state: "running", message: `${over} of ${places.length} places measured` });
    }
  };
  Promise.all(Array.from({ length: Math.min(AT_ONCE, places.length) }, worker)).then(async () => {
    const good = answers.filter(Boolean);
    if (!good.length) throw new Error(`None of the places could be measured. ${skipped.map((s) => `${s.name}: ${s.why}`).join(" ")}`);
    const reply = await post("/api/settle", { places: good }, own.stop.signal);
    if (!reply.ok) throw await reason(reply);
    own.result = { pooled: await reply.json(), skipped };
    tell({ state: "done" });
  }).catch(fail);
  return id;
}

/** Hear about every step of a check until it is over. Returns a function that stops listening. */
export function watch<T>(id: string, news: (job: Job) => void, result: (result: T) => void, problem: (message: string) => void): () => void {
  let live = true;
  const own = kept.get(id);
  if (own) {
    const look = () => {
      news(own.job);
      if (own.job.state === "failed") problem(own.job.message || "The check stopped.");
      if (own.job.state === "done") result(own.result as T);
    };
    own.hear.add(look);
    look();
    return () => { own.hear.delete(look); };
  }
  const ask = async () => {
    try {
      const { stream } = await server();
      if (stream) { problem("A result is only kept in the browser tab that made it. Please run the check again."); return; }
      const reply = await fetch(`/api/checks/${id}`);
      const body = await reply.json();
      if (!live) return;
      if (!reply.ok) { problem(body.detail ?? "This check is not known."); return; }
      news(body);
      if (body.state === "failed") { problem(body.message || "The check stopped."); return; }
      if (body.state === "done") {
        const file = await fetch(`/data/roads/${id}.json`);
        if (!file.ok) throw new Error();
        const road = await file.json();
        if (live) result(road);
        return;
      }
      setTimeout(ask, 900);
    } catch {
      if (live) problem("The FLYOVER server stopped answering. Is it still running?");
    }
  };
  ask();
  return () => { live = false; };
}

export async function stop(id: string): Promise<void> {
  const own = kept.get(id);
  if (own) { own.stop.abort(); kept.delete(id); return; }
  await fetch(`/api/checks/${id}`, { method: "DELETE" }).catch(() => undefined);
}
