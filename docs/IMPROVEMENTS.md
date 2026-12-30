# 40 N Micro Gas Turbine: Future Improvements Log

## 1. "D-Squirrel" flow straightener (logged 2026-12-29)
- Idea: a 3D-printable hexagonal (honeycomb) mesh with thin rods running perpendicular to the flow, as an alternative to traditional deswirl/straightener vanes between the diffuser and the combustor.
- Status: future improvement only. NOT part of the current KJ66 baseline build.
- Current build: conventional straightening vanes (18 axial straighteners on the common diffuser backplate).
- To evaluate later: printability and material at ~70 °C compressor exit, pressure loss vs. swirl removal compared with vanes, rod diameter and cell size, and whether it can be swapped on the common backplate interface.
- Prior-art quick check (2026-12-29): honeycomb + screen/wire combos are old (wind-tunnel settling chambers; JP2021195691A honeycomb covered by wire mesh; US7249614 perforated conduit bundle). Post-centrifugal deswirl is heavily patented with vanes (GE WO2001018404 / HK1051715B, Honeywell US2007/0183890 and EP1788310, Rolls-Royce US11098730B2, Honeywell US11959401B1). Possible narrow novelty: a single printed hex-cell + transverse-rod lattice placed in the radial-to-axial turn of a micro turbine. Engineering caution: honeycomb kills swirl by dissipation instead of turning it into static pressure like vanes, so loss at ~67 deg swirl could be high. Needs a professional patent search before filing.
