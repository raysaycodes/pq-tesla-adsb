import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { SchemesPage } from './schemes.page';

describe('SchemesPage', () => {
  it('renders one table row per scheme', async () => {
    TestBed.configureTestingModule({ imports: [SchemesPage], providers: [provideHttpClient(), provideHttpClientTesting()] });
    const http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(SchemesPage);
    fixture.detectChanges();
    http.expectOne((r) => r.url.endsWith('/health')).error(new ProgressEvent('error'));
    await new Promise((r) => setTimeout(r));
    const row = { scheme: 'ed25519', label: 'Ed25519', family: 'classical', standard: 'RFC 8032', pk_bytes: 32,
      sig_bytes_published: 64, ratio_vs_ed25519: 1, raw_msgs_no_header: 10, msgs_with_headers: 31 };
    http.expectOne('results/e1_sizes.json').flush({ rows: [row], meta: { notes: 'n' } });
    http.expectOne('results/e2_timing.json').flush({ rows: [{ scheme: 'ed25519', sign_ms: 0.1, verify_ms: 0.2 }], meta: { notes: 't' } });
    await new Promise((r) => setTimeout(r));
    fixture.detectChanges();
    const rows = (fixture.nativeElement as HTMLElement).querySelectorAll('tbody tr');
    expect(rows.length).toBe(1);
    expect(rows[0].textContent).toContain('Ed25519');
    expect(rows[0].textContent).toContain('31');
  });
});
