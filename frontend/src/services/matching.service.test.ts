import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@/services/api";
import { matchingService } from "@/services/matching.service";

vi.mock("@/services/api", () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
  },
}));

describe("matchingService", () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it("runMatch posts to /matches/run", async () => {
    const run = { id: "run-1", status: "COMPLETED", eligible_count: 2 };
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: run });
    const result = await matchingService.runMatch({
      perspective: "BUYER",
      demand_listing_id: "demand-1",
    });
    expect(apiClient.post).toHaveBeenCalledTimes(1);
    expect(apiClient.post).toHaveBeenCalledWith("/matches/run", {
      perspective: "BUYER",
      demand_listing_id: "demand-1",
    });
    expect(result).toEqual(run);
  });

  it("listRuns passes query params", async () => {
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: [] });
    await matchingService.listRuns({ status: "COMPLETED", limit: 10 });
    expect(apiClient.get).toHaveBeenCalledWith("/matches/runs", {
      params: { status: "COMPLETED", limit: 10 },
    });
  });

  it("getRun uses the run id path", async () => {
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: { id: "r" } });
    await matchingService.getRun("r");
    expect(apiClient.get).toHaveBeenCalledWith("/matches/runs/r");
  });

  it("invalidateRun posts reason", async () => {
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: {} });
    await matchingService.invalidateRun("r", "stale");
    expect(apiClient.post).toHaveBeenCalledWith("/matches/runs/r/invalidate", {
      reason: "stale",
    });
  });

  it("reEvaluationCheck gets /matches/re-evaluation-check", async () => {
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: [] });
    await matchingService.reEvaluationCheck();
    expect(apiClient.get).toHaveBeenCalledWith("/matches/re-evaluation-check");
  });

  it("reEvaluateStaleRuns posts /matches/re-evaluate", async () => {
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: [] });
    await matchingService.reEvaluateStaleRuns();
    expect(apiClient.post).toHaveBeenCalledWith("/matches/re-evaluate");
  });

  it("recommendedMatches passes params", async () => {
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: [] });
    await matchingService.recommendedMatches({
      run_id: "r",
      min_score: 50,
      limit: 20,
    });
    expect(apiClient.get).toHaveBeenCalledWith("/matches/recommended", {
      params: { run_id: "r", min_score: 50, limit: 20 },
    });
  });

  it("compareMatches passes result_ids as repeated params", async () => {
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: { results: [], compared_attributes: [] } });
    await matchingService.compareMatches(["a", "b"]);
    expect(apiClient.get).toHaveBeenCalledWith("/matches/compare", {
      params: { result_ids: ["a", "b"] },
    });
  });

  it("decideOnMatch posts decision", async () => {
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: {} });
    await matchingService.decideOnMatch("res-1", { decision: "SAVED" });
    expect(apiClient.post).toHaveBeenCalledWith("/matches/results/res-1/decisions", {
      decision: "SAVED",
    });
  });
});
