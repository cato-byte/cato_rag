import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { App } from "./App";

const PASSAGE = { document: "bakery.txt", number: 1, content: "Warm bread", score: 0.9 };
const INDEX = { model: "first", active: true, passages: 3, missing: 0 };

let replies: Record<string, unknown>;
let requests: { method: string; path: string; key: string | null }[];

beforeEach(() => {
  sessionStorage.clear();
  localStorage.clear();
  requests = [];
  replies = {
    "GET /me": { name: "Ada", role: "administrator", can_ask: true },
    "GET /collections": [{ name: "documents", documents: 1 }],
    "GET /collections/documents/documents": [
      { name: "bakery.txt", status: "ready", error: null, passages: 1, updated_at: "2026-12-17" },
    ],
    "POST /collections/documents/search": [PASSAGE],
    "POST /collections/documents/ask": {
      answer: "In the morning [1].",
      sources: [{ ...PASSAGE, citation: 1 }],
    },
    "GET /models": ["first", "second"],
    "GET /indexes": [INDEX, { ...INDEX, model: "second", active: false, missing: 2 }],
  };
  vi.stubGlobal("fetch", async (url: string, options: RequestInit) => {
    const path = url.replace("/api", "");
    const key = new Headers(options.headers).get("Authorization");
    requests.push({ method: options.method!, path, key });
    const reply = replies[`${options.method} ${path}`];
    return reply instanceof Response ? reply.clone() : Response.json(reply);
  });
});

afterEach(cleanup);

test("asks for a key only when the service does not know the person", async () => {
  const known = replies["GET /me"];
  replies["GET /me"] = Response.json({ detail: "Send a key" }, { status: 401 });
  render(<App />);
  await userEvent.type(await screen.findByLabelText("Key"), "my-key");
  replies["GET /me"] = known;
  await userEvent.click(screen.getByText("Open"));

  await screen.findByText("Ada");
  expect(requests.at(-1)!.key).toBe("Bearer my-key");
});

test("shows the passages of a search", async () => {
  render(<App />);
  await userEvent.type(await screen.findByLabelText("Question"), "bread{Enter}");
  await screen.findByText("Warm bread");
  expect(screen.getByText("bakery.txt")).toBeTruthy();
});

test("shows an answer with its sources", async () => {
  render(<App />);
  await userEvent.type(await screen.findByLabelText("Question"), "When?");
  await userEvent.click(screen.getByText("Answer"));
  await screen.findByText("In the morning [1].");
  expect(screen.getByText("Sources")).toBeTruthy();
});

test("shows the error of the service", async () => {
  replies["POST /collections/documents/search"] = Response.json(
    { detail: "Something broke" },
    { status: 500 },
  );
  render(<App />);
  await userEvent.type(await screen.findByLabelText("Question"), "bread{Enter}");
  expect((await screen.findByRole("alert")).textContent).toBe("Something broke");
});

test("a reader cannot change anything", async () => {
  replies["GET /me"] = { name: "Bob", role: "reader", can_ask: false };
  render(<App />);
  await userEvent.click(await screen.findByText("Documents"));
  await screen.findByText("bakery.txt");
  expect(screen.queryByText("Add documents")).toBeNull();
  expect(screen.queryByText("Delete")).toBeNull();
});

test("an incomplete index cannot be activated", async () => {
  render(<App />);
  await userEvent.click(await screen.findByText("Models"));
  const button = await screen.findByText<HTMLButtonElement>("Activate");
  expect(button.disabled).toBe(true);
});
