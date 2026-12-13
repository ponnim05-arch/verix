import { ERR_SIZE, ERR_TYPE, validateFile } from "./files";

const mk = (bytes: number[], name: string, size?: number) => {
  const f = new File([new Uint8Array(bytes)], name);
  if (size) Object.defineProperty(f, "size", { value: size });
  return f;
};
describe("validateFile", () => {
  it("accepts by magic bytes regardless of extension", async () => {
    expect(await validateFile(mk([0x25, 0x50, 0x44, 0x46, 0x2d], "x.bin"))).toEqual({ ok: true, kind: "pdf" });
    expect(await validateFile(mk([0xff, 0xd8, 0xff, 0xe0], "x.png"))).toEqual({ ok: true, kind: "jpeg" });
    expect(await validateFile(mk([0x89, 0x50, 0x4e, 0x47], "x.jpg"))).toEqual({ ok: true, kind: "png" });
  });
  it("rejects wrong content with the copy-table message", async () => {
    expect(await validateFile(mk([1, 2, 3, 4], "evil.pdf"))).toEqual({ ok: false, error: ERR_TYPE });
  });
  it("rejects oversized files", async () => {
    expect(await validateFile(mk([0x25, 0x50, 0x44, 0x46], "big.pdf", 21 * 1024 * 1024))).toEqual({ ok: false, error: ERR_SIZE });
  });
});
