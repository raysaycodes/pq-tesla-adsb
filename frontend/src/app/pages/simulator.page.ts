import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ChartConfiguration } from 'chart.js';
import { ChartComponent, PALETTE } from '../chart.component';
import { DataService, Row, RunRequest, fmtSeconds } from '../data.service';

const MODE_LABEL: Record<string, string> = {
  sequential: 'E3a: single pass (no memory)',
  repetition: 'E3b: repetition carousel',
  erasure: 'E3c: erasure-coded (modelled)',
};

@Component({
  imports: [ChartComponent, FormsModule],
  template: `
    <h1>Simulator</h1>
    <p>Bootstrap latency versus loss, per scheme. Latency is the time for a receiver joining at a random moment to hold a verifiable bootstrap.</p>

    <section aria-labelledby="explore">
      <h2 id="explore">Precomputed sweep (E3)</h2>
      <div class="controls">
        <label>Strategy
          <select [ngModel]="mode()" (ngModelChange)="mode.set($event)">
            @for (m of modes; track m) { <option [value]="m">{{ label(m) }}</option> }
          </select>
        </label>
        <label>Aircraft in view
          <select [ngModel]="density()" (ngModelChange)="density.set(+$event)">
            @for (d of densities(); track d) { <option [ngValue]="d">{{ d }}</option> }
          </select>
        </label>
        <label>Statistic
          <select [ngModel]="stat()" (ngModelChange)="stat.set($event)">
            <option value="median_s">Median</option>
            <option value="p95_s">95th percentile</option>
            <option value="p99_s">99th percentile</option>
            <option value="success_within_deadline">P(done within 10 min)</option>
          </select>
        </label>
      </div>
      @if (all().length) {
        <app-chart [config]="chart()" label="Line chart of bootstrap latency versus loss rate per scheme" />
        <p class="note">Gaps mean more than half of receivers (or 5% / 1% for the percentiles) never finished within the simulation horizon.</p>
        <details>
          <summary>Show data table</summary>
          <div class="table-scroll">
            <table>
              <caption class="sr-only">Latency by scheme and loss</caption>
              <thead><tr><th>Scheme</th>@for (l of losses(); track l) { <th class="num">{{ l * 100 }}% loss</th> }</tr></thead>
              <tbody>
                @for (s of schemes(); track s) {
                  <tr><th scope="row">{{ s }}</th>
                    @for (l of losses(); track l) { <td class="num">{{ cell(s, l) }}</td> }</tr>
                }
              </tbody>
            </table>
          </div>
        </details>
      } @else if (error()) {
        <p class="error" role="alert">{{ error() }}</p>
      } @else { <p>Loading…</p> }
    </section>

    <section aria-labelledby="live">
      <h2 id="live">Run your own {{ data.live() ? '' : '(needs the API)' }}</h2>
      @if (data.live()) {
        <form class="grid" (ngSubmit)="run()">
          <label>Scheme
            <select name="scheme" [(ngModel)]="req.scheme">
              @for (s of schemes(); track s) { <option [value]="s">{{ s }}</option> }
            </select></label>
          <label>Strategy
            <select name="mode" [(ngModel)]="req.mode">
              @for (m of modes; track m) { <option [value]="m">{{ label(m) }}</option> }
            </select></label>
          <label>Aircraft <input type="number" name="n" min="0" max="2000" [(ngModel)]="req.n_aircraft" /></label>
          <label>Loss (0 to 0.9) <input type="number" name="loss" min="0" max="0.9" step="0.05" [(ngModel)]="req.base_loss" /></label>
          <label>Mean burst length (0 = independent) <input type="number" name="burst" min="0" max="50" [(ngModel)]="req.burst_len" /></label>
          <label>Budget fraction <input type="number" name="budget" min="0.005" max="1" step="0.005" [(ngModel)]="req.budget_fraction" /></label>
          <label>Erasure redundancy <input type="number" name="red" min="0" max="2" step="0.05" [(ngModel)]="req.redundancy" /></label>
          <label>Merkle leaves <input type="number" name="ml" min="1" max="1024" [(ngModel)]="req.merkle_leaves" /></label>
          <label>Trials (max 100) <input type="number" name="trials" min="1" max="100" [(ngModel)]="req.trials" /></label>
          <button class="btn" type="submit" [disabled]="busy()">{{ busy() ? 'Running…' : 'Run simulation' }}</button>
        </form>
        @if (runError()) { <p class="error" role="alert">{{ runError() }}</p> }
        @if (result(); as r) {
          <div class="cards" aria-live="polite">
            <div class="card"><div class="card-title">Fragments</div><div class="card-value">{{ r['fragments'] }}</div><div class="card-sub">{{ r['blob_bytes'] }} B blob</div></div>
            <div class="card"><div class="card-title">No-loss time</div><div class="card-value">{{ fmt(r['zero_loss_latency_s']) }}</div><div class="card-sub">fragments × interval</div></div>
            <div class="card"><div class="card-title">Median</div><div class="card-value">{{ fmt(r['median_s']) }}</div><div class="card-sub">p95 {{ fmt(r['p95_s']) }} · p99 {{ fmt(r['p99_s']) }}</div></div>
            <div class="card"><div class="card-title">Within 10 min</div><div class="card-value">{{ (r['success_within_deadline'] * 100).toFixed(0) }}%</div><div class="card-sub">{{ (r['censored_fraction'] * 100).toFixed(0) }}% never finished</div></div>
          </div>
        }
      } @else {
        <p>Live runs need the Django API. Start it with <code>docker compose up</code> (or <code>make api</code>) and reload this page.</p>
      }
    </section>
  `,
})
export class SimulatorPage implements OnInit {
  protected data = inject(DataService);
  modes = ['sequential', 'repetition', 'erasure'];
  all = signal<Row[]>([]);
  error = signal('');
  mode = signal('repetition');
  density = signal(200);
  stat = signal('median_s');

