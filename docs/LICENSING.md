# Licensing options

**Status: TODO.** No license has been chosen yet, so all rights are reserved for now. This page
lists common choices for open hardware projects so the owner can decide. It is not legal advice.

Hardware, firmware and documentation are usually licensed separately.

## Hardware (schematic, PCB layout, BOM)

| License | In short |
|---|---|
| **CERN-OHL-P v2** (permissive) | Anyone can use, change and sell the design, including in closed products. Credit is kept. |
| **CERN-OHL-W v2** (weakly reciprocal) | Changes to the board design itself must be shared; a larger product that uses the board does not have to be. |
| **CERN-OHL-S v2** (strongly reciprocal) | Any product built from the design must share its full design under the same license. |

## Firmware (Arduino library, examples, tools)

| License | In short |
|---|---|
| **MIT** | Very permissive; used by many Arduino libraries. |
| **Apache-2.0** | Permissive, with an explicit patent grant. |
| **LGPL-2.1** | Changes to the library must be shared; sketches that only use it do not have to be. |

## Documentation and images

| License | In short |
|---|---|
| **CC BY 4.0** | Anyone can reuse and adapt with credit. |
| **CC BY-SA 4.0** | Same, and adaptations must use the same license. |

## Notes

- Crowd Supply lists open-source hardware projects; its requirements for that label should be
  checked when choosing.
- The **OSHWA certification** (open source hardware mark) needs an approved open license for the
  hardware, firmware and documentation. The project is **not** OSHWA certified.
- Third-party content keeps its own license: the 3D part models used for the renders come from
  EasyEDA's library and are not part of this repository.

Once chosen, add a `LICENSE` file (and `hardware/LICENSE` if different) and update the README.
