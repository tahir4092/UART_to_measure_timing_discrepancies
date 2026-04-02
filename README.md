# UART_to_measure_timing_discrepancies
Data collection for LUT table


# UART Data Collection & Drift Model Derivation - README

## Method Overview

**Pipeline:** FPGA sends data → PC captures → Python fits model → Verilog LUT generated

---

## Files

### FPGA Side (Vivado)
| File | Purpose |
|------|---------|
| `drift_char_top.v` | Top module - sends temp + elapsed seconds via UART |
| `uart_tx.v` | 115200 baud UART transmitter |
| `xadc_temp_reader.v` | Reads FPGA die temperature |
| `seven_seg_mux.v` | 7-segment display |
| `nexys_a7_char.xdc` | Pin constraints (UART TX = pin D4) |

### PC Side (Python)
| File | Purpose |
|------|---------|
| `capture_uart.py` | Captures UART data, adds PC timestamps → `uart_log.csv` |
| `fit_drift_model.py` | Fits quadratic drift model, generates `drift_lut_table.v` |

### Generated Output
| File | Purpose |
|------|---------|
| `uart_log.csv` | Raw measurements (PC_time, FPGA_temp, FPGA_sec) |
| `drift_lut_table.v` | 61-entry LUT (20-80°C) for compensated clock |

### Final Compensated Clock Modules
| File | Purpose |
|------|---------|
| `adaptive_clock_top.v` | Top module |
| `seconds_generator.v` | Counts to corrected_count (UQ28.8) |
| `time_counter.v` | HH:MM:SS counter |
| `button_debounce.v` | Button debouncing |
| `nexys_a7_clock.xdc` | Pin constraints for final clock |

---

## Method

**Data Collection:**
- FPGA sends `TT,EEEEE\r\n` every second via UART (115200 baud)
- PC captures with system timestamps during temperature sweep (hairdryer: 20°C → 80°C)

**Drift Calculation:**
- `drift_ppm = (PC_elapsed - FPGA_elapsed) / FPGA_elapsed × 1,000,000`

**Model Fitting:**
- Quadratic model: `Δf/f₀ = α × (T − T_cal)²`
- Script finds optimal α and T_cal via least-squares

**LUT Generation:**
- For each T from 20-80°C: `corrected_count = 100,000,000 × (1 + α × (T − T_cal)² × 10⁻⁶)`
- Convert to UQ28.8 fixed-point hex format

**Compensation:**
- `seconds_generator` counts to LUT value instead of fixed 100,000,000
- Achieves ±1% accuracy across 20-80°C
