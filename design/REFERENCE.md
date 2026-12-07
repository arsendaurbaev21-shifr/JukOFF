# Approved design reference

File: `icBODqkrHX28390IT27K8g`.

| Mode | Map frame | Open chat frame |
|---|---|---|
| Night / navy | `32:8312` | `32:8513` |
| Day / pastel | `32:8740` | `32:8941` |

Day background `#F1F7F7`, surface white, text `#344747`, muted `#5D6B6B`, outline `#DDD3D3`, secondary `#D5E5E5`, primary `#F7CBCA`, selected navigation `#C9C2E3`.

Night background `#06141B`, surface `#11212D`, text `#CCD0CF`, muted `#9BA8AB`, outline `#4A5C6A`, secondary `#253745`, primary `#CCD0CF`.

Both mascot states use the original purple Figma SVG. Noto Sans Regular 14px body, Medium buttons, SemiBold 28px title. Header 72–76px, body inset 40px, results gap 24px, cards 300–370px wide, rounded corners 14–16px.

`assets/manifest.json` records the downloaded original Figma asset dimensions. Assets are local; runtime never requests temporary Figma URLs. The schematic map uses the exported vector shapes with native Qt controls and selectable markers. Its layout is adapted for resizable desktop windows; it is not a live geographic map. Screenshot references are not rendered as application UI.

Cleanup of the other Figma variants is still pending because the connector reached its Starter quota and Windows browser automation was blocked for the turn. No Figma deletions were made during implementation.
