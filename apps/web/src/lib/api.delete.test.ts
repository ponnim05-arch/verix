import { http, HttpResponse } from "msw";
import { api } from "@/lib/api";
import { resetStore } from "@/mocks/data";
import { server } from "@/mocks/node";

beforeEach(() => resetStore());

describe("delete and save against the mock API", () => {
  it("deleting a document removes it everywhere", async () => {
    const before = await api.documents();
    await api.deleteDocument("doc_8f21");
    expect((await api.documents()).length).toBe(before.length - 1);
    await expect(api.result("doc_8f21")).rejects.toMatchObject({ status: 404 });
    await expect(api.recovery("doc_8f21")).rejects.toMatchObject({ status: 404 });
    expect((await api.review()).every((r) => r.document_id !== "doc_8f21")).toBe(true);
  });

  it("deleting an unknown document is a clean 404", async () => {
    await expect(api.deleteDocument("nope")).rejects.toMatchObject({ status: 404, code: "not_found" });
  });

  it("clear all returns how many were removed and leaves an empty library", async () => {
    const n = (await api.documents()).length;
    expect(await api.deleteAll()).toEqual({ deleted: n });
    expect(await api.documents()).toEqual([]);
    expect(await api.deleteAll()).toEqual({ deleted: 0 });
  });

  it("the server's refusal reaches the caller with its message and code", async () => {
    server.use(http.delete("/api/v1/documents/:id", () => HttpResponse.json({ error: { code: "job_in_progress", message: "This document is still being processed." } }, { status: 409 })));
    await expect(api.deleteDocument("doc_8f21")).rejects.toMatchObject({ status: 409, code: "job_in_progress", message: "This document is still being processed." });
  });

  it("history export has the document, its result and its recovery history", async () => {
    const blob = await api.historyBlob("doc_8f21");
    const body = JSON.parse(await blob.text());
    expect(Object.keys(body).sort()).toEqual(["document", "exported_at", "recovery", "result"]);
    expect(body.document.id).toBe("doc_8f21");
    expect(body.document.is_sample).toBe(true);
  });

  it("samples have no original file and say so", async () => {
    await expect(api.originalBlob("doc_8f21")).rejects.toMatchObject({ status: 404 });
  });
});
