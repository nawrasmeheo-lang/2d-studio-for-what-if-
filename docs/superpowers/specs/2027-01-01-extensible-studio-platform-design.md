# Extensible Studio Platform — Design

## Intent
Turn What If Studio into an extensible desktop studio where trusted local addons can add UI panels, commands, tools, and rendering/animation/audio engine providers without modifying the core editor for each addon.

## Goals
- Keep the existing PySide6 desktop application and current renderer as the default.
- Extend the existing addon discovery/runtime/service system rather than create a competing plugin manager.
- Define stable, versioned contribution contracts for panels, commands, tools, and engines.
- Validate addon contributions, reject duplicate identifiers, and revoke contributions when an addon is disabled.
- Let the editor mount registered UI contributions and choose compatible engine providers.
- Keep built-in features working when no third-party addon is installed.

## Non-goals
- No Godot or game engine.
- No arbitrary remote code execution or marketplace.
- No claim that in-process Python addons are sandboxed. Only trusted local addons are supported in this iteration.
- No forced rewrite of existing scene/render pipelines.

## Approaches
1. Extend the existing rig2d.addons, addon_runtime, and addon_services stack (chosen): lowest migration risk and reuses dependency ordering, lifecycle, and service revocation.
2. Replace it with a separate plugin framework: rejected because it duplicates working infrastructure and increases migration risk.
3. Use out-of-process extensions immediately: deferred because it requires IPC, packaging, and UI lifecycle work beyond the requested two batches.

## Batch 1 — Extension contracts and registries
- Add typed, validated contribution records for UI panels, commands, tools, and engines.
- Add an owner-aware contribution registry with duplicate detection, immutable snapshots, and automatic revoke.
- Expose contribution registration through the existing runtime context and enforce declared capabilities.
- Add tests for validation, duplicate IDs, owner cleanup, and addon lifecycle.

## Batch 2 — Desktop integration and engine selection
- Mount registered panel and command contributions in the existing PySide6 editor.
- Expose tools through a discoverable tools area/menu without breaking current controls.
- Resolve rendering engine providers from the contribution/service registry and retain Pro Render as the default fallback.
- Add a sample addon demonstrating a UI panel, command/tool, and an alternate engine provider.
- Document the addon manifest/API contract and compatibility rules.

## Constraints and security
- Addons remain trusted Python code executing in-process. Discovery must not execute addon code.
- Entry files remain constrained to their addon directory by current discovery checks.
- UI factories execute on the Qt GUI thread. Long-running work must use the existing worker pattern.
- Engine providers must expose explicit identifiers and API versions; invalid or duplicate registrations fail activation.
- Disable/unload must revoke every contribution owned by the addon.

## Acceptance
- Existing addon tests remain valid.
- New contribution tests prove lifecycle cleanup and duplicate rejection.
- Existing renderer remains selected when no alternate engine is installed.
- A sample addon can register a panel, command/tool, and engine provider and have them appear in the editor.
- CI evidence is reported honestly; unrelated baseline failures are tracked separately.
