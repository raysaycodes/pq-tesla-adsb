import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { ChartConfiguration } from 'chart.js';
import { ChartComponent, PALETTE } from '../chart.component';
import { DataService, Row } from '../data.service';

@Component({
  imports: [ChartComponent],
  template: `
    <h1>Signature schemes</h1>
    <p>
      Sizes are the published constants. "Messages" counts 56-bit ME payloads: raw (no headers) is a lower bound;
      with headers includes our 32-bit fragment header and the bootstrap payload.
    </p>

    @if (rows().length) {
      <div class="controls">
        <label>Metric
          <select (change)="metric.set($any($event.target).value)">
            <option value="msgs_with_headers">Messages with headers</option>
            <option value="raw_msgs_no_header">Messages, raw signature only</option>
            <option value="sig_bytes_published">Signature bytes</option>
            <option value="pk_bytes">Public key bytes</option>
          </select>
        </label>
      </div>
      <app-chart [config]="chart()" label="Bar chart of the selected size metric per signature scheme" />

      <h2>Data</h2>
      <div class="table-scroll">
        <table>
          <caption class="sr-only">Signature sizes and timing per scheme</caption>
          <thead>
            <tr><th>Scheme</th><th>Family</th><th>Standard</th><th class="num">PK (B)</th><th class="num">Sig (B)</th>
              <th class="num">× Ed25519</th><th class="num">Msgs raw</th><th class="num">Msgs w/ headers</th>
              <th class="num">Sign (ms)</th><th class="num">Verify (ms)</th></tr>
          </thead>
          <tbody>
            @for (r of rows(); track r['scheme']) {
              <tr>
                <th scope="row">{{ r['label'] }}</th><td>{{ r['family'] }}</td><td>{{ r['standard'] }}</td>
                <td class="num">{{ r['pk_bytes'] }}</td><td class="num">{{ r['sig_bytes_published'] }}</td>
                <td class="num">{{ r['ratio_vs_ed25519'].toFixed(1) }}</td>
                <td class="num">{{ r['raw_msgs_no_header'] }}</td><td class="num">{{ r['msgs_with_headers'] }}</td>
                <td class="num">{{ ms(r['scheme'], 'sign_ms') }}</td><td class="num">{{ ms(r['scheme'], 'verify_ms') }}</td>
              </tr>
            }
          </tbody>
        </table>
      </div>
      <p class="note">{{ notes() }}</p>
    } @else if (error()) {
      <p class="error" role="alert">{{ error() }}</p>
    } @else {
      <p>Loading…</p>
    }
  `,
})
export class SchemesPage implements OnInit {
  private data = inject(DataService);
  rows = signal<Row[]>([]);
  timing = signal<Row[]>([]);
  notes = signal('');
  error = signal('');
  metric = signal('msgs_with_headers');

  chart = computed<ChartConfiguration>(() => ({
    type: 'bar',
    data: {
      labels: this.rows().map((r) => r['label']),
      datasets: [{ label: this.metric(), data: this.rows().map((r) => r[this.metric()]), backgroundColor: PALETTE }],
    },
    options: { scales: { y: { type: 'logarithmic', title: { display: true, text: 'log scale' } } }, plugins: { legend: { display: false } } },
  }));

  ms(scheme: string, key: string): string {
    const t = this.timing().find((r) => r['scheme'] === scheme);
    return t ? t[key].toFixed(2) : '—';
  }

  async ngOnInit(): Promise<void> {
    try {
      const [e1, e2] = await Promise.all([this.data.result('e1_sizes'), this.data.result('e2_timing')]);
      this.rows.set(e1.rows);
      this.timing.set(e2.rows);
      this.notes.set(`${e1.meta.notes} Timing: ${e2.meta.notes}`);
    } catch (e) {
      this.error.set(`Could not load results: ${(e as Error).message}`);
    }
  }
}
