import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ChartConfiguration } from 'chart.js';
import { ChartComponent, PALETTE } from '../chart.component';
import { DataService, Row, fmtSeconds } from '../data.service';

@Component({
  imports: [ChartComponent, FormsModule],
  template: `
    <h1>Experiments (Stage 2)</h1>
    @if (error()) { <p class="error" role="alert">{{ error() }}</p> }

    <section>
      <h2>E4: Channel load vs bootstrap time</h2>
      <p>Median bootstrap time as a larger share of the aircraft's transmissions is given to bootstrap traffic (200 aircraft, 10% loss).</p>
      <div class="controls">
        <label>Strategy
          <select [ngModel]="e4mode()" (ngModelChange)="e4mode.set($event)">
            <option value="repetition">Repetition carousel</option>
            <option value="erasure">Erasure-coded (modelled)</option>
          </select></label>
      </div>
      <app-chart [config]="e4chart()" label="Median bootstrap time versus share of transmissions used" />
    </section>

    <section>
      <h2>E5: Attacks (modelled)</h2>
      <h3>Fragment poisoning: first-copy-wins receiver</h3>
      <p>If a fraction of received fragments is forged, a receiver that keeps the first copy of each index only succeeds when <em>every</em> kept copy is genuine, which collapses quickly as fragment count grows.</p>
      <div class="table-scroll"><table>
        <caption class="sr-only">Fragment poisoning</caption>
        <thead><tr><th>Scheme</th><th class="num">Fragments</th><th class="num">Forged share</th><th class="num">Round success</th><th class="num">Expected latency</th></tr></thead>
        <tbody>@for (r of poison(); track $index) {
          <tr><th scope="row">{{ r['scheme'] }}</th><td class="num">{{ r['fragments'] }}</td>
            <td class="num">{{ r['forged_fraction'] * 100 }}%</td>
            <td class="num">{{ pct(r['round_success_prob']) }}</td><td class="num">{{ fmtLat(r['expected_latency_s']) }}</td></tr>
        }</tbody></table></div>

      <h3>Replay of an old bootstrap</h3>
      <div class="table-scroll"><table>
        <caption class="sr-only">Replay acceptance</caption>
        <thead><tr><th class="num">Chain validity</th><th class="num">Replay age</th><th>Accepted</th><th class="num">Chain keys already public</th></tr></thead>
        <tbody>@for (r of replay(); track $index) {
          <tr><td class="num">{{ fmt(r['chain_validity_s']) }}</td><td class="num">{{ fmt(r['replay_age_s']) }}</td>
            <td>{{ r['bootstrap_accepted'] ? 'yes (still valid)' : 'no (expired)' }}</td>
            <td class="num">{{ pct(r['fraction_of_chain_keys_already_disclosed']) }}</td></tr>
        }</tbody></table></div>
      <p class="note">A replayed bootstrap carries a genuine anchor, so accepting it is harmless as long as the receiver enforces the TESLA security condition (keys already disclosed cannot authenticate new messages).</p>

      <h3>Session-table flooding (DoS)</h3>
      <div class="table-scroll"><table>
        <caption class="sr-only">Session flooding</caption>
        <thead><tr><th>Scheme</th><th>Policy</th><th class="num">Fake sessions / slot</th><th class="num">Completion probability</th></tr></thead>
        <tbody>@for (r of dos(); track $index) {
          <tr><th scope="row">{{ r['scheme'] }}</th><td>{{ r['policy'] }}</td><td class="num">{{ r['fake_sessions_per_slot'] }}</td>
            <td class="num">{{ pct(r['completion_prob']) }}</td></tr>
        }</tbody></table></div>
    </section>

    <section>
      <h2>E6: Merkle-epoch amortization</h2>
      <p>One PQ signature over a Merkle root of <em>M</em> future chain anchors: signatures per day fall as 1/M, while each bootstrap grows by an audit path of ⌈log₂M⌉ × 16 bytes.</p>
      <app-chart [config]="e6chart()" label="Signatures per day versus anchors per signature" />
      <div class="table-scroll"><table>
        <caption class="sr-only">Merkle amortization</caption>
        <thead><tr><th>Scheme</th><th class="num">Anchors / signature</th><th class="num">Coverage (h)</th><th class="num">Signatures / day</th><th class="num">Bootstrap bytes</th><th class="num">Fragments</th></tr></thead>
        <tbody>@for (r of e6(); track $index) {
          <tr><th scope="row">{{ r['scheme'] }}</th><td class="num">{{ r['anchors_per_signature'] }}</td><td class="num">{{ r['coverage_hours'] }}</td>
            <td class="num">{{ r['signatures_per_day'].toFixed(2) }}</td><td class="num">{{ r['blob_bytes'] }}</td><td class="num">{{ r['fragments'] }}</td></tr>
        }</tbody></table></div>
    </section>

    <section>
      <h2>E7: Validation against real traces</h2>
      <p>Not yet run. It needs real ADS-B captures (OpenSky or RTL-SDR decoded with pyModeS). The calibration tool is in the repository (<code>python -m adsb_pq.bench calibrate trace.csv</code>); until then all channel results are modelled.</p>
    </section>
  `,
})
export class ExperimentsPage implements OnInit {
  private data = inject(DataService);
  e4rows = signal<Row[]>([]);
  e5rows = signal<Row[]>([]);
  e6 = signal<Row[]>([]);
  error = signal('');
  e4mode = signal('repetition');
  fmt = fmtSeconds;
  fmtLat(v: number | null | undefined): string {
    return v !== null && v !== undefined && v > 3.15e7 ? '> 1 year (never)' : fmtSeconds(v);
  }