  req: RunRequest = { scheme: 'mldsa44', mode: 'repetition', n_aircraft: 200, base_loss: 0.1, burst_len: 0,
    budget_fraction: 0.1, redundancy: 0.25, merkle_leaves: 1, trials: 50 };
  busy = signal(false);
  result = signal<Row | null>(null);
  runError = signal('');

  densities = computed(() => [...new Set(this.all().map((r) => r['n_aircraft'] as number))]);
  schemes = computed(() => [...new Set(this.all().map((r) => r['scheme'] as string))]);
  losses = computed(() => [...new Set(this.all().map((r) => r['base_loss'] as number))]);
  private view = computed(() => this.all().filter((r) => r['mode'] === this.mode() && r['n_aircraft'] === this.density()));

  chart = computed<ChartConfiguration>(() => {
    const isProb = this.stat() === 'success_within_deadline';
    return {
      type: 'line',
      data: {
        labels: this.losses().map((l) => `${l * 100}%`),
        datasets: this.schemes().map((s, i) => ({
          label: s,
          borderColor: PALETTE[i % PALETTE.length],
          backgroundColor: PALETTE[i % PALETTE.length],
          spanGaps: false,
          data: this.losses().map((l) => {
            const v = this.view().find((r) => r['scheme'] === s && r['base_loss'] === l)?.[this.stat()];
            return v === undefined ? null : v;
          }),
        })),
      },
      options: {
        scales: {
          x: { title: { display: true, text: 'independent loss' } },
          y: isProb
            ? { min: 0, max: 1, title: { display: true, text: 'probability' } }
            : { type: 'logarithmic', title: { display: true, text: 'seconds (log)' } },
        },
      },
    };
  });

  label(m: string): string { return MODE_LABEL[m] ?? m; }
  fmt = fmtSeconds;

  cell(s: string, l: number): string {
    const v = this.view().find((r) => r['scheme'] === s && r['base_loss'] === l)?.[this.stat()];
    if (v === null || v === undefined) return '—';
    return this.stat() === 'success_within_deadline' ? `${(v * 100).toFixed(0)}%` : fmtSeconds(v);
  }

  async run(): Promise<void> {
    this.busy.set(true);
    this.runError.set('');
    try {
      this.result.set(await this.data.runSimulation({ ...this.req }));
    } catch (e) {
      const err = e as { error?: unknown; message?: string };
      this.runError.set(`Run failed: ${JSON.stringify(err.error ?? err.message)}`);
    } finally {
      this.busy.set(false);
    }
  }

  async ngOnInit(): Promise<void> {
    try {
      this.all.set((await this.data.result('e3_latency')).rows);
    } catch (e) {
      this.error.set(`Could not load results: ${(e as Error).message}`);
    }
  }
}
