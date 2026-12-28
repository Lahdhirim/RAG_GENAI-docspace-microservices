import { provideHttpClient } from "@angular/common/http";
import {
  HttpTestingController,
  provideHttpClientTesting,
} from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";
import {
  ActivatedRoute,
  convertToParamMap,
  provideRouter,
} from "@angular/router";
import { of } from "rxjs";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { JobsComponent } from "./jobs.component";

describe.each(["parsing", "graph-jobs"])("%s job refresh", (path) => {
  const graph = path === "graph-jobs";
  const endpoint = graph ? "/graph_statuses" : "/parsing_statuses";
  let http: HttpTestingController;

  beforeEach(() => {
    vi.useFakeTimers();
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideRouter([]),
        {
          provide: ActivatedRoute,
          useValue: {
            snapshot: { routeConfig: { path } },
            queryParamMap: of(convertToParamMap({ document: "doc" })),
          },
        },
      ],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    http.verify();
    vi.useRealTimers();
  });

  function respond(status: string, count = 1) {
    const statuses = Array.from({ length: count }, (_, i) => [
      "job-" + i,
      "doc",
      "Report.pdf",
      status,
      "2026-07-11T12:00:00",
      null,
      null,
      null,
      null,
      null,
      ...(graph ? ["PROCESSED"] : []),
    ]);
    http.expectOne(endpoint).flush({ statuses });
    http.expectOne("/documents").flush({ documents: [] });
  }

  it("updates in place every 10 seconds and preserves filters and valid pages", () => {
    const fixture = TestBed.createComponent(JobsComponent);
    const jobs = fixture.componentInstance;
    respond("RUNNING", 12);
    jobs.filter("query", "report");
    jobs.filter("status", "RUNNING");
    jobs.page.set(2);
    fixture.detectChanges();
    const table = fixture.nativeElement.querySelector("table");
    expect(table).toBeTruthy();
    vi.advanceTimersByTime(9999);
    http.expectNone(endpoint);
    vi.advanceTimersByTime(1);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector("table")).toBe(table);
    expect(jobs.loading()).toBe(false);
    respond("RUNNING", 11);
    expect(jobs.documentId()).toBe("doc");
    expect(jobs.query()).toBe("report");
    expect(jobs.status()).toBe("RUNNING");
    expect(jobs.page()).toBe(2);
    expect(jobs.visible()).toHaveLength(1);
    vi.advanceTimersByTime(10000);
    respond("COMPLETED");
    expect(jobs.completed()).toBe(1);
    expect(jobs.page()).toBe(1);
    expect(jobs.visible()).toHaveLength(0);
  });

  it("keeps manual refresh, skips busy ticks and cancels polling on exit", () => {
    const fixture = TestBed.createComponent(JobsComponent);
    respond("QUEUED");
    fixture.detectChanges();
    fixture.nativeElement.querySelector(".page-heading button").click();
    vi.advanceTimersByTime(10000);
    respond("RUNNING");
    vi.advanceTimersByTime(10000);
    const request = http.expectOne(endpoint);
    const documents = http.expectOne("/documents");
    fixture.destroy();
    expect(request.cancelled).toBe(true);
    expect(documents.cancelled).toBe(true);
    vi.advanceTimersByTime(20000);
    http.expectNone(endpoint);
  });

  it("keeps the previous rows on failure and recovers on the next tick", () => {
    const fixture = TestBed.createComponent(JobsComponent);
    const jobs = fixture.componentInstance;
    respond("RUNNING");
    vi.advanceTimersByTime(10000);
    http.expectOne("/documents").flush({ documents: [] });
    http
      .expectOne(endpoint)
      .flush(null, { status: 503, statusText: "Unavailable" });
    fixture.detectChanges();
    expect(
      fixture.nativeElement.querySelector(".job-status").textContent,
    ).toContain("Running");
    expect(jobs.error()).toContain("503");
    vi.advanceTimersByTime(10000);
    respond("COMPLETED");
    expect(jobs.error()).toBe("");
    expect(jobs.completed()).toBe(1);
  });
});