  poison = computed(() => this.e5rows().filter((r) => r['attack'] === 'fragment_poisoning'));
  replay = computed(() => this.e5rows().filter((r) => r['attack'] === 'replay'));
  dos = computed(() => this.e5rows().filter((r) => r['attack'] === 'dos_session_flood'));

  e4chart = computed<ChartConfiguration>(() => {
    const rows = this.e4rows().filter((r) => r['mode'] === this.e4mode());
    const budgets = [...new Set(rows.map((r) => r['channel_overhead_pct'] as number))];
    const schemes = [...new Set(rows.map((r) => r['scheme'] as string))];
    return {
      type: 'line',
      data: {
        labels: budgets.map((b) => `${b}%`),
        datasets: schemes.map((s, i) => ({
          label: s, borderColor: PALETTE[i % PALETTE.length], backgroundColor: PALETTE[i % PALETTE.length],
          data: budgets.map((b) => rows.find((r) => r['scheme'] === s && r['channel_overhead_pct'] === b)?.['median_s'] ?? null),
        })),
      },
      options: { scales: { x: { title: { display: true, text: 'share of transmissions used' } },
        y: { type: 'logarithmic', title: { display: true, text: 'median seconds (log)' } } } },
    };
  });

  e6chart = computed<ChartConfiguration>(() => {
    const rows = this.e6();
    const ms = [...new Set(rows.map((r) => r['anchors_per_signature'] as number))];
    return {
      type: 'line',
      data: { labels: ms.map(String), datasets: [{
        label: 'signatures per day (any scheme)', borderColor: PALETTE[0], backgroundColor: PALETTE[0],
        data: ms.map((m) => rows.find((r) => r['anchors_per_signature'] === m)?.['signatures_per_day']) }] },
      options: { scales: { x: { title: { display: true, text: 'anchors per signature (M)' } },
        y: { type: 'logarithmic', title: { display: true, text: 'signatures / day (log)' } } } },
    };
  });

  pct(v: number | null | undefined): string {
    if (v === null || v === undefined) return '—';
    return v === 0 || v >= 0.001 ? `${(v * 100).toFixed(v < 0.1 ? 1 : 0)}%` : '<0.1%';
  }

  async ngOnInit(): Promise<void> {
    try {
      const [e4, e5, e6] = await Promise.all([this.data.result('e4_load'), this.data.result('e5_attacks'), this.data.result('e6_merkle')]);
      this.e4rows.set(e4.rows);
      this.e5rows.set(e5.rows);
      this.e6.set(e6.rows);
    } catch (e) {
      this.error.set(`Could not load results: ${(e as Error).message}`);
    }
  }
}
