# Threat model

Attack classes only; no spoofing tooling. **Simulation only: never transmit on 1090 MHz.**

| Attack | Goal | Mitigation in this design | Status |
|---|---|---|---|
| Quantum forgery of a classical bootstrap signature | forge an anchor | PQ signature on the bootstrap | E1 to E4 |
| Fragment poisoning | make receivers assemble a bogus bootstrap | final signature check rejects it; but a first-copy-wins receiver then restarts, and success collapses as fragments grow (E5) | modelled; stronger defences open |
| Replay of an old bootstrap | roll receivers back to a stale anchor | validity window (`is_fresh`) + TESLA security condition | tested, E5 |
| Session-table flooding | evict the genuine session | bounded table; pinning the most complete session (E5) | modelled |
| Chain-key brute force | forge MACs | 56-bit truncated keys are weak | **open**, see design.md |
| Jamming / selective loss | delay bootstrap | none (physical layer); latency under loss measured in E3 | modelled |

Out of scope: physical-layer attacks, PKI/key-management compromise, receiver software exploits.
