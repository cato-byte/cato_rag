// Every call to the service. The types follow src/cato_rag/service/api.py.

export interface Me {
  name: string;
  role: "reader" | "administrator";
  can_ask: boolean;
}

export interface Collection {
  name: string;
  documents: number;
}

export interface Document {
  name: string;
  status: "waiting" | "ready" | "failed";
  error: string | null;
  passages: number;
  updated_at: string;
}

export interface Passage {
  document: string;
  number: number;
  content: string;
  score: number;
}

export interface Answer {
  answer: string | null;
  sources: (Passage & { citation: number })[];
}

export interface Index {
  model: string;
  active: boolean;
  passages: number;
  missing: number;
}

export interface KnownAnswer {
  question: string;
  document: string;
}

export interface Measure {
  model: string;
  active: boolean;
  questions: number;
  recall_at_5: number;
  mean_reciprocal_rank: number;
}

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

// The key stays in this tab only. Behind a sign-in gateway there is no key: the gateway's cookie is
// enough.
const KEY = "cato-rag-key";
export const setKey = (key: string) => sessionStorage.setItem(KEY, key);
export const clearKey = () => sessionStorage.removeItem(KEY);

async function call<Reply>(method: string, path: string, body?: object): Promise<Reply> {
  const headers: Record<string, string> = {};
  const key = sessionStorage.getItem(KEY);
  if (key) headers.Authorization = `Bearer ${key}`;

  const isFile = body instanceof File;
  if (body && !isFile) headers["Content-Type"] = "application/json";
  const content = body && !isFile ? JSON.stringify(body) : body;

  const response = await fetch(`/api${path}`, { method, headers, body: content as BodyInit });
  if (!response.ok) throw new ApiError(response.status, await readError(response));
  return response.status === 204 ? (undefined as Reply) : response.json();
}

async function readError(response: Response) {
  const body = await response.json().catch(() => null);
  return typeof body?.detail === "string" ? body.detail : `Error ${response.status}`;
}

const collection = (name: string) => `/collections/${encodeURIComponent(name)}`;
const document = (inside: string, name: string) =>
  `${collection(inside)}/documents/${name.split("/").map(encodeURIComponent).join("/")}`;

export const api = {
  me: () => call<Me>("GET", "/me"),
  collections: () => call<Collection[]>("GET", "/collections"),

  documents: (inside: string) => call<Document[]>("GET", `${collection(inside)}/documents`),
  addDocument: (inside: string, file: File) =>
    call<{ status: "waiting" | "unchanged" }>("PUT", document(inside, file.name), file),
  deleteDocument: (inside: string, name: string) => call<void>("DELETE", document(inside, name)),

  search: (inside: string, question: string) =>
    call<Passage[]>("POST", `${collection(inside)}/search`, { question }),
  ask: (inside: string, question: string) =>
    call<Answer>("POST", `${collection(inside)}/ask`, { question }),

  models: () => call<string[]>("GET", "/models"),
  indexes: () => call<Index[]>("GET", "/indexes"),
  createIndex: (model: string) => call<Index>("PUT", `/indexes/${model}`),
  activateIndex: (model: string) => call<Index>("POST", `/indexes/${model}/activate`),
  deleteIndex: (model: string) => call<void>("DELETE", `/indexes/${model}`),
  evaluate: (inside: string, questions: KnownAnswer[]) =>
    call<Measure[]>("POST", `${collection(inside)}/evaluation`, { questions }),
};
