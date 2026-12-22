---
name: threejs-skills
description: Master skill for Three.js development (CloudAI-X/threejs-skills). Routes to 13 bundled Three.js sub-skills covering fundamentals, animation, asset pipeline, geometry, interaction, lighting, loaders, materials, performance, postprocessing, React Three Fiber, shaders, and textures.
---
# Three.js Master Skill

This skill is the single entry point for the **CloudAI-X/threejs-skills** suite. All 13 sub-skills are bundled under `skills/<sub-skill>/SKILL.md` so only `/threejs-skills` is invokable at the top level.

## How to Use

1. Identify which sub-skill(s) match the user's request from the index below.
2. Call `get_skill_resources` with `name: "threejs-skills"` and `filenames: ["skills/<sub-skill>.md"]` to load the exact instructions for the relevant sub-skill(s).
3. Follow the loaded sub-skill instructions.

## Bundled Sub-Skills

| Sub-Skill | Resource Path | Use For |
| :--- | :--- | :--- |
| `threejs-fundamentals` | `references/threejs-fundamentals.md` | Core scene, camera, renderer, coordinate system, render loop |
| `threejs-animation` | `references/threejs-animation.md` | Keyframe tracks, `AnimationMixer`, skeletal/morph animations |
| `threejs-asset-pipeline` | `references/threejs-asset-pipeline.md` | Asset preparation, optimization, Draco/KTX2, export workflows |
| `threejs-geometry` | `references/threejs-geometry.md` | Built-in geometries, `BufferGeometry`, custom meshes, instancing |
| `threejs-interaction` | `references/threejs-interaction.md` | Raycasting, pointer/mouse events, controls, picking |
| `threejs-lighting` | `references/threejs-lighting.md` | Lights, shadows, environment maps, IBL |
| `threejs-loaders` | `references/threejs-loaders.md` | `GLTFLoader`, `TextureLoader`, `FBXLoader`, `OBJLoader`, loading managers |
| `threejs-materials` | `references/threejs-materials.md` | Standard, physical, toon, basic, and custom materials |
| `threejs-performance` | `references/threejs-performance.md` | Draw-call reduction, instancing, LOD, memory disposal, profiling |
| `threejs-postprocessing` | `references/threejs-postprocessing.md` | `EffectComposer`, bloom, SSAO, DOF, custom passes |
| `threejs-react-three-fiber` | `references/threejs-react-three-fiber.md` | React Three Fiber (`@react-three/fiber`, `drei`) patterns |
| `threejs-shaders` | `references/threejs-shaders.md` | `ShaderMaterial`, `RawShaderMaterial`, GLSL vertex/fragment shaders |
| `threejs-textures` | `references/threejs-textures.md` | UV mapping, procedural/canvas textures, normal/roughness maps |