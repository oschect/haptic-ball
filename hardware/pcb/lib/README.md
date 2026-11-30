# Vendored library parts

- `Seeed_XIAO.kicad_sym`: the `XIAO-ESP32-C3-SMD` symbol from Seeed's OPL KiCad library, renamed `XIAO-ESP32-C3`, with its footprint field pointed at the footprint below.
- `haptic_plush.pretty/XIAO-ESP32-C3-DIP-BAT.kicad_mod`: built from Seeed's `XIAO-ESP32-C3-DIP-SMD`. It keeps the 14 through-hole header pads, drops the castellation SMD pads and the JTAG pads (15 to 20), and turns the BAT pads (21 BAT+, 22 BAT-) into 0.8 mm plated holes. The 3D model link was removed because Seeed's file pointed at the nRF52840 model.

The BAT hole positions match Seeed's XIAO ESP32C3 v1.2 Eagle board file (`XIAO-ESP32C3-v1.2_SCH-PCB.zip` from the Seeed wiki): BAT+ 1.905 mm from BAT-, both 4.445 mm from the board centre line toward the D0 to D6 row. The courtyard is reduced to the header rows and BAT holes so low parts can sit under the module on its header spacer. The module outline moved from the silkscreen to the fab layer: the XIAO hides it anyway, and on the silkscreen it ran over R4's pads and past the board edge.

Source: https://github.com/Seeed-Studio/OPL_Kicad_Library at commit b0035c51 (2026-06-23). Licensed CC BY-SA 4.0, so these adapted files are too.
