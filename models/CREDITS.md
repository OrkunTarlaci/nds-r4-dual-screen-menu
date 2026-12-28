# 3D models: authors, licences, changes

The models in this folder were made by the people below, **not** by this project. They are shared under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), the licence stated on their Sketchfab page or inside the file. If you
pass them on, keep the author, the link, the licence and the note about changes.

**The characters belong to their owners** (Nintendo, Game Freak, Creatures, HAL Laboratory, SEGA, Disney/Pixar, PopCap/EA, Cartoon
Network). The Creative Commons licence comes from the uploader of the 3D model and does not cover the character itself. This is a
free, non-commercial fan project, not affiliated with or approved by any of them. **Do not sell anything made with these files.**
Are you an author or rights holder and want something removed? Open an issue and it will be taken out.

## Files

| File here | Scene (`scenes/`) | Model and author | Changes |
|---|---|---|---|
| `black_kyurem.glb` | `kyurem.scn` | [Black Kyurem](https://sketchfab.com/3d-models/black-kyurem-1d41e1a1d3e24b3b8789e659f994c237) by [Mariokart07](https://sketchfab.com/Mariokart07) | file unchanged; scene: fewer triangles, 20 bones, new texture |
| `giratina.glb` | `giratina.scn` | [Giratina](https://sketchfab.com/3d-models/giratina-9cb181a7b6ff4c9cb94e5757315f2806) by [nguyenlouis32](https://sketchfab.com/nguyenlouis32) | file unchanged; scene: fewer triangles, movements written in `tools/golge.py` |
| `donkey_kong.glb.mid.npz` | `dk.scn` | [Donkey Kong](https://sketchfab.com/3d-models/donkey-kong-6c5b343d60cd47e1b3075c58793f01de) by [Maneo](https://sketchfab.com/Majroeo) | **reduced working copy** (2 million to 260,000 triangles, 92 MB to 8 MB); original: follow the link; rig and movements in `tools/goril.py` |
| `sonic_different_version.glb` | `sonic.scn` | [Sonic (different version)](https://sketchfab.com/3d-models/sonic-different-version-85f5a208bbe14224bac21e7e54ee7aa3) by [DayTimeShows](https://sketchfab.com/DayTimeShows) | file unchanged; scene: colours, movements |
| `luigi_ds_fbx.glb` | `ml.scn` | [Luigi DS FBX](https://sketchfab.com/3d-models/luigi-ds-fbx-897c363caeff4df497aaa94c81f11d56) by [EriclikefanMonsterHousePS2GCNDS](https://sketchfab.com/ericcontreras974) | file unchanged; scene: fewer triangles, movements |
| `ch_nsmb_src.glb` | `nsmb.scn`, `ml.scn` | Mario Bros DS by [EriclikefanMonsterHousePS2GCNDS](https://sketchfab.com/ericcontreras974) | converted, simple skeleton added; scene: movements |
| `ch_m64_src.glb` | `m64.scn`, `ml.scn` (babies) | Mario 64 Mario by [2903jmds](https://sketchfab.com/2903jmds) | converted, simple skeleton added; scene: colours, movements; the babies are reshaped from it |
| `ch_kart_src.glb` | `kart.scn` | DS DSi - Nintendogs - Mario Kart Toy Mario by [AidenB47455](https://sketchfab.com/AidenB47455) | converted, wheels made movable; scene: movements |
| `ds_dsi_-_super_mario_64_ds_-_wario.glb` | `wario.scn` | [DS DSi - Super Mario 64 DS - Wario](https://sketchfab.com/3d-models/ds-dsi-super-mario-64-ds-wario-e9ce04e30afc4cebbd1b0becfce7372a) by [DokigerElRojito](https://sketchfab.com/dokigerelrojito) | file unchanged; scene: skeleton, movements |
| `woody_toy_story_3_the_video_game.glb` | `woody.scn` | [Woody (Toy Story 3 The Video Game)](https://sketchfab.com/3d-models/woody-toy-story-3-the-video-game-096fca609b96408d9e0821a660eb6874) by [Scorpion4241](https://sketchfab.com/Scorpion4241) | file unchanged; scene: fewer triangles, skeleton, movements |
| `pvz_classic_zombie__stylized_3d_character.glb` | `zombie.scn` | [PvZ Classic Zombie](https://sketchfab.com/3d-models/pvz-classic-zombie-stylized-3d-character-9a786545e919435ba4514f0da3cf1801) by [MaxArons](https://sketchfab.com/MaxArons) | file unchanged; scene: fewer triangles, brighter, pupils, skeleton, movements |
| `jake_el_perro_toon.glb` | `jake.scn` | [Jake el Perro Toon](https://sketchfab.com/3d-models/jake-el-perro-toon-6fd2e3f4ef614842add5cec885cec2f2) by [Luis Angel](https://sketchfab.com/laj220704) | file unchanged; scene: fewer triangles, new pupils, skeleton, movements |
| `link_ph.h` | `link.scn` | Toon Link (Phantom Hourglass) by [oscar3dmodel](https://sketchfab.com/oscar3dmodel) | converted to a C table, fewer triangles, coloured corners, movements; the sword is our own |
| `../source/reshiram.h` | in the menu itself | [Reshiram](https://sketchfab.com/3d-models/reshiram-d4736ce401024480a600d878907e5755) by [nguyenlouis32](https://sketchfab.com/nguyenlouis32) | converted to a C table, fewer triangles, baked colours |
| `../source/pikachu.h` | in the menu itself | [Pikachu](https://sketchfab.com/3d-models/pikachu-37c740f674cd4719a1d1d2970bbe8c30) by [Raghav Gupta](https://sketchfab.com/raghav-wd) | converted to a C table, fewer triangles, baked colours, original animations |

Made in code by this project (no foreign model file): the puppy (`dog.scn`), Kirby (`kirby.scn`, `kirbyss.scn`), the warp star,
Ho-Oh (`source/hooh.h`), the falling blocks and all backgrounds.

## Not included, and why

| Scene | Why it is missing | What you can do |
|---|---|---|
| The Legend of Zelda: Spirit Tracks (`st.scn`) | the train model has a licence that forbids passing it on; the Link model comes straight from the game | add your own model for code `BKI` |
| Cooking Mama 2 (`mama.scn`) | origin and licence of the model are unknown | add your own model for code `YCQ` |

Without these files the menu still works: those two games simply show their background without a character.
