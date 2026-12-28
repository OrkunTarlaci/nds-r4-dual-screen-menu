# Your own models go here

`python tools/add_model.py add model.glb --name yoshi --code AYW` makes the folder `models/custom/yoshi/`:

| File | What |
|---|---|
| `model.glb` | copy of the model |
| `scene.json` | all settings: game codes, theme, size, joints, credit |
| `moves.py` | optional: movements written for this character |
| `preview.gif`, `preview.png`, `joints.png` | what it looks like |

Git ignores everything in here except this file, so nothing is published by accident. Guide: [docs/ADD_3D_MODELS.md](../../docs/ADD_3D_MODELS.md)

*Kendi modelleriniz buraya gelir. Kılavuz: [docs/ADD_3D_MODELS.tr.md](../../docs/ADD_3D_MODELS.tr.md)*
