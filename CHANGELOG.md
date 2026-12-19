# Changelog

## 0.1.5 — unreleased

### Added
- Model choices for the SUN-5K, 6K, 8K, 10K and 15K-SG05LP3. They use the same register map as the 12K, with control limits taken from the Deye datasheets: battery charge/discharge, grid charge and generator charge current max 120 / 135 / 190 / 210 / 240 / 280 A (5K … 15K). The 15K also allows up to 24000 W for *Max Solar Power* and 18000 W for the other power settings.
- The inverter model can now be changed in the integration options. Entity IDs stay the same.
- **TOU 1 End … TOU 6 End** time entities. Each one shows and sets when its slot ends. The inverter has no end-time register: a slot ends where the next one starts, so *TOU N End* writes the start of slot N+1 (*TOU 6 End* writes the start of slot 1).
- Tests for the model limits, the derived TOU end entities and the register map, run in CI.

### Unchanged
- Existing entities, their entity IDs and limits for the 12K, the generic SG05LP3 and the SG04LP3 choices.
