import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { DataService, fmtSeconds } from './data.service';

describe('DataService', () => {
  let http: HttpTestingController;
  let svc: DataService;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    http = TestBed.inject(HttpTestingController);
    svc = TestBed.inject(DataService);
  });

  it('falls back to static assets when the API is down', async () => {
    http.expectOne((r) => r.url.endsWith('/health')).error(new ProgressEvent('error'));
    await svc.ready;
    expect(svc.live()).toBe(false);
    const p = svc.result('e1_sizes');
    await Promise.resolve();
    await Promise.resolve();
    const req = http.expectOne('results/e1_sizes.json');
    req.flush({ experiment: 'e1_sizes', rows: [] });
    expect((await p).experiment).toBe('e1_sizes');
  });

  it('uses the API in live mode', async () => {
    http.expectOne((r) => r.url.endsWith('/health')).flush({ status: 'ok' });
    await svc.ready;
    expect(svc.live()).toBe(true);
    const p = svc.result('e3_latency');
    await Promise.resolve();
    await Promise.resolve();
    http.expectOne((r) => r.url.endsWith('/results/e3_latency')).flush({ experiment: 'e3_latency', rows: [] });
    await p;
  });
});

describe('fmtSeconds', () => {
  it('formats units', () => {
    expect(fmtSeconds(null)).toBe('—');
    expect(fmtSeconds(12.34)).toBe('12.3 s');
    expect(fmtSeconds(600)).toBe('10.0 min');
    expect(fmtSeconds(7200)).toBe('2.0 h');
  });
});
