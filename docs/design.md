# Design decisions (§5 of the action plan)

All decisions are assumptions to be revisited; none has been validated against avionics standards.

1. **Trust model for the public key.** Assumed pre-provisioned in receivers (or fetched from ground
   infrastructure) and identified by `key_id` in the signed bootstrap. Only `payload || signature`
   is broadcast. Sending a PQ public key (1.3 to 2.6 KB for lattice schemes) would cost as many
   messages as the signature itself (see `pk_msgs_if_sent` in `results/e1_sizes.json`).
2. **What is signed.** `DOMAIN || ICAO(3) || anchor(7) || chain_length(4) || interval_ms(4) ||
   delay(1) || start_time(4) || epoch_id(2) || key_id(2)`: 27 bytes (`adsb_pq/tesla/bootstrap.py`).
3. **Carrier for fragments.** Abstract: "24 data bits per 56-bit ME payload". Which ME type codes
   could legally carry this is unresolved and must be checked against open references (Sun's
   *1090 MHz Riddle*, pyModeS) and, ultimately, the standards.
4. **Fragment header.** 32 bits: session 4, index 14, total 14. That leaves 24 data bits (3 bytes)
   per message, plus a 2-byte length prefix per blob. Larger headers cost real time: every header
   bit removed would shorten ML-DSA-44's bootstrap. The header is configurable
   (`FragmentConfig`), but the simulator and results use the default.
5. **Bandwidth budget.** Default 10% of the aircraft's transmissions (about 0.62 message/s at an
   assumed 6.2 messages/s). E4 sweeps 1% to 100%.
6. **TESLA parameters.** Keys truncated to 56 bits so a disclosure fits one message (weak against
   brute force; a real deployment would need a different disclosure design), 32-bit MAC tags,
   disclosure delay `d` intervals, loose time sync modelled as a `max_clock_error` bound.
7. **Amortization (E6).** `adsb_pq/tesla/merkle.py`: one signature over a Merkle root of `M` epoch
   payloads; each bootstrap carries a 16-byte-per-level audit path.

## Strategies compared

- **Sequential (E3a):** one uninterrupted pass from fragment 0, no memory across passes.
- **Repetition (E3b):** carousel with accumulation.
- **Erasure (E3c):** idealised MDS code (any `k` of `n = ceil(1.25 k)` symbols). **Modelled**: no
  real codec, no decoding overhead. A real RaptorQ/RS implementation would do somewhat worse.
