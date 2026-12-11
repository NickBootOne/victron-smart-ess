import { describe, expect, it } from "vitest";
import { chartHeight, slotIndexAt } from "../src/chart";

describe("chart sizing", () => {
  it("grows with the available width, within limits", () => {
    expect(chartHeight(340)).toBe(170);
    expect(chartHeight(600)).toBe(252);
    expect(chartHeight(1400)).toBe(320);
  });

  it("maps a position to the quarter under it", () => {
    // 96 quarters, 4 px each, after a 34 px axis: width 34 + 384 + 4
    const width = 422;
    expect(slotIndexAt(0, width, 96)).toBe(0);
    expect(slotIndexAt(34 + 4 * 10 + 1, width, 96)).toBe(10);
    expect(slotIndexAt(width + 50, width, 96)).toBe(95);
  });
});
