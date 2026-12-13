import { bboxToRect, pointInBbox } from "./bbox";
import { formatMoney, formatNumber, formatDate, parseIndianDate, groupIndian, safeFilename, displayValue } from "./format";

describe("Indian number formatting", () => {
  it("groups lakh and crore", () => {
    expect(groupIndian("125000")).toBe("1,25,000");
    expect(formatMoney(125000)).toBe("₹1,25,000.00");
    expect(formatNumber("12345678.5")).toBe("1,23,45,678.50");
    expect(formatNumber(999)).toBe("999.00");
  });
  it("uses western grouping for other currencies", () => {
    expect(formatMoney(1234567.5, "USD")).toBe("$1,234,567.50");
  });
  it("handles negatives and strings with separators", () => {
    expect(formatNumber("-2,500")).toBe("-2,500.00");
  });
});

describe("dates", () => {
  it("formats as 13 Dec 2026", () => expect(formatDate("2026-12-13T08:12:00Z")).toBe("13 Dec 2026"));
  it("parses DD/MM/YYYY and rejects impossible dates", () => {
    expect(parseIndianDate("14/03/2026")).toBe("2026-03-14");
    expect(parseIndianDate("31/02/2026")).toBeNull();
    expect(parseIndianDate("nope")).toBeNull();
  });
});

describe("bbox maths", () => {
  it("converts normalised boxes to pixels", () => {
    expect(bboxToRect([0.1, 0.2, 0.5, 0.4], 1000, 2000)).toEqual({ x: 100, y: 400, width: 400, height: 400 });
  });
  it("scales with zoom", () => {
    expect(bboxToRect([0.5, 0.5, 1, 1], 400, 800)).toEqual({ x: 200, y: 400, width: 200, height: 400 });
  });
  it("hit tests points", () => {
    expect(pointInBbox(0.3, 0.3, [0.1, 0.2, 0.5, 0.4])).toBe(true);
    expect(pointInBbox(0.6, 0.3, [0.1, 0.2, 0.5, 0.4])).toBe(false);
  });
});

it("sanitises filenames", () => expect(safeFilename("../a\\b\u0001.pdf")).toBe(".._a_b_.pdf"));

describe("displayValue never assumes a currency", () => {
  it("shows the extracted text when no currency was printed", () => {
    expect(displayValue("9,000.00", { amount: "9000.00", currency: null }, true)).toBe("9,000.00");
  });
  it("formats with the symbol when the currency is known", () => {
    expect(displayValue("9,000.00", { amount: "9000.00", currency: "INR" }, true)).toBe("₹9,000.00");
  });
  it("reports missing values as not found", () => {
    expect(displayValue(null, null)).toBe("Not found in document");
  });
});
