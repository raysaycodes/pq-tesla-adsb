import { Component } from '@angular/core';

const REPO = 'https://github.com/raysaycodes/pq-tesla-adsb/blob/main';

@Component({
  template: `
    <h1>Methodology and limitations</h1>
    <p class="lead">Every number in this dashboard is either measured on one machine (timing, sizes) or <strong>modelled</strong> (everything involving the channel). Read these assumptions before citing any of it.</p>

    <h2>Channel model</h2>
    <ul>
      <li>Message format: 112 bits = DF 5 + CA 3 + ICAO 24 + ME 56 + CRC 24, about 120 µs on air. Verify against open references (Sun's <em>1090 MHz Riddle</em>, pyModeS).</li>
      <li>Collisions: pure-ALOHA, success probability exp(−2G) with G = aircraft × rate × 120 µs. Aircraft are assumed to transmit 6.2 messages/s. This is a simplification, not validated against real traces.</li>
      <li>Loss: independent, optionally Gilbert-Elliott bursts. No distance, antenna or capture-effect modelling.</li>
    </ul>

    <h2>Fragmentation</h2>
    <ul>
      <li>Each ME payload carries a 32-bit header (4 session, 14 index, 14 total) and 24 data bits. The carrier ME space is abstract: which type codes may carry it is an open question.</li>
      <li>Public keys are assumed pre-provisioned or fetched from ground infrastructure; only (payload + signature) is broadcast.</li>
    </ul>

    <h2>Strategies</h2>
    <ul>
      <li><strong>Single pass:</strong> the receiver needs one uninterrupted pass from fragment 0.</li>
      <li><strong>Repetition:</strong> carousel; the receiver accumulates fragments across passes.</li>
      <li><strong>Erasure (modelled):</strong> an idealised MDS code: any k of n symbols suffice, with no decoding overhead. A real code (e.g. RaptorQ) needs slightly more.</li>
    </ul>

    <h2>TESLA</h2>
    <p>Chain keys are truncated to 56 bits so a disclosure fits one message. That weakens the chain against brute force; a deployed design would need multi-message disclosure or longer keys. Not evaluated here.</p>

    <h2>Not done</h2>
    <ul>
      <li>Validation against real ADS-B captures (E7).</li>
      <li>A real erasure codec, and standards-body review of any carrier choice.</li>
      <li>This is research code. <strong>Simulation only; never transmit on 1090 MHz.</strong></li>
    </ul>

    <h2>Documents</h2>
    <ul>
      <li><a [href]="repo + '/docs/design.md'" target="_blank" rel="noopener">Design decisions</a></li>
      <li><a [href]="repo + '/docs/methodology.md'" target="_blank" rel="noopener">Methodology</a></li>
      <li><a [href]="repo + '/docs/threat-model.md'" target="_blank" rel="noopener">Threat model</a></li>
    </ul>
  `,
})
export class MethodologyPage {
  repo = REPO;
}
