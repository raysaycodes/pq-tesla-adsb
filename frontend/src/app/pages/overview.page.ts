import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DataService, Row, fmtSeconds } from '../data.service';

@Component({
  imports: [RouterLink],
  template: `
    <h1>Post-quantum bootstrap for TESLA-authenticated ADS-B</h1>
    <p class="lead">
      ADS-B (1090ES) is unauthenticated. TESLA adds broadcast authentication, but its hash-chain anchor must be
      delivered authentically, and today that means a classical signature a quantum adversary can forge.
      Post-quantum signatures are 10 to 270 times larger than Ed25519's, and each 1090ES message carries only
      <strong>56 payload bits</strong>.
    </p>
    <ol class="steps">
      <li>Sign the TESLA anchor (plus ICAO, chain length, interval, start time, epoch, key id) with a PQ scheme.</li>
      <li>Fragment the signed bootstrap into 56-bit messages (32 header bits + 24 data bits).</li>
      <li>Broadcast the fragments within a small share of the aircraft's transmissions.</li>
      <li>Receivers reassemble, verify, then trust the anchor and authenticate TESLA-MACed ADS-B.</li>
    </ol>

    @if (cards().length) {
      <h2>Headline numbers <small>(modelled; see Methodology)</small></h2>
      <div class="cards">
        @for (c of cards(); track c.title) {
          <div class="card">
            <div class="card-title">{{ c.title }}</div>
            <div class="card-value">{{ c.value }}</div>
            <div class="card-sub">{{ c.sub }}</div>
          </div>
        }
      </div>
    } @else if (error()) {
      <p class="error" role="alert">Could not load results: {{ error() }}</p>
    } @else {
      <p>Loading results…</p>
    }

    <p class="cta">
      <a class="btn" routerLink="/schemes">Compare schemes</a>
      <a class="btn secondary" routerLink="/simulator">Explore the simulator</a>
    </p>
  `,
})
export class OverviewPage implements OnInit {
  private data = inject(DataService);
  cards = signal<{ title: string; value: string; sub: string }[]>([]);
  error = signal('');

  async ngOnInit(): Promise<void> {
    try {
      const [e1, e3] = await Promise.all([this.data.result('e1_sizes'), this.data.result('e3_latency')]);
      const by = (s: string) => e1.rows.find((r: Row) => r['scheme'] === s)!;
      const ed = by('ed25519'), ml = by('mldsa44'), fa = by('falcon512'), sl = by('slhdsa128s');
      const pick = (scheme: string, mode: string, loss: number) =>
        e3.rows.find((r: Row) => r['scheme'] === scheme && r['mode'] === mode && r['n_aircraft'] === 200 && r['base_loss'] === loss);
      const rep = pick('mldsa44', 'repetition', 0.1);
      const era = pick('mldsa44', 'erasure', 0.1);
      const seq = pick('ed25519', 'sequential', 0.1);
      this.cards.set([
        { title: 'Messages: Ed25519 → ML-DSA-44', value: `${ed['msgs_with_headers']} → ${ml['msgs_with_headers']}`,
          sub: `${(ml['msgs_with_headers'] / ed['msgs_with_headers']).toFixed(0)}× more, with headers` },
        { title: 'Falcon-512 / SLH-DSA-128s', value: `${fa['msgs_with_headers']} / ${sl['msgs_with_headers']}`,
          sub: 'messages per bootstrap, no loss' },
        { title: 'ML-DSA-44 median, 10% loss', value: fmtSeconds(rep?.['median_s']),
          sub: '200 aircraft, 10% budget, repetition carousel' },
        { title: 'Same with erasure coding', value: fmtSeconds(era?.['median_s']),
          sub: 'idealised MDS code, 25% redundancy' },
        { title: 'Naive single pass (Ed25519)',
          value: seq?.['median_s'] == null ? 'does not finish' : fmtSeconds(seq['median_s']),
          sub: 'one loss restarts the pass' },
      ]);
    } catch (e) {
      this.error.set(String((e as Error).message ?? e));
    }
  }
}
