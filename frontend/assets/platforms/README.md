# Platform logos

Logos shown on **Games → Platforms** and in **Settings → Game Cases**. Drop a file here named after the platform's IGDB slug and rebuild; no code change is needed.

- Name: `<slug>.png`, e.g. `ps5.png`, `switch.png`, `n64.png`.
- Format: PNG only, on a 600×200 transparent canvas (3:1), the logo trimmed, fitted inside a 10px margin and centred. Cards draw it at most 56px tall, so every logo fills the same box. Save it as a palette PNG when that looks identical, otherwise a regular optimized PNG.
- Dark theme: when parts of a logo are black or dark grey and would vanish on the dark theme, add `<slug>-dark.png` beside it: the same logo with only those parts turned white, coloured marks left as they are. Dark mode uses it, and falls back to `<slug>.png` when there's none.
- Slugs ignore IGDB's `--N` suffix, so `ps4.png` also covers a platform stored as `ps4--1`.
- A platform's slug is in the address of its page: `/games/platforms/<slug>`.

Platforms without a logo show their short name (e.g. "PS5") instead.

**Hardware → Platforms** shows these logos too, under the console's name: `HARDWARE_PLATFORM_LOGO_SLUGS` (`frontend/utils/platformLogos.ts`) points most names at a file below, and any other name looks for its own file, listed under [Hardware platforms](#hardware-platforms).

When you add or remove a file, update its row and the summary.

**Summary: 219 platforms, 31 with a logo.**

## Platforms

Every platform on IGDB as of December 2026. ✅ means the file is in the repo, — that it isn't. "Not needed" means the regular logo is used on both themes.

