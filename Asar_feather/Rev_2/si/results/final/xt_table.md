### Crosstalk, coupled-line model (worst of typ/max corner, quiet-low/quiet-high victim)

| Case | model | coupled length on victim (mm @ min gap mm, layer) | victim end | NEXT/FEXT | die noise mV (up / down) | pin noise mV | worst margin to VIL/VIH mV | verdict |
|---|---|---|---|---|---|---|---|---|
| A0_by_FLASHD01 | final | FLASH-D01 1.87 @ 0.137 L3 | U1 (driver, quiet) | FEXT | 5 / 5, +5 ns 0.6 | 7 / 6 | 795 | - |
| A0_by_FLASHD01 | final | FLASH-D01 1.87 @ 0.137 L3 | U3 | FEXT | 12 / 12, +5 ns 1.1 | 10 / 12 | 787 | PASS |
| A1_by_SDCMD | final | SD-CMD 3.52 @ 0.112 L4 | U1 (driver, quiet) | NEXT | 8 / 6, +5 ns 0.4 | 11 / 9 | 793 | - |
| A1_by_SDCMD | final | SD-CMD 3.52 @ 0.112 L4 | U3 | FEXT | 23 / 15, +5 ns 2.9 | 21 / 15 | 776 | PASS |
| A2_by_D5_read | final | D5 1.29 @ 0.125 L3 | U1 (driver, quiet) | FEXT | 5 / 6, +5 ns 0.4 | 21 / 24 | 795 | - |
| A2_by_D5_read | final | D5 1.29 @ 0.125 L3 | U3 | NEXT | 11 / 12, +5 ns 1.8 | 32 / 30 | 788 | PASS |
| A2_by_D5_write | final | D5 1.29 @ 0.125 L3 | U1 (driver, quiet) | NEXT | 2 / 2, +5 ns 0.2 | 2 / 2 | 798 | - |
| A2_by_D5_write | final | D5 1.29 @ 0.125 L3 | U3 | FEXT | 3 / 2, +5 ns 0.6 | 3 / 2 | 796 | PASS |
| CHAN20_read_rs10000 | base | D1 2.12 @ 0.124 L3; BS1 0.12 @ 0.137 L3 | U1 | NEXT | 21 / 11, +5 ns 15.9 | 23 / 18 | 764 | PASS |
| CHAN20_read_rs10000 | base | D1 2.12 @ 0.124 L3; BS1 0.12 @ 0.137 L3 | X2-26 (driver, quiet) | FEXT | 70 / 64, +5 ns 13.7 | 70 / 64 | 715 | - |
| CHAN20_read_rs10000 | final | D6 0.21 @ 0.225 L3; D5 1.06 @ 0.143 L3; D3 1.60 @ 0.112 L3; BS1 0.12 @ 0.137 L3 | U1 | NEXT | 28 / 12, +5 ns 15.8 | 60 / 65 | 757 | PASS |
| CHAN20_read_rs10000 | final | D6 0.21 @ 0.225 L3; D5 1.06 @ 0.143 L3; D3 1.60 @ 0.112 L3; BS1 0.12 @ 0.137 L3 | X2-26 (driver, quiet) | FEXT | 66 / 68, +5 ns 19.2 | 66 / 68 | 719 | - |
| CHAN20_read_rs50 | base | D1 2.12 @ 0.124 L3; BS1 0.12 @ 0.137 L3 | U1 | NEXT | 14 / 16, +5 ns 0.8 | 34 / 40 | 785 | PASS |
| CHAN20_read_rs50 | base | D1 2.12 @ 0.124 L3; BS1 0.12 @ 0.137 L3 | X2-26 (driver, quiet) | FEXT | 36 / 33, +5 ns 2.7 | 36 / 33 | 764 | - |
| CHAN20_read_rs50 | final | D6 0.21 @ 0.225 L3; D5 1.06 @ 0.143 L3; D3 1.60 @ 0.112 L3; BS1 0.12 @ 0.137 L3 | U1 | NEXT | 14 / 15, +5 ns 0.1 | 30 / 37 | 785 | PASS |
| CHAN20_read_rs50 | final | D6 0.21 @ 0.225 L3; D5 1.06 @ 0.143 L3; D3 1.60 @ 0.112 L3; BS1 0.12 @ 0.137 L3 | X2-26 (driver, quiet) | FEXT | 23 / 36, +5 ns 1.2 | 23 / 36 | 777 | - |
| CHAN20_write_rs10000 | base | D1 2.12 @ 0.124 L3; BS1 0.12 @ 0.137 L3 | U1 | NEXT | 16 / 4, +5 ns 12.4 | 14 / 4 | 769 | PASS |
| CHAN20_write_rs10000 | base | D1 2.12 @ 0.124 L3; BS1 0.12 @ 0.137 L3 | X2-26 (driver, quiet) | FEXT | 22 / 10, +5 ns 12.3 | 22 / 10 | 763 | - |
| CHAN20_write_rs10000 | final | D6 0.21 @ 0.225 L3; D5 1.06 @ 0.143 L3; D3 1.60 @ 0.112 L3; BS1 0.12 @ 0.137 L3 | U1 | NEXT | 23 / 5, +5 ns 22.1 | 22 / 4 | 762 | PASS |
| CHAN20_write_rs10000 | final | D6 0.21 @ 0.225 L3; D5 1.06 @ 0.143 L3; D3 1.60 @ 0.112 L3; BS1 0.12 @ 0.137 L3 | X2-26 (driver, quiet) | FEXT | 27 / 8, +5 ns 15.4 | 27 / 8 | 757 | - |
| CHAN20_write_rs50 | base | D1 2.12 @ 0.124 L3; BS1 0.12 @ 0.137 L3 | U1 | NEXT | 6 / 5, +5 ns 0.4 | 5 / 6 | 793 | PASS |
| CHAN20_write_rs50 | base | D1 2.12 @ 0.124 L3; BS1 0.12 @ 0.137 L3 | X2-26 (driver, quiet) | FEXT | 6 / 6, +5 ns 0.2 | 6 / 6 | 794 | - |
| CHAN20_write_rs50 | final | D6 0.21 @ 0.225 L3; D5 1.06 @ 0.143 L3; D3 1.60 @ 0.112 L3; BS1 0.12 @ 0.137 L3 | U1 | NEXT | 10 / 10, +5 ns 0.2 | 8 / 9 | 790 | PASS |
| CHAN20_write_rs50 | final | D6 0.21 @ 0.225 L3; D5 1.06 @ 0.143 L3; D3 1.60 @ 0.112 L3; BS1 0.12 @ 0.137 L3 | X2-26 (driver, quiet) | FEXT | 9 / 9, +5 ns 0.4 | 9 / 9 | 791 | - |
| D10_by_D8_read | base | D8 1.88 @ 0.274 Top | U1 | FEXT | 20 / 21, +5 ns 1.8 | 20 / 28 | 780 | PASS |
| D10_by_D8_read | base | D8 1.88 @ 0.274 Top | U3 (driver, quiet) | NEXT | 13 / 12, +5 ns 1.6 | 38 / 27 | 787 | - |
| D10_by_D8_read | final | D8 6.12 @ 0.079 Top | U1 | FEXT | 78 / 81, +5 ns 1.2 | 98 / 164 | 722 | PASS |
| D10_by_D8_read | final | D8 6.12 @ 0.079 Top | U3 (driver, quiet) | NEXT | 40 / 53, +5 ns 5.6 | 126 / 136 | 760 | - |
| D10_by_D8_write | base | D8 1.88 @ 0.274 Top | U1 (driver, quiet) | NEXT | 3 / 2, +5 ns 1.0 | 5 / 4 | 797 | - |
| D10_by_D8_write | base | D8 1.88 @ 0.274 Top | U3 | FEXT | 6 / 4, +5 ns 2.8 | 5 / 4 | 793 | PASS |
| D10_by_D8_write | final | D8 6.12 @ 0.079 Top | U1 (driver, quiet) | NEXT | 13 / 9, +5 ns 1.3 | 22 / 14 | 789 | - |
| D10_by_D8_write | final | D8 6.12 @ 0.079 Top | U3 | FEXT | 17 / 22, +5 ns 4.0 | 17 / 22 | 782 | PASS |
| D11_by_D14_read | final | SDRAM-D14 1.52 @ 0.079 Top | U1 | FEXT | 26 / 32, +5 ns 0.2 | 64 / 69 | 774 | PASS |
| D11_by_D14_read | final | SDRAM-D14 1.52 @ 0.079 Top | U3 (driver, quiet) | NEXT | 18 / 21, +5 ns 0.1 | 21 / 26 | 782 | - |
| D11_by_D14_write | final | SDRAM-D14 1.52 @ 0.079 Top | U1 (driver, quiet) | NEXT | 5 / 4, +5 ns 0.4 | 7 / 5 | 795 | - |
| D11_by_D14_write | final | SDRAM-D14 1.52 @ 0.079 Top | U3 | FEXT | 10 / 8, +5 ns 1.1 | 8 / 8 | 789 | PASS |
| D12_by_D9_read | final | D9 1.40 @ 0.089 Top; SDRAM-D9 0.34 @ 0.244 Top | U1 | FEXT | 15 / 17, +5 ns 0.2 | 51 / 48 | 785 | PASS |
| D12_by_D9_read | final | D9 1.40 @ 0.089 Top; SDRAM-D9 0.34 @ 0.244 Top | U3 (driver, quiet) | NEXT | 16 / 18, +5 ns 0.2 | 30 / 24 | 785 | - |
| D12_by_D9_write | final | D9 1.40 @ 0.089 Top; SDRAM-D9 0.34 @ 0.244 Top | U1 (driver, quiet) | NEXT | 5 / 4, +5 ns 0.6 | 7 / 5 | 795 | - |
| D12_by_D9_write | final | D9 1.40 @ 0.089 Top; SDRAM-D9 0.34 @ 0.244 Top | U3 | FEXT | 12 / 10, +5 ns 1.8 | 11 / 10 | 787 | PASS |
| D13_by_D11_read | final | D11 0.42 @ 0.101 Top | U1 | FEXT | 6 / 7, +5 ns 0.1 | 15 / 20 | 794 | PASS |
| D13_by_D11_read | final | D11 0.42 @ 0.101 Top | U3 (driver, quiet) | NEXT | 4 / 4, +5 ns 0.2 | 11 / 10 | 796 | - |
| D13_by_D11_write | final | D11 0.42 @ 0.101 Top | U1 (driver, quiet) | NEXT | 1 / 1, +5 ns 0.1 | 1 / 1 | 798 | - |
| D13_by_D11_write | final | D11 0.42 @ 0.101 Top | U3 | FEXT | 1 / 2, +5 ns 0.1 | 1 / 2 | 798 | PASS |
| D14_by_D11_read | final | D11 1.52 @ 0.079 Top | U1 | FEXT | 19 / 20, +5 ns 0.0 | 49 / 57 | 781 | PASS |
| D14_by_D11_read | final | D11 1.52 @ 0.079 Top | U3 (driver, quiet) | NEXT | 18 / 21, +5 ns 0.1 | 21 / 26 | 782 | - |
| D14_by_D11_write | final | D11 1.52 @ 0.079 Top | U1 (driver, quiet) | NEXT | 5 / 4, +5 ns 0.4 | 8 / 6 | 795 | - |
| D14_by_D11_write | final | D11 1.52 @ 0.079 Top | U3 | FEXT | 13 / 12, +5 ns 1.1 | 12 / 12 | 785 | PASS |
| D4_by_RAS#_read | final | RAS# 0.32 @ 0.133 L4 | U1 | NEXT | 1 / 1, +5 ns 0.2 | 1 / 1 | 799 | PASS |
| D4_by_RAS#_read | final | RAS# 0.32 @ 0.133 L4 | U3 (driver, quiet) | FEXT | 1 / 1, +5 ns 0.2 | 1 / 1 | 799 | - |
| D4_by_RAS#_write | final | RAS# 0.32 @ 0.133 L4 | U1 (driver, quiet) | NEXT | 0 / 0, +5 ns 0.0 | 1 / 1 | 798 | - |
| D4_by_RAS#_write | final | RAS# 0.32 @ 0.133 L4 | U3 | FEXT | 1 / 1, +5 ns 0.2 | 1 / 1 | 798 | PASS |
| D5_by_A2_read | final | A2 1.29 @ 0.125 L3 | U1 | NEXT | 5 / 4, +5 ns 0.6 | 4 / 4 | 795 | PASS |
| D5_by_A2_read | final | A2 1.29 @ 0.125 L3 | U3 (driver, quiet) | FEXT | 4 / 3, +5 ns 0.6 | 4 / 3 | 796 | - |
| D5_by_A2_write | final | A2 1.29 @ 0.125 L3 | U1 (driver, quiet) | NEXT | 2 / 2, +5 ns 0.3 | 3 / 2 | 798 | - |
| D5_by_A2_write | final | A2 1.29 @ 0.125 L3 | U3 | FEXT | 3 / 2, +5 ns 0.8 | 2 / 2 | 796 | PASS |
| D7_by_RAS#_read | final | RAS# 0.70 @ 0.131 L4 | U1 | NEXT | 2 / 2, +5 ns 0.4 | 2 / 2 | 797 | PASS |
| D7_by_RAS#_read | final | RAS# 0.70 @ 0.131 L4 | U3 (driver, quiet) | FEXT | 2 / 1, +5 ns 0.3 | 2 / 2 | 798 | - |
| D7_by_RAS#_write | final | RAS# 0.70 @ 0.131 L4 | U1 (driver, quiet) | NEXT | 1 / 1, +5 ns 0.2 | 2 / 2 | 798 | - |
| D7_by_RAS#_write | final | RAS# 0.70 @ 0.131 L4 | U3 | FEXT | 2 / 1, +5 ns 0.5 | 1 / 1 | 797 | PASS |
| D8_by_D10_read | base | D10 1.88 @ 0.274 Top | U1 | FEXT | 20 / 22, +5 ns 1.8 | 23 / 40 | 780 | PASS |
| D8_by_D10_read | base | D10 1.88 @ 0.274 Top | U3 (driver, quiet) | NEXT | 13 / 12, +5 ns 1.7 | 38 / 27 | 787 | - |
| D8_by_D10_read | final | D10 6.12 @ 0.079 Top | U1 | FEXT | 81 / 86, +5 ns 1.4 | 118 / 192 | 719 | PASS |
| D8_by_D10_read | final | D10 6.12 @ 0.079 Top | U3 (driver, quiet) | NEXT | 40 / 53, +5 ns 5.7 | 126 / 136 | 760 | - |
| D8_by_D10_write | base | D10 1.88 @ 0.274 Top | U1 (driver, quiet) | NEXT | 2 / 2, +5 ns 1.0 | 4 / 4 | 797 | - |
| D8_by_D10_write | base | D10 1.88 @ 0.274 Top | U3 | FEXT | 6 / 4, +5 ns 2.4 | 5 / 4 | 793 | PASS |
| D8_by_D10_write | final | D10 6.12 @ 0.079 Top | U1 (driver, quiet) | NEXT | 13 / 10, +5 ns 1.3 | 21 / 14 | 789 | - |
| D8_by_D10_write | final | D10 6.12 @ 0.079 Top | U3 | FEXT | 18 / 23, +5 ns 3.7 | 19 / 22 | 781 | PASS |
| D9_by_D12_read | final | SDRAM-D12 1.40 @ 0.089 Top; SDRAM-D12 0.34 @ 0.244 Top | U1 | FEXT | 23 / 26, +5 ns 0.3 | 64 / 68 | 777 | PASS |
| D9_by_D12_read | final | SDRAM-D12 1.40 @ 0.089 Top; SDRAM-D12 0.34 @ 0.244 Top | U3 (driver, quiet) | NEXT | 16 / 18, +5 ns 0.2 | 30 / 24 | 785 | - |
| D9_by_D12_write | final | SDRAM-D12 1.40 @ 0.089 Top; SDRAM-D12 0.34 @ 0.244 Top | U1 (driver, quiet) | NEXT | 5 / 4, +5 ns 0.6 | 7 / 5 | 795 | - |
| D9_by_D12_write | final | SDRAM-D12 1.40 @ 0.089 Top; SDRAM-D12 0.34 @ 0.244 Top | U3 | FEXT | 9 / 7, +5 ns 1.7 | 8 / 7 | 790 | PASS |
| FLASHD01_by_A0 | final | A0 1.84 @ 0.137 L3 | U1 | NEXT | 10 / 10, +5 ns 5.5 | 9 / 8 | 789 | PASS |
| FLASHD01_by_A0 | final | A0 1.84 @ 0.137 L3 | U4-2 (driver, quiet) | FEXT | 2 / 2, +5 ns 1.4 | 2 / 2 | 798 | - |
| FLASHD01_by_SDCMD | final | SD-CMD 0.80 @ 0.099 L4 | U1 | NEXT | 10 / 10, +5 ns 5.8 | 10 / 8 | 789 | PASS |
| FLASHD01_by_SDCMD | final | SD-CMD 0.80 @ 0.099 L4 | U4-2 (driver, quiet) | FEXT | 2 / 2, +5 ns 0.9 | 2 / 2 | 798 | - |
| RAS#_by_D7_read | final | D7 0.68 @ 0.130 L4 | U1 (driver, quiet) | FEXT | 3 / 3, +5 ns 0.7 | 30 / 27 | 796 | - |
| RAS#_by_D7_read | final | D7 0.68 @ 0.130 L4 | U3 | NEXT | 9 / 7, +5 ns 0.8 | 23 / 19 | 790 | PASS |
| RAS#_by_D7_write | final | D7 0.68 @ 0.130 L4 | U1 (driver, quiet) | NEXT | 1 / 1, +5 ns 0.2 | 1 / 1 | 798 | - |
| RAS#_by_D7_write | final | D7 0.68 @ 0.130 L4 | U3 | FEXT | 1 / 1, +5 ns 0.4 | 1 / 1 | 797 | PASS |
| SDCMD_by_A1 | final | A1 3.52 @ 0.112 L4 | U1 (driver, quiet) | NEXT | 4 / 3, +5 ns 1.6 | 7 / 5 | 791 | - |
| SDCMD_by_A1 | final | A1 3.52 @ 0.112 L4 | X3-3 | FEXT | 6 / 5, +5 ns 2.0 | 5 / 5 | 788 | PASS |
| SDCMD_by_FLASHD01 | final | FLASH-D01 0.80 @ 0.099 L4 | U1 | FEXT | 9 / 7, +5 ns 3.2 | 9 / 8 | 784 | PASS |
| SDCMD_by_FLASHD01 | final | FLASH-D01 0.80 @ 0.099 L4 | X3-3 (driver, quiet) | NEXT | 2 / 2, +5 ns 0.6 | 3 / 2 | 792 | - |
| SDCMDcard_by_A1 | final | A1 3.52 @ 0.112 L4 | U1 | NEXT | 20 / 18, +5 ns 10.9 | 14 / 13 | 773 | PASS |
| SDCMDcard_by_A1 | final | A1 3.52 @ 0.112 L4 | X3-3 (driver, quiet) | FEXT | 6 / 5, +5 ns 3.5 | 7 / 5 | 788 | - |

148 cases, 0 errors