| Platform | Short name | Image filename | Image present | Dark version |
|---|---|---|---|---|
| 1292 Advanced Programmable Video System | — | `1292-advanced-programmable-video-system.png` | — | — |
| 3DO Interactive Multiplayer | 3DO | `3do.png` | — | — |
| 64DD | 64DD | `64dd.png` | — | — |
| Acorn Archimedes | Acorn Archimedes | `acorn-archimedes.png` | — | — |
| Acorn Electron | Acorn Electron | `acorn-electron.png` | — | — |
| Advanced Pico Beena | — | `advanced-pico-beena.png` | — | — |
| AirConsole | — | `airconsole.png` | — | — |
| Amazon Fire TV | FireTV | `firetv.png` | — | — |
| Amiga | Amiga | `amiga.png` | — | — |
| Amiga CD32 | Amiga CD32 | `amiga-cd32.png` | — | — |
| Amstrad CPC | ACPC | `acpc.png` | — | — |
| Amstrad GX4000 | GX4000 | `gx4000.png` | — | — |
| Amstrad PCW | APCW | `apcw.png` | — | — |
| Analogue electronics | analogueelectronics | `analogueelectronics.png` | — | — |
| Android | Android | `android.png` | ✅ | `android-dark.png` ✅ |
| Apple II | Apple][ | `appleii.png` | — | — |
| Apple IIGS | — | `apple-iigs.png` | — | — |
| Apple Pippin | — | `apple-pippin.png` | — | — |
| Arcade | Arcade | `arcade.png` | — | — |
| Arcadia 2001 | — | `arcadia-2001.png` | — | — |
| Arduboy | Arduboy | `arduboy.png` | — | — |
| Atari 2600 | Atari2600 | `atari2600.png` | — | — |
| Atari 5200 | Atari5200 | `atari5200.png` | — | — |
| Atari 7800 | Atari7800 | `atari7800.png` | — | — |
| Atari 8-bit | Atari8bit | `atari8bit.png` | — | — |
| Atari Jaguar | Jaguar | `jaguar.png` | — | — |
| Atari Jaguar CD | — | `atari-jaguar-cd.png` | — | — |
| Atari Lynx | Lynx | `lynx.png` | — | — |
| Atari ST/STE | Atari-ST | `atari-st.png` | — | — |
| AY-3-8500 | — | `ay-3-8500.png` | — | — |
| AY-3-8603 | — | `ay-3-8603.png` | — | — |
| AY-3-8605 | — | `ay-3-8605.png` | — | — |
| AY-3-8606 | — | `ay-3-8606.png` | — | — |
| AY-3-8607 | — | `ay-3-8607.png` | — | — |
| AY-3-8610 | — | `ay-3-8610.png` | — | — |
| AY-3-8710 | — | `ay-3-8710.png` | — | — |
| AY-3-8760 | — | `ay-3-8760.png` | — | — |
| Bally Astrocade | astrocade | `astrocade.png` | — | — |
| BBC Microcomputer System | bbcmicro | `bbcmicro.png` | — | — |
| BlackBerry OS | blackberry | `blackberry.png` | — | — |
| Blu-ray Player | — | `blu-ray-player.png` | — | — |
| Call-A-Computer time-shared mainframe computer system | call-a-computer | `call-a-computer.png` | — | — |
| Casio Loopy | — | `casio-loopy.png` | — | — |
| CDC Cyber 70 | cdccyber70 | `cdccyber70.png` | — | — |
| ColecoVision | colecovision | `colecovision.png` | — | — |
| Commodore 16 | C16 | `c16.png` | — | — |
| Commodore C64/128/MAX | C64 | `c64.png` | — | — |
| Commodore CDTV | — | `commodore-cdtv.png` | — | — |
| Commodore PET | cpet | `cpet.png` | — | — |
| Commodore Plus/4 | C+4 | `c-plus-4.png` | — | — |
| Commodore VIC-20 | vic-20 | `vic-20.png` | — | — |
| Daydream | — | `daydream.png` | — | — |
| DEC GT40 | gt40 | `gt40.png` | — | — |
| Digiblast | — | `digiblast.png` | — | — |
| Donner Model 30 | donner30 | `donner30.png` | — | — |
| DOS | DOS | `dos.png` | ✅ | Not needed |
| Dragon 32/64 | — | `dragon-32-slash-64.png` | — | — |
| Dreamcast | DC | `dc.png` | — | — |
| DVD Player | — | `dvd-player.png` | — | — |
| e-Reader / Card-e Reader | — | `e-reader-slash-card-e-reader.png` | — | — |
| EDSAC | edsac | `edsac.png` | — | — |
| Elektor TV Games Computer | — | `elektor-tv-games-computer.png` | — | — |
| Epoch Cassette Vision | — | `epoch-cassette-vision.png` | — | — |
| Epoch Super Cassette Vision | — | `epoch-super-cassette-vision.png` | — | — |
| Evercade | Evercade | `evercade.png` | — | — |
| Exidy Sorcerer | — | `exidy-sorcerer.png` | — | — |
| Fairchild Channel F | — | `fairchild-channel-f.png` | — | — |
| Family Computer | famicom | `famicom.png` | — | — |
| Family Computer Disk System | fds | `fds.png` | — | — |
| Ferranti Nimrod Computer | nimrod | `nimrod.png` | — | — |
| FM Towns | — | `fm-towns.png` | — | — |
| FM-7 | — | `fm-7.png` | — | — |
| Gamate | Gamate | `gamate.png` | — | — |
| Game & Watch | G&W | `g-and-w.png` | — | — |
| Game Boy | Game Boy | `gb.png` | ✅ | Not needed |
| Game Boy Advance | GBA | `gba.png` | ✅ | Not needed |
| Game Boy Color | GBC | `gbc.png` | ✅ | Not needed |
| Game.com | — | `game-dot-com.png` | — | — |
| Gear VR | Gear VR | `gear-vr.png` | — | — |
| Gizmondo | — | `gizmondo.png` | — | — |
| Google Stadia | Stadia | `stadia.png` | — | — |
| Handheld Electronic LCD | Handheld | `handheld.png` | — | — |
| HP 2100 | hp2100 | `hp2100.png` | — | — |
| HP 3000 | hp3000 | `hp3000.png` | — | — |
| Hyper Neo Geo 64 | — | `hyper-neo-geo-64.png` | — | — |
| HyperScan | — | `hyperscan.png` | — | — |
| Imlac PDS-1 | imlac-pds1 | `imlac-pds1.png` | — | — |
| Intellivision | intellivision | `intellivision.png` | — | — |
| Intellivision Amico | — | `intellivision-amico.png` | — | — |
| iOS | iOS | `ios.png` | ✅ | `ios-dark.png` ✅ |
| LaserActive | — | `laseractive.png` | — | — |
| Leapster | — | `leapster.png` | — | — |
| Leapster Explorer/LeadPad Explorer | — | `leapster-explorer-slash-leadpad-explorer.png` | — | — |
| LeapTV | — | `leaptv.png` | — | — |
| Legacy Computer | — | `legacy-computer.png` | — | — |
| Legacy Mobile Device | Mobile | `mobile.png` | — | — |
| Linux | Linux | `linux.png` | — | — |
| Mac | Mac | `mac.png` | ✅ | `mac-dark.png` ✅ |
| Mega Duck/Cougar Boy | — | `mega-duck-slash-cougar-boy.png` | — | — |
| Meta Quest 2 | Meta Quest 2 | `meta-quest-2.png` | — | — |
| Meta Quest 3 | Meta Quest 3 | `meta-quest-3.png` | — | — |
| Microcomputer | microcomputer | `microcomputer.png` | — | — |
| Microvision | microvision | `microvision.png` | — | — |
| MSX | MSX | `msx.png` | — | — |
| MSX2 | MSX2 | `msx2.png` | — | — |
| N-Gage | NGage | `ngage.png` | — | — |
| NEC PC-6000 Series | — | `nec-pc-6000-series.png` | — | — |
| Neo Geo AES | neogeoaes | `neogeoaes.png` | — | — |
| Neo Geo CD | — | `neo-geo-cd.png` | — | — |
| Neo Geo MVS | neogeomvs | `neogeomvs.png` | — | — |
| Neo Geo Pocket | — | `neo-geo-pocket.png` | — | — |
| Neo Geo Pocket Color | — | `neo-geo-pocket-color.png` | — | — |
| New Nintendo 3DS | New 3DS | `new-3ds.png` | — | — |
| Nintendo 3DS | 3DS | `3ds.png` | ✅ | `3ds-dark.png` ✅ |
| Nintendo 64 | N64 | `n64.png` | ✅ | Not needed |
| Nintendo DS | NDS | `nds.png` | ✅ | `nds-dark.png` ✅ |
| Nintendo DSi | — | `nintendo-dsi.png` | — | — |
| Nintendo Entertainment System | NES | `nes.png` | ✅ | `nes-dark.png` ✅ |
| Nintendo GameCube | NGC | `ngc.png` | ✅ | `ngc-dark.png` ✅ |
| Nintendo Switch | Switch | `switch.png` | ✅ | Not needed |
| Nintendo Switch 2 | Switch 2 | `switch-2.png` | ✅ | Not needed |
| Nuon | — | `nuon.png` | — | — |
| Oculus Go | — | `oculus-go.png` | — | — |
| Oculus Quest | — | `oculus-quest.png` | — | — |
| Oculus Rift | — | `oculus-rift.png` | — | — |
| Oculus VR | Oculus VR | `oculus-vr.png` | — | — |
| Odyssey | odyssey | `odyssey.png` | — | — |
| Odyssey 2 / Videopac G7000 | — | `odyssey-2-slash-videopac-g7000.png` | — | — |
| OnLive Game System | OnLive | `onlive.png` | — | — |
| OOParts | — | `ooparts.png` | — | — |
| Ouya | Ouya | `ouya.png` | — | — |
| Palm OS | — | `palm-os.png` | — | — |
| Panasonic Jungle | — | `panasonic-jungle.png` | — | — |
| Panasonic M2 | — | `panasonic-m2.png` | — | — |
| PC (Microsoft Windows) | PC | `win.png` | ✅ | Not needed |
| PC Engine SuperGrafx | supergrafx | `supergrafx.png` | — | — |
| PC-50X Family | — | `pc-50x-family.png` | — | — |
| PC-8800 Series | — | `pc-8800-series.png` | — | — |
| PC-9800 Series | — | `pc-9800-series.png` | — | — |
| PC-FX | — | `pc-fx.png` | — | — |
| PDP-1 | pdp1 | `pdp1.png` | — | — |
| PDP-10 | pdp10 | `pdp10.png` | — | — |
| PDP-11 | pdp11 | `pdp11.png` | — | — |
| PDP-7 | pdp-7 | `pdp-7.png` | — | — |
| PDP-8 | pdp-8 | `pdp-8.png` | — | — |
| Philips CD-i | Philips CDI | `philips-cdi.png` | — | — |
| PLATO | plato | `plato.png` | — | — |
| Playdate | Playdate | `playdate.png` | — | — |
| Playdia | — | `playdia.png` | — | — |
| PlayStation | PS1 | `ps.png` | ✅ | Not needed |
| PlayStation 2 | PS2 | `ps2.png` | ✅ | `ps2-dark.png` ✅ |
| PlayStation 3 | PS3 | `ps3.png` | ✅ | `ps3-dark.png` ✅ |
| PlayStation 4 | PS4 | `ps4.png` | ✅ | `ps4-dark.png` ✅ |
| PlayStation 5 | PS5 | `ps5.png` | ✅ | `ps5-dark.png` ✅ |
| PlayStation Portable | PSP | `psp.png` | ✅ | `psp-dark.png` ✅ |
| PlayStation Vita | Vita | `psvita.png` | ✅ | `psvita-dark.png` ✅ |
| PlayStation VR | PSVR | `psvr.png` | — | — |
| PlayStation VR2 | PSVR2 | `psvr2.png` | — | — |
| Plug & Play | — | `plug-and-play.png` | — | — |
| PocketStation | — | `pocketstation.png` | ✅ | `pocketstation-dark.png` ✅ |
| Pokémon mini | — | `pokemon-mini.png` | — | — |
| Polymega | — | `polymega.png` | — | — |
| R-Zone | — | `r-zone.png` | — | — |
| Satellaview | — | `satellaview.png` | — | — |
| SDS Sigma 7 | sdssigma7 | `sdssigma7.png` | — | — |
| Sega 32X | Sega32 | `sega32.png` | — | — |
| Sega CD | Sega CD | `sega-cd.png` | — | — |
| Sega CD 32X | — | `sega-cd-32x.png` | — | — |
| Sega Game Gear | Game Gear | `gamegear.png` | — | — |
| Sega Master System/Mark III | SMS | `sms.png` | — | — |
| Sega Mega Drive/Genesis | Genesis/MegaDrive | `genesis-slash-megadrive.png` | ✅ | Not needed |
| Sega Pico | — | `sega-pico.png` | — | — |
| Sega Saturn | Saturn | `saturn.png` | — | — |
| SG-1000 | sg1000 | `sg1000.png` | — | — |
| Sharp MZ-2200 | — | `sharp-mz-2200.png` | — | — |
| Sharp X1 | x1 | `x1.png` | — | — |
| Sharp X68000 | — | `sharp-x68000.png` | — | — |
| Sinclair QL | — | `sinclair-ql.png` | — | — |
| Sinclair ZX81 | — | `sinclair-zx81.png` | — | — |
| Sol-20 | — | `sol-20.png` | — | — |
| SteamVR | Steam VR | `steam-vr.png` | — | — |
| Super A'Can | — | `super-acan.png` | — | — |
| Super Famicom | SFAM | `sfam.png` | — | — |
| Super NES CD-ROM System | — | `super-nes-cd-rom-system.png` | — | — |
| Super Nintendo Entertainment System | SNES | `snes.png` | ✅ | Not needed |
| SwanCrystal | — | `swancrystal.png` | — | — |
| Tapwave Zodiac | zod | `zod.png` | — | — |
| Tatung Einstein | — | `tatung-einstein.png` | — | — |
| Terebikko / See 'n Say Video Phone | — | `terebikko-slash-see-n-say-video-phone.png` | — | — |
| Texas Instruments TI-99 | ti-99 | `ti-99.png` | — | — |
| Thomson MO5 | — | `thomson-mo5.png` | — | — |
| Tomy Tutor / Pyuta / Grandstand Tutor | — | `tomy-tutor-slash-pyuta-slash-grandstand-tutor.png` | — | — |
| TRS-80 | — | `trs-80.png` | — | — |
| TRS-80 Color Computer | — | `trs-80-color-computer.png` | — | — |
| TurboGrafx-16/PC Engine | turbografx16 | `turbografx16.png` | — | — |
| Turbografx-16/PC Engine CD | — | `turbografx-16-slash-pc-engine-cd.png` | — | — |
| Uzebox | — | `uzebox.png` | — | — |
| V.Smile | — | `vsmile.png` | — | — |
| VC 4000 | — | `vc-4000.png` | — | — |
| Vectrex | vectrex | `vectrex.png` | — | — |
| Virtual Boy | virtualboy | `virtualboy.png` | — | — |
| Virtual Console | VC | `vc.png` | — | — |
| visionOS | — | `visionos.png` | — | — |
| Visual Memory Unit / Visual Memory System | — | `visual-memory-unit-slash-visual-memory-system.png` | — | — |
| Watara/QuickShot Supervision | — | `watara-slash-quickshot-supervision.png` | — | — |
| Web browser | browser | `browser.png` | — | — |
| Wii | Wii | `wii.png` | ✅ | Not needed |
| Wii U | WiiU | `wiiu.png` | ✅ | Not needed |
| Windows Mixed Reality | — | `windows-mixed-reality.png` | — | — |
| Windows Mobile | — | `windows-mobile.png` | — | — |
| Windows Phone | Win Phone | `winphone.png` | — | — |
| WonderSwan | WonderSwan | `wonderswan.png` | — | — |
| WonderSwan Color | — | `wonderswan-color.png` | — | — |
| Xbox | XBOX | `xbox.png` | ✅ | Not needed |
| Xbox 360 | X360 | `xbox360.png` | ✅ | Not needed |
| Xbox One | XONE | `xboxone.png` | ✅ | `xboxone-dark.png` ✅ |
| Xbox Series X\|S | Series X\|S | `series-x-s.png` | ✅ | Not needed |
| Zeebo | — | `zeebo.png` | — | — |
| ZX Spectrum | ZXS | `zxs.png` | — | — |

## Hardware platforms

The names on **Hardware → Platforms** and the file each one uses.

| Hardware platform | Image filename | Image present | Dark version |
|---|---|---|---|
| 32X | `32x.png` | — | — |
| Dreamcast | `dreamcast.png` | — | — |
| Famicom | `famicom.png` | — | — |
| Game Boy | `gb.png` | ✅ | Not needed |
| Game Boy Advance | `gba.png` | ✅ | Not needed |
| Game Boy Color | `gbc.png` | ✅ | Not needed |
| Game Gear | `game-gear.png` | — | — |
| GameCube | `ngc.png` | ✅ | `ngc-dark.png` ✅ |
| Genesis | `genesis-slash-megadrive.png` | ✅ | Not needed |
| Master System | `master-system.png` | — | — |
| Mega Drive | `genesis-slash-megadrive.png` | ✅ | Not needed |
| Mega-CD | `mega-cd.png` | — | — |
| NES | `nes.png` | ✅ | `nes-dark.png` ✅ |
| Nintendo 3DS | `3ds.png` | ✅ | `3ds-dark.png` ✅ |
| Nintendo 64 | `n64.png` | ✅ | Not needed |
| Nintendo DS | `nds.png` | ✅ | `nds-dark.png` ✅ |
| Nintendo Switch | `switch.png` | ✅ | Not needed |
| Nintendo Switch 2 | `switch-2.png` | ✅ | Not needed |
| PlayStation | `ps.png` | ✅ | Not needed |
| PlayStation 2 | `ps2.png` | ✅ | `ps2-dark.png` ✅ |
| PlayStation 3 | `ps3.png` | ✅ | `ps3-dark.png` ✅ |
| PlayStation 4 | `ps4.png` | ✅ | `ps4-dark.png` ✅ |
| PlayStation 5 | `ps5.png` | ✅ | `ps5-dark.png` ✅ |
| PlayStation Portable | `psp.png` | ✅ | `psp-dark.png` ✅ |
| PlayStation Vita | `psvita.png` | ✅ | `psvita-dark.png` ✅ |
| Saturn | `saturn.png` | — | — |
| Sega CD | `sega-cd.png` | — | — |
| SNES | `snes.png` | ✅ | Not needed |
| Wii | `wii.png` | ✅ | Not needed |
| Wii U | `wiiu.png` | ✅ | Not needed |
| Xbox | `xbox.png` | ✅ | Not needed |
| Xbox 360 | `xbox360.png` | ✅ | Not needed |
| Xbox One | `xboxone.png` | ✅ | `xboxone-dark.png` ✅ |
| Xbox Series | `series-x-s.png` | ✅ | Not needed |
